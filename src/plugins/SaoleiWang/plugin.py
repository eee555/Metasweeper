"""
SaoleiWang - 插件主类：扫雷网（saolei.wang）账户连接与破纪录录像上传

工作方式：
1. 设备授权流连接账号（无需复制粘贴 token，不经手密码）：
   点「连接扫雷网账号」→ POST /api/public/v1/connect/start 拿 code →
   打开系统浏览器到扫雷网授权页（用户点「允许」，密码只在雷网页面输入）→
   后台线程每 5 秒轮询 /api/public/v1/connect/poll，
   用户确认后拿到 90 天 Bearer token（uid/username/expires_at 落本地）。
2. 每局结束后（GameFinishedEvent，工作线程）筛选「可上传」对局：
   标准模式（mode=0）、正式且公平（is_official/is_fair）、初/中/高级
   （level=3/4/5）的胜局（game_state=6）。
3. 纪录判定以雷网库为准（2026-12-13 张老师定，本地纪录追踪已退役——
   本地库在换电脑/网页上传后会漂移）：后台线程先调
   /api/public/v1/record_check 预检（level/bv/timeMs，JSON 不传文件），
   服务端返回 firstBv（首次完成本 BV）/ pbBv（破本BV最好成绩；同 BV
   桶内 Time/3BV/s/STNB 三维度单调等价，pb 即三维度全破）/ noRecord。
   触发分类与开关映射：新BV → auto_upload_new_bv；破本BV纪录 →
   auto_upload_pb 或 auto_upload_record 任一开即传；非纪录局 →
   ask_non_record 开才弹窗询问。开关关=静默跳过不弹窗；预检失败
   （网络/服务端不可用）静默跳过不上传。弹窗「原纪录」用服务端返回的
   prevBest（毫秒，3BV/s 与 STNB 原值由该局派生精确反算）。上传时把
   event.raw_data（evf4 二进制）原样传到雷网
   /api/public/v1/upload（multipart，Bearer token）。
4. 上传响应透传雷网侧判定（firstBv/pbBv/noRecord/remaining），
   以服务端结果为准纠正本地记录的漂移（换电脑/网页上传）。
5. 旁观（2026-12-13，与成绩口径完全独立的练习语义）：
   allow_live_watch 开时每局终局（完成 win=6 或踩雷 fail=5）自动把
   evf 原样 POST /api/watch/upload（暂存围观、不入库不排行，雷网重放
   校验判定胜负，同 gameId 重试替换不双计）。

公平性边界：正式录像字节由游戏引擎生成、原样上传，不做任何改写；
非正式/非公平对局一律不弹窗不上传，站点侧还会做完整校验。旁观上传
是独立的练习语义（暂存围观、不入库不排行），其信任模型由雷网侧定义。
"""
from __future__ import annotations

import json
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any
from uuid import uuid4

from PySide6.QtCore import Slot
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMessageBox, QWidget

from plugin_sdk import BasePlugin, PluginInfo, WindowMode
from shared_types.events import GameFinishedEvent

from .client import (
    POLL_AUTHORIZED,
    POLL_DENIED,
    POLL_EXPIRED,
    POLL_INVALID,
    POLL_PENDING,
    RecordCheckResult,
    SaoleiWangClient,
    UploadResult,
    api_key_valid,
    load_api_key,
    token_expired,
)
from .config import DEFAULT_SITE_URL, SaoleiWangConfig
from .records import (
    LEVEL_KEYS,
    LEVEL_NAMES,
    calc_3bvs,
    calc_stnb,
)
from .widgets import (
    PHASE_IDLE,
    PHASE_LOGGED_IN,
    STATUS_EXPIRED,
    STATUS_LOGGED_IN_FMT,
    STATUS_NOT_LOGGED_IN,
    SaoleiWangWidget,
)

# GAME_STATE_ORDER 中的 win 索引（ready/study/show/playing/joking/fail/win…）
WIN_STATE = 6
# fail 索引（旁观口径：完成或踩雷的终局）
FAIL_STATE = 5
# 雷网仅收录标准模式（mode=0）录像，无猜等模式一律不弹窗
STANDARD_MODE = 0
# 3 初级 / 4 中级 / 5 高级（6 为自定义，雷网不收录）；LEVEL_NAMES /
# LEVEL_KEYS / STNB 公式等纯函数在 records.py（可独立测试）

