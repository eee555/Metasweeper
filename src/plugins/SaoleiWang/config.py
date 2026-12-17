"""
SaoleiWang - 配置定义
"""
from __future__ import annotations

from PySide6.QtCore import QCoreApplication

from plugin_sdk import BoolConfig, OtherInfoBase, TextConfig

from .client import DEFAULT_SITE_URL

_translate = QCoreApplication.translate

REQUEST_TIMEOUT_SEC = 15


class SaoleiWangConfig(OtherInfoBase):
    """扫雷网上传插件配置"""

    site_url = TextConfig(
        default=DEFAULT_SITE_URL,
        label=_translate("Form", "扫雷网地址"),
        description=_translate(
            "Form",
            "扫雷网站点根地址（固定），授权与录像上传都走该域名",
        ),
        placeholder=DEFAULT_SITE_URL,
    )

    auto_upload_new_bv = BoolConfig(
        default=True,
        label=_translate("Form", "自动上传新BV录像"),
        description=_translate(
            "Form",
            "首次完成某 BV（新收集）时直接上传；关闭则不上传（静默跳过）",
        ),
    )

    auto_upload_pb = BoolConfig(
        default=True,
        label=_translate("Form", "自动上传新PB录像"),
        description=_translate(
            "Form",
            "创本 BV 个人最好成绩（新 PB）时直接上传；同 BV 桶内 Time / 3BV/s /"
            " STNB 三维度单调等价，破 PB 即三维度全破，由本开关与「纪录录像」"
            "开关任一授权即可上传；关闭则不上传（静默跳过）",
        ),
    )

    auto_upload_record = BoolConfig(
        default=True,
        label=_translate("Form", "自动上传纪录录像（Time、3BVs、STNB）"),
        description=_translate(
            "Form",
            "破本 BV 纪录（Time / 3BV/s / STNB 三维度同破，与「新PB」开关"
            "任一开即上传）；判定以雷网库为准（上传前预检）；关闭则不上传"
            "（静默跳过）",
        ),
    )

    ask_non_record = BoolConfig(
        default=False,
        label=_translate("Form", "非纪录录像弹窗确认是否上传"),
        description=_translate(
            "Form",
            "未破任何雷网纪录的普通胜局也弹窗询问是否上传"
            "（默认关闭：静默跳过；上传后由站点侧判定收录与否）",
        ),
    )

    open_page_after_upload = BoolConfig(
        default=False,
        label=_translate("Form", "上传成功后打开录像页"),
        description=_translate("Form", "上传成功后用系统浏览器打开新录像的详情页 /video/<ID>"),
    )

    # ── 旁观设置（2026-12-13）──────────────────────────────────
    allow_live_watch = BoolConfig(
        default=False,
        label=_translate("Form", "允许旁观"),
        description=_translate(
            "Form",
            "每局结束（完成或踩雷）后自动把完整录像上传到扫雷网旁观暂存区，"
            "供粉丝在线观看；看后销毁不保存（不入正式录像库、不参与排行，"
            "雷网 24 小时轮转）；5 分钟未收到新录像自动下播",
        ),
    )
