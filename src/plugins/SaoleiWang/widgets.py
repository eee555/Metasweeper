"""
SaoleiWang - 界面组件（授权连接面板）

约定：本模块全部在 GUI 主线程中运行；网络请求（发起授权、轮询、上传）
通过信号交给插件工作线程执行，结果经 set_status / set_phase 槽回投。

设备授权流 UI 状态机：
  idle      未登录 → 「连接扫雷网账号」按钮
  polling   已打开浏览器等用户确认 → 状态文案 + 「取消」按钮
  logged_in 已登录 → 用户名/ID + 「退出登录」按钮
"""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

_translate = QGuiApplication.translate

STATUS_NOT_LOGGED_IN = "未连接账号"
STATUS_LOGGED_IN_FMT = "已连接：{username}（ID {uid}）"
STATUS_EXPIRED = "授权已过期，请重新连接"
STATUS_POLLING = "已打开浏览器，等待您在扫雷网页面确认授权……"
STATUS_POLLING_FMT = "等待授权确认……（{remaining} 秒后超时）"

PHASE_IDLE = "idle"
PHASE_POLLING = "polling"
PHASE_LOGGED_IN = "logged_in"


class SaoleiWangWidget(QWidget):
    """插件主面板：授权状态 + 连接/取消/退出按钮。"""

    connect_requested = Signal()  # 发起设备授权流
    cancel_requested = Signal()  # 取消轮询
    logout_requested = Signal()
    # 面板内开关切换（配置键, 新值）——插件写回 other_info 并持久化
    config_toggled = Signal(str, bool)

    # 面板内直接暴露的配置键（site_url 等高级项留在右键「设置…」对话框）
    PANEL_CONFIG_KEYS = (
        "auto_upload_new_bv",
        "auto_upload_pb",
        "auto_upload_record",
        "ask_non_record",
        "open_page_after_upload",
        "allow_live_watch",
    )
    # 各配置键归属的分组（key → 组标题）；None = 沿用第一组（上传设置）
    _LIVE_GROUP_KEYS = ("allow_live_watch",)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._phase = PHASE_IDLE
        self._config_checks: dict[str, QCheckBox] = {}
        layout = QVBoxLayout(self)

        self._status_label = QLabel(STATUS_NOT_LOGGED_IN)
        self._status_label.setWordWrap(True)
        self._status_label.setStyleSheet("font-weight: bold; padding: 4px;")
        layout.addWidget(self._status_label)

        buttons = QHBoxLayout()
        self._connect_button = QPushButton(
            _translate("SaoleiWang", "连接扫雷网账号"))
        self._cancel_button = QPushButton(
            _translate("SaoleiWang", "取消"))
        self._logout_button = QPushButton(
            _translate("SaoleiWang", "退出登录"))
        self._connect_button.clicked.connect(self._on_connect_clicked)
        self._cancel_button.clicked.connect(self._on_cancel_clicked)
        self._logout_button.clicked.connect(self._on_logout_clicked)
        buttons.addWidget(self._connect_button)
        buttons.addWidget(self._cancel_button)
        buttons.addWidget(self._logout_button)
        layout.addLayout(buttons)

        group = QGroupBox(_translate("SaoleiWang", "说明"))
        group_layout = QVBoxLayout(group)
        intro = QLabel(_translate(
            "SaoleiWang",
            "点击「连接扫雷网账号」会打开浏览器跳转到扫雷网授权页，在页面中点「允许」"
            "即可完成绑定（授权 90 天有效，账号密码只在扫雷网页面输入，插件不经手）。\n"
            "仅标准模式、正式且公平的初/中/高级胜局参与上传：新收集 BV 或破本 BV "
            "纪录（PB）时把 evf 录像上传到 saolei.wang，结果弹窗回显；"
            "无猜等其余模式的录像站点暂不收录。\n"
            "下方开关关闭时改为逐次弹窗询问；站点地址等更多设置在"
            "「插件列表右键 → 设置…」中。"))
        intro.setWordWrap(True)
        group_layout.addWidget(intro)
        layout.addWidget(group)

        # ── 上传设置 + 旁观设置（面板内直改，写回插件配置并即时生效）──
        settings_layout = self._make_config_group(
            _translate("SaoleiWang", "上传设置"))
        live_layout = self._make_config_group(
            _translate("SaoleiWang", "旁观设置"))
        layouts = {"upload": settings_layout, "live": live_layout}
        labels = {
            "auto_upload_new_bv": "自动上传新BV录像（首次完成该 BV 直接上传）",
            "auto_upload_pb": "自动上传新PB录像（创本 BV 用时最快直接上传）",
            "auto_upload_record": "自动上传纪录录像（Time、3BVs、STNB）",
            "ask_non_record": "非纪录录像弹窗确认是否上传（普通胜局也询问）",
            "open_page_after_upload": "上传成功后打开录像页",
            "allow_live_watch": "允许旁观（每局结束后上传录像供粉丝观看，看后销毁不保存）",
        }
        for key in self.PANEL_CONFIG_KEYS:
            group_key = "live" if key in self._LIVE_GROUP_KEYS else "upload"
            check = QCheckBox(_translate("SaoleiWang", labels[key]))
            check.toggled.connect(
                lambda checked, k=key: self.config_toggled.emit(k, checked))
            self._config_checks[key] = check
            layouts[group_key].addWidget(check)
        layout.addStretch(1)
        self._apply_phase()

    def _make_config_group(self, title: str) -> QVBoxLayout:
        """建一个配置分组并返回其布局（勾选框由调用方添加）。"""
        group = QGroupBox(title)
        group_layout = QVBoxLayout(group)
        self.layout().addWidget(group)
        return group_layout

    # ------------------------------------------------------------------
    # 槽：由插件在工作线程通过 run_on_gui 调用
    # ------------------------------------------------------------------
    def set_status(self, text: str) -> None:
        self._status_label.setText(text)

    def set_phase(self, phase: str) -> None:
        self._phase = phase
        self._apply_phase()

    def set_poll_remaining(self, remaining: int) -> None:
        """轮询中刷新倒计时文案。"""
        if self._phase == PHASE_POLLING:
            self._status_label.setText(
                STATUS_POLLING_FMT.format(remaining=remaining))

    def set_config_values(self, values: dict) -> None:
        """同步面板开关的勾选状态（静默，不触发 config_toggled）。"""
        for key, value in values.items():
            check = self._config_checks.get(key)
            if check is not None:
                check.blockSignals(True)
                check.setChecked(bool(value))
                check.blockSignals(False)

    # ------------------------------------------------------------------
    # 内部
    # ------------------------------------------------------------------
    def _apply_phase(self) -> None:
        self._connect_button.setVisible(self._phase == PHASE_IDLE)
        self._cancel_button.setVisible(self._phase == PHASE_POLLING)
        self._logout_button.setVisible(self._phase == PHASE_LOGGED_IN)

    def _on_connect_clicked(self) -> None:
        self.set_phase(PHASE_POLLING)
        self.set_status(STATUS_POLLING)
        self.connect_requested.emit()

    def _on_cancel_clicked(self) -> None:
        self.cancel_requested.emit()
        self.set_phase(PHASE_IDLE)
        self.set_status(STATUS_NOT_LOGGED_IN)

    def _on_logout_clicked(self) -> None:
        self.logout_requested.emit()
        self.set_phase(PHASE_IDLE)
        self.set_status(STATUS_NOT_LOGGED_IN)