# 轮询中允许的连续网络失败次数（超过即中止并提示）
MAX_POLL_NET_ERRORS = 3

_CREDENTIALS_FILE = "credentials.json"

_PLUGIN_NAME = "SaoleiWang"


class SaoleiWangPlugin(BasePlugin[SaoleiWangConfig]):
    """扫雷网录像上传插件"""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._client: SaoleiWangClient | None = None
        self._widget: SaoleiWangWidget | None = None
        # {uid, username, token, expires_at}
        self._credentials: dict[str, Any] = {}
        self._lock = threading.Lock()
        self._uploading = False
        self._expired_notified = False
        # 纪录预检互斥旗（与上传互斥旗独立：预检是判定阶段，每局一次）
        self._checking = False
        # 旁观：live 上传互斥旗（与正式上传互不影响）
        self._live_uploading = False
        # 设备授权流轮询：取消旗 + 当前轮询线程
        self._poll_cancel = threading.Event()
        self._poll_thread: threading.Thread | None = None

    # ------------------------------------------------------------------
    # 插件元信息与生命周期
    # ------------------------------------------------------------------
    @classmethod
    def plugin_info(cls) -> PluginInfo:
        return PluginInfo(
            name=_PLUGIN_NAME,
            version="1.0.0",
            author="saolei.wang",
            description=(
                "连接扫雷网账户（浏览器一键授权，无需复制令牌）；标准模式公平"
                "胜局新收集 BV、新 PB 或破纪录（3BV/s/STNB）时自动上传 evf "
                "录像到 saolei.wang，结果弹窗回显；可选开启旁观：每局"
                "结束后自动上传录像供粉丝在线观看（看后销毁不保存）"
            ),
            icon=QIcon(str(Path(__file__).resolve().with_name("icon.svg"))),
            window_mode=WindowMode.TAB,
            other_info=SaoleiWangConfig,
        )

    def _setup_subscriptions(self) -> None:
        self.subscribe(GameFinishedEvent, self._on_game_finished)

    def _create_widget(self) -> QWidget | None:
        self._widget = SaoleiWangWidget()
        self._widget.connect_requested.connect(self._on_connect_requested)
        self._widget.cancel_requested.connect(self._on_cancel_requested)
        self._widget.logout_requested.connect(self._on_logout_requested)
        self._widget.config_toggled.connect(self._on_config_toggled)
        # 任何途径改配置（含右键「设置…」对话框）→ 面板勾选联动刷新
        self.config_changed.connect(self._on_config_changed_signal)
        return self._widget

    @Slot(str, object)
    def _on_config_changed_signal(self, name: str, value: object) -> None:
        if self._widget is not None and name in SaoleiWangWidget.PANEL_CONFIG_KEYS:
            self._widget.set_config_values({name: bool(value)})

    def on_initialized(self) -> None:
        self._client = self._build_client()
        self._load_stores()
        self._refresh_widget_status()
        self._sync_widget_config()

    @Slot(str, bool)
    def _on_config_toggled(self, key: str, value: bool) -> None:
        """面板内开关切换：写回配置并立即持久化（插件工作线程收到信号）。"""
        if self.other_info and hasattr(self.other_info, key):
            setattr(self.other_info, key, value)
            self.save_config()
            self.logger.info(f"配置已更新并保存：{key} = {value}")

    def _sync_widget_config(self) -> None:
        """把当前配置值同步到面板开关勾选状态（静默）。"""
        if self.other_info and self._widget is not None:
            values = {
                key: bool(getattr(self.other_info, key))
                for key in self._widget.PANEL_CONFIG_KEYS
                if hasattr(self.other_info, key)
            }
            self._widget.set_config_values(values)

    def on_shutdown(self) -> None:
        # 中止轮询线程（daemon 线程不阻塞退出）；数据均在变更时落盘
        self._poll_cancel.set()

    def _build_client(self) -> SaoleiWangClient:
        site_url = DEFAULT_SITE_URL
        if self.other_info and self.other_info.site_url:
            site_url = (self.other_info.site_url or "").strip() or DEFAULT_SITE_URL
        # 合作方 key：环境变量 > 插件包目录 > 数据目录 api_key.txt
        api_key = load_api_key(self.data_dir)
        if api_key and not api_key_valid(api_key):
            self.logger.warning("api_key.txt 内容格式异常（应为 sk- 开头），按无 key 处理")
            api_key = ""
        if not api_key:
            self.logger.warning(
                "未找到扫雷网合作方 key（环境变量 / 插件包目录 / 数据目录的 api_key.txt 均为空）")
        return SaoleiWangClient(
            site_url=site_url,
            user_agent=f"MetaSweeper-SaoleiWang/{self.info.version}",
            api_key=api_key,
        )

    # ------------------------------------------------------------------
    # 本地存储
    # ------------------------------------------------------------------
    def _load_stores(self) -> None:
        with self._lock:
            cred_path = self.data_dir / _CREDENTIALS_FILE
            if cred_path.exists():
                try:
                    data = json.loads(
                        cred_path.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        self._credentials = data
                except (OSError, json.JSONDecodeError, TypeError):
                    self.logger.warning("凭据文件读取失败，按未登录处理")
        # 旧版 records.json（本地纪录追踪）已于 2026-12-13 退役：纪录判定
        # 全部走雷网 record_check 预检（以服务端为准）。历史文件不再读取、
        # 不再写入（留在数据目录无害，用户可自行删除）

    def _save_credentials(self) -> None:
        path = self.data_dir / _CREDENTIALS_FILE
        try:
            path.write_text(
                json.dumps(self._credentials, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError as e:
            self.logger.warning(f"凭据保存失败：{e}")

    # ------------------------------------------------------------------
    # 设备授权流（connect_requested 经信号投递到插件工作线程，
    # 轮询循环在独立后台线程，避免阻塞插件消息处理）
    # ------------------------------------------------------------------
    @Slot()
    def _on_connect_requested(self) -> None:
        if self._client is None:
            self._client = self._build_client()
        # 无 key 直接拦截（省一次必败的网络往返），提示放置位置
        if self._client is not None and not self._client.has_api_key:
            self.run_on_gui(
                self._connect_failed,
                "未配置扫雷网合作方 key：请在插件数据目录放置 api_key.txt"
                "（单行，内容为雷网管理后台创建的 sk- 开头 key），"
                "或设置环境变量 SAOLEIWANG_API_KEY 后重启本程序。",
            )
            return
        # 顶替旧轮询（若面板在轮询中又被点了连接——防双线程）
        self._poll_cancel.set()
        if self._poll_thread is not None and self._poll_thread.is_alive():
            self._poll_thread.join(timeout=2)
        self._poll_cancel.clear()
        self._poll_thread = threading.Thread(
            target=self._do_connect,
            daemon=True,
            name="SaoleiWangConnect",
        )
        self._poll_thread.start()

    @Slot()
    def _on_cancel_requested(self) -> None:
        self._poll_cancel.set()
        self.logger.info("已取消扫雷网授权")

    def _do_connect(self) -> None:
        """后台线程：发起授权 → 开浏览器 → 轮询至用户确认/超时/取消。"""
        cancel = self._poll_cancel
        if self._client is None:
            return

        self.logger.info("正在发起扫雷网授权请求")
        start = self._client.connect_start()
        if not start.ok:
            message = start.message
            if "unauthorized" in message.lower():
                message = (
                    "合作方 key 无效或未授权（unauthorized）："
                    "请确认 api_key.txt 中的 key 为雷网管理后台创建的有效 key")
            self.logger.warning(f"发起授权失败：{start.message}")
            self.run_on_gui(self._connect_failed, f"发起授权失败：{message}")
            return

        authorize_url = self._client.site_url + start.authorize_url
        self.logger.info(
            f"授权页已生成，浏览器打开：{authorize_url}（{start.expires_in} 秒内有效）")
        webbrowser.open(authorize_url)

        deadline = time.time() + start.expires_in
        interval = max(2, start.interval)
        net_errors = 0
        while not cancel.is_set():
            remaining = deadline - time.time()
            if remaining <= 0:
                self.run_on_gui(
                    self._connect_failed, "授权超时（未在有效期内确认），请重试")
                return
            self.run_on_gui(
                self._widget.set_poll_remaining, int(remaining))

            cancel.wait(interval)
            if cancel.is_set():
                return

            result = self._client.connect_poll(start.code)
            if not result.status:
                # 网络错误/坏响应：容忍数轮
                net_errors += 1
                if net_errors >= MAX_POLL_NET_ERRORS:
                    self.run_on_gui(
                        self._connect_failed,
                        f"轮询授权状态连续失败：{result.message}")
                    return
                continue
            net_errors = 0

            if result.status == POLL_PENDING:
                continue

            if result.status == POLL_AUTHORIZED:
                with self._lock:
                    self._credentials = {
                        "uid": result.uid,
                        "username": result.username,
                        "token": result.token,
                        "expires_at": time.time() + result.expires_in,
                    }
                    self._save_credentials()
                self._expired_notified = False
                self.logger.info(
                    f"扫雷网授权成功：uid={result.uid}, "
                    f"username={result.username}")
                self.run_on_gui(self._connect_succeeded, result.username)
                return

            if result.status == POLL_DENIED:
                self.run_on_gui(
                    self._connect_failed, "您在网页上拒绝了本次授权")
                return

            # expired / invalid / consumed
            message = {
                POLL_EXPIRED: "授权请求已过期，请重新发起",
                POLL_INVALID: "授权请求无效（code 不存在），请重试",
                "consumed": "授权令牌已被取走（请勿重复轮询）",
            }.get(result.status, f"授权失败：{result.status}")
            self.run_on_gui(self._connect_failed, message)
            return

    def _connect_succeeded(self, username: str) -> None:
        self._refresh_widget_status()
        QMessageBox.information(
            self._widget,
            "扫雷网连接",
            f"绑定成功！已连接账号：{username}\n授权 90 天有效，期间无需重复连接。",
        )

    def _connect_failed(self, message: str) -> None:
        # 失败必须弹窗（仅改状态栏小字会被忽略），文案透传服务端信息
        self._refresh_widget_status()
        QMessageBox.warning(self._widget, "扫雷网连接", message)

    @Slot()
    def _on_logout_requested(self) -> None:
        self._poll_cancel.set()
        with self._lock:
            self._credentials = {}
            self._save_credentials()
        self.logger.info("已退出扫雷网登录")
        self._expired_notified = False
        self._refresh_widget_status()

    def _refresh_widget_status(self) -> None:
        token = str(self._credentials.get("token") or "")
        uid = self._credentials.get("uid")
        username = str(self._credentials.get("username") or "")
        expires_at = self._credentials.get("expires_at")
        if not token:
            text = STATUS_NOT_LOGGED_IN
            phase = PHASE_IDLE
        elif not isinstance(expires_at, (int, float)) or token_expired(float(expires_at)):
            # 旧版凭据（无 expires_at，cookie 会话时代）一律视为过期
            text = STATUS_EXPIRED
            phase = PHASE_IDLE
        else:
            text = STATUS_LOGGED_IN_FMT.format(
                username=username, uid=uid)
            phase = PHASE_LOGGED_IN
        self.run_on_gui(self._widget.set_status, text)
        self.run_on_gui(self._widget.set_phase, phase)

    # ------------------------------------------------------------------
    # 游戏结束事件（插件工作线程）
    # ------------------------------------------------------------------
    def _on_game_finished(self, event: GameFinishedEvent) -> None:
        # 旁观（练习语义，与成绩口径独立）：终局即上传，不筛模式/公平性
        # ——雷网侧重放校验说了算（完整局才收，胜负由服务端判定）
        if event.game_state in (WIN_STATE, FAIL_STATE):
            self._maybe_upload_live(event)

        # 以下为正式纪录口径：仅标准模式、正式且公平的初/中/高级胜局
        if event.game_state != WIN_STATE:
            return
        if event.mode != STANDARD_MODE:
            return
        if event.level not in LEVEL_NAMES:
            return
        if not event.is_official or not event.is_fair:
            return
        bv = int(getattr(event, "bbbv", 0) or 0)
        if bv <= 0:
            return

        cfg = self.other_info
        if not cfg:
            return
        # 四个上传相关开关全关 → 无任何上传可能，直接跳过（省一次预检网络往返）
        if not (cfg.auto_upload_new_bv or cfg.auto_upload_pb
                or cfg.auto_upload_record or cfg.ask_non_record):
            return

        token = str(self._credentials.get("token") or "")
        if not token:
            # 未连接账号不弹窗，避免打断游戏节奏；面板上有连接入口
            self.logger.info("未连接扫雷网账号，跳过上传")
            return
        expires_at = self._credentials.get("expires_at")
        if not isinstance(expires_at, (int, float)) or token_expired(float(expires_at)):
            if not self._expired_notified:
                self._expired_notified = True
                self._refresh_widget_status()
            self.logger.info("扫雷网授权已过期，跳过上传")
            return

        rtime = float(event.rtime)
        time_ms = int(round(rtime * 1000))
        if time_ms <= 0:
            return
        info = {
            "level_key": LEVEL_KEYS[event.level],
            "level_name": LEVEL_NAMES[event.level],
            "level": event.level,
            "bv": bv,
            "rtime": rtime,
            "bvs": calc_3bvs(bv, rtime),
            "stnb": calc_stnb(bv, rtime, event.level),
            "time_ms": time_ms,
            "raw_data": bytes(event.raw_data),
        }
        # 纪录预检是网络 IO：后台线程执行，结果回 GUI 线程分发
        self._start_check_thread(token, info)

    def _start_check_thread(self, token: str, info: dict) -> None:
        if self._checking:
            self.logger.info("上一局纪录预检仍在进行，跳过本次预检")
            return
        self._checking = True
        threading.Thread(
            target=self._do_record_check,
            args=(token, info),
            daemon=True,
            name="SaoleiWangRecordCheck",
        ).start()

    def _do_record_check(self, token: str, info: dict) -> None:
        """后台线程：预检「本局算不算纪录」（以雷网库为准），结果回 GUI 分发。

        判定以服务端为准（2026-12-13 张老师定，本地纪录追踪已退役——本地库
        在换电脑/网页上传后会漂移）。预检失败（网络/服务端不可用）没有
        降级判定的数据源，宁可漏传不可误判：静默跳过上传。
        """
        try:
            if self._client is None:
                return
            result: RecordCheckResult = self._client.record_check(
                token, info["level_key"], info["bv"], info["time_ms"])
        finally:
            self._checking = False

        if result.status == 401:
            # 授权失效：清凭据刷面板（自动链路静默，不打断游戏）
            with self._lock:
                self._credentials = {}
                self._save_credentials()
            self._refresh_widget_status()
            self.logger.warning("纪录预检发现授权已过期，请重新连接账号")
            return
        if not result.ok:
            self.logger.warning(
                f"纪录预检失败（{result.status}）：{result.message}，跳过上传")
            return

        # 服务端判定 → 触发分类（同 BV 桶内 Time/3BV/s/STNB 三维度单调
        # 等价，pb 即三维度全破——服务端只判 Time 一个）
        if result.first_bv:
            triggers = {"new_bv": True, "time_pb": False}
            self.logger.info(
                f"雷网判定新收集 BV：{info['level_name']} BV{info['bv']} "
                f"{info['rtime']:.3f}s")
        elif result.pb_bv:
            triggers = {"new_bv": False, "time_pb": True}
            self.logger.info(
                f"雷网判定破本BV纪录：{info['level_name']} BV{info['bv']} "
                f"{info['rtime']:.3f}s（原 {result.pb_prev_ms / 1000.0:.3f}s，"
                f"Time/3BV/s/STNB 同破）")
        else:
            triggers = {"new_bv": False, "time_pb": False}

        # 弹窗展示用的「原纪录」：服务端现最快成绩（毫秒 → 秒；3BV/s 与
        # STNB 原值由该局参数派生精确反算）
        prev = None
        if result.prev_best_ms > 0:
            prev_sec = result.prev_best_ms / 1000.0
            prev = {
                "time": prev_sec,
                "3bvs": calc_3bvs(info["bv"], prev_sec),
                "stnb": calc_stnb(info["bv"], prev_sec, info["level"]),
            }
        info = {**info, "prev": prev, "triggers": triggers}
        # 弹窗与用户交互、配置读取都回到 GUI 主线程
        self.run_on_gui(self._dispatch_upload, info)

    # ------------------------------------------------------------------
    # 上传（决策与询问在主线程，网络 IO 在后台线程）
    # ------------------------------------------------------------------
    def _dispatch_upload(self, info: dict) -> None:
        """按配置分发：对应自动开关开 → 直接传；关 → 静默跳过不弹窗。

        触发分类来自雷网预检（判定以服务端为准）：新BV →
        auto_upload_new_bv；破本BV纪录 → auto_upload_pb / auto_upload_record
        任一开即传（同 BV 三维度 Time/3BV/s/STNB 同破，两开关语义在此汇合，
        旧版「只按 time_pb 短路」导致 record 开关永不生效的问题一并纠正）；
        非纪录局 → ask_non_record 开才弹窗询问。开关关=不上传且不询问
        （2026-12-13 张老师：全关时应完全静默）。
        """
        cfg = self.other_info
        triggers = info.get("triggers") or {}
        if triggers.get("new_bv"):
            auto = bool(cfg and cfg.auto_upload_new_bv)
        elif triggers.get("time_pb"):
            # pbBv 数学上涵盖 3BV/s / STNB（同 BV 三维度同破）：
            # 任一纪录开关开着即视为授权上传
            auto = bool(
                cfg and (cfg.auto_upload_pb or cfg.auto_upload_record))
        else:
            auto = False  # 非纪录局：只归 ask_non_record 弹窗询问
        if auto:
            self._start_upload_thread(info)
        elif triggers.get("new_bv") or triggers.get("time_pb"):
            # 纪录局但对应自动开关关：静默跳过（不弹窗打断）
            self.logger.info(
                "雷网判定为纪录局但对应自动上传开关未开启，静默跳过上传")
        elif bool(cfg and cfg.ask_non_record):
            self._ask_upload(info)
        else:
            self.logger.info("非纪录局且未开启询问开关，静默跳过上传")

    def _start_upload_thread(self, info: dict) -> None:
        if self._uploading:
            self.logger.info("已有录像正在上传，跳过本次自动上传")
            return
        thread = threading.Thread(
            target=self._do_upload,
            args=(info["raw_data"],),
            daemon=True,
            name="SaoleiWangUpload",
        )
        thread.start()

    def _ask_upload(self, info: dict) -> None:
        prev = info.get("prev")
        triggers = info.get("triggers") or {}
        if prev is None:
            record_text = (
                f"{info['level_name']}首次完成 BV{info['bv']}："
                f"{info['rtime']:.3f} 秒（新收集）")
        elif not any(triggers.values()):
            # 原纪录展示服务端数据（本地纪录已退役，判定以雷网库为准）
            record_text = (
                f"{info['level_name']}BV{info['bv']}：{info['rtime']:.3f} 秒"
                f"（未破纪录，雷网现纪录 {prev['time']:.3f} 秒）")
        else:
            # 3BV/s 与 STNB 的原值由雷网现纪录（该 BV 最快 Time）反算，
            # 精确成立（同 BV 同局派生值只依赖 bv / time / level）
            parts = [
                f"Time {info['rtime']:.3f}s（原 {prev['time']:.3f}s）",
                f"3BV/s {info['bvs']:.3f}（原 {prev['3bvs']:.3f}）",
                f"STNB {info['stnb']:.1f}（原 {prev['stnb']:.1f}）",
            ]
            record_text = (
                f"{info['level_name']}BV{info['bv']} 破纪录："
                + "，".join(parts))
        answer = QMessageBox.question(
            self._widget,
            "上传录像",
            f"{record_text}\n是否将录像上传到扫雷网？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        if self._uploading:
            QMessageBox.information(
                self._widget, "上传录像", "已有录像正在上传，请稍候。")
            return
        thread = threading.Thread(
            target=self._do_upload,
            args=(info["raw_data"],),
            daemon=True,
            name="SaoleiWangUpload",
        )
        thread.start()

    def _do_upload(self, raw_data: bytes) -> None:
        if self._client is None:
            return
        self._uploading = True
        try:
            token = str(self._credentials.get("token") or "")
            result: UploadResult = self._client.upload_video(token, raw_data)
        finally:
            self._uploading = False

        if result.status == 401:
            # 授权失效：清掉本地凭据并提示重新连接
            with self._lock:
                self._credentials = {}
                self._save_credentials()
            self._refresh_widget_status()
            self.run_on_gui(
                self._show_upload_message, False, "授权已过期，请重新连接账号后再上传")
            return

        if result.ok:
            self.logger.info(f"录像上传成功：{result.payload}")
            extra = self._celebrate_text(result.payload)
            self.run_on_gui(
                self._show_upload_message, True, f"上传成功！{extra}")
            if self.other_info and self.other_info.open_page_after_upload:
                site = (self.other_info.site_url or "").strip() or DEFAULT_SITE_URL
                video_id = result.payload.get("videoId")
                if isinstance(video_id, int) and not isinstance(video_id, bool) \
                        and video_id > 0:
                    # 雷网回传新录像 id（2026-12-13）：直开录像详情页
                    webbrowser.open(f"{site}/video/{video_id}")
                else:
                    # 旧站点响应无 videoId：回落站点首页
                    self.logger.info("上传响应无有效 videoId，回落打开站点首页")
                    webbrowser.open(site)
        else:
            self.logger.warning(
                f"录像上传失败（{result.status}）：{result.message}")
            self.run_on_gui(
                self._show_upload_message, False, f"上传失败：{result.message}")

    @staticmethod
    def _celebrate_text(payload: dict) -> str:
        """站点回传的本BV收集/破纪录信息，拼进成功文案。"""
        parts = []
        if payload.get("firstBv"):
            parts.append("新收集 BV")
        if payload.get("pbBv"):
            parts.append("破本BV纪录")
        return f"（{'、'.join(parts)}）" if parts else ""

    def _show_upload_message(self, ok: bool, message: str) -> None:
        if ok:
            QMessageBox.information(self._widget, "上传录像", message)
        else:
            QMessageBox.warning(self._widget, "上传录像", message)

    # ------------------------------------------------------------------
    # 旁观（2026-12-13）：终局上传围观录像（2026-12-14 起不再显示旁观状态）
    # ------------------------------------------------------------------
    def _maybe_upload_live(self, event: GameFinishedEvent) -> None:
        """终局（完成或踩雷）且开了允许旁观 → 后台上传围观录像。

        静默路径：不打断游戏（成功/失败都只记日志；401 清凭据刷面板）。
        """
        if not (self.other_info and self.other_info.allow_live_watch):
            return
        if self._live_uploading:
            self.logger.debug("上一局旁观录像仍在传，跳过本局")
            return
        raw = bytes(getattr(event, "raw_data", b"") or b"")
        if not raw:
            return
        with self._lock:
            token = str(self._credentials.get("token") or "")
            expires_at = self._credentials.get("expires_at")
        if not token or not isinstance(expires_at, (int, float)) \
                or token_expired(float(expires_at)):
            if not token:
                return  # 未登录静默跳过
            if not self._expired_notified:
                self._expired_notified = True
                self._refresh_widget_status()
            return
        # gameId 用局终微秒时间戳（同局网络重试同 id → 服务端原位替换不双计）
        game_id = str(event.end_time) if getattr(event, "end_time", 0) \
            else uuid4().hex
        self._live_uploading = True
        threading.Thread(
            target=self._do_upload_live,
            args=(token, game_id, raw),
            daemon=True,
            name="SaoleiWangLiveUpload",
        ).start()

    def _do_upload_live(self, token: str, game_id: str, raw: bytes) -> None:
        try:
            if self._client is None:
                return
            result: UploadResult = self._client.upload_live(token, game_id, raw)
        finally:
            self._live_uploading = False

        if result.status == 401:
            # 静默处理（不打断游戏）：清凭据、刷面板
            with self._lock:
                self._credentials = {}
                self._save_credentials()
            self.logger.warning("旁观上传失败：授权已过期，请重新连接账号")
            self._refresh_widget_status()
            return

        if result.ok:
            won = result.payload.get("won")
            level = result.payload.get("level")
            points = result.payload.get("points") or 0
            self.logger.info(
                f"旁观录像已上传（{level}，{'胜局' if won else '踩雷'}，"
                f"活跃值 +{points}）")
        else:
            self.logger.warning(
                f"旁观录像上传失败（{result.status}）：{result.message}")
