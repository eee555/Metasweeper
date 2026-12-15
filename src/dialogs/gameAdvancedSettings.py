from ui.ui_advanced import Ui_Form
from ui.uiComponents import RoundQDialog
from shared_types.commands import NON_CHEAT_TAGS

# 控制开关按是否影响公平性分组（控件与文案都在 ui_advanced.ui 中）：
# 安全组只有初始化翻开，勾选后不会使录像失去公平性（FAIRNESS_EXEMPT_TAGS）；
# 不安全组包括预设局面、鼠标点击、局面更新，勾选任意一项都会让第一击被判成
# JOKING、is_fair() 返回 False。换肤 / 旧版音效 / 重开新局 / 比赛标识等
# 非作弊命令不在此处出现（NON_CHEAT_TAGS），只由插件管理器独立授权。
_ALLOW_CHECKBOXES = (
    ("checkBox_init_open", "init_open"),
    ("checkBox_new_preset_game", "new_preset_game"),
    ("checkBox_mouse_click", "mouse_click"),
    ("checkBox_board_update", "board_update"),
)


class ui_Form(Ui_Form):
    def __init__(self, mainWindow):
        self.game_setting = mainWindow.game_setting
        self.r_path = mainWindow.r_path
        self.filter_forever = mainWindow.filter_forever

        self.alter = False
        self._allowed_controls: set[str] = self._load_allowed_controls()

        self.Dialog = RoundQDialog(mainWindow.mainWindow)
        self.setupUi(self.Dialog)

        self.pushButton_yes.clicked.connect(self._on_accept)
        self.pushButton_no.clicked.connect(self.Dialog.close)
        self.label_info_text.linkActivated.connect(self._open_plugin_auth)

        self._bind_allow_ui()
        self.setParameter()

    # ── 允许控制命令 ──────────────────────────────────

    def _load_allowed_controls(self) -> set[str]:
        raw = self.game_setting.value('DEFAULT/allowed_controls', '', str)
        tags = set(raw.split(',')) if raw else set()
        # 清理历史 ini 里残留的非作弊命令 tag，避免旧配置继续把局面判成 JOKING。
        return tags - NON_CHEAT_TAGS

    def _save_allowed_controls(self) -> None:
        raw = ','.join(sorted(self._allowed_controls))
        self.game_setting.set_value('DEFAULT/allowed_controls', raw)

    def _bind_allow_ui(self) -> None:
        # 控件与文案全部来自 ui_advanced.ui；这里只恢复勾选状态并接信号。
        for widget_name, tag in _ALLOW_CHECKBOXES:
            cb = getattr(self, widget_name)
            cb.setChecked(tag in self._allowed_controls)
            cb.stateChanged.connect(
                lambda checked, t=tag: self._on_allow_toggled(t, bool(checked))
            )

    def _on_allow_toggled(self, tag: str, checked: bool) -> None:
        if tag in NON_CHEAT_TAGS:
            return
        if checked:
            self._allowed_controls.add(tag)
        else:
            self._allowed_controls.discard(tag)

    def _open_plugin_auth(self) -> None:
        from shared_types.events import ShowPluginManagerEvent
        from plugin_sdk.server_bridge import GameServerBridge
        GameServerBridge.instance().send_event(ShowPluginManagerEvent())
        self.Dialog.close()

    # ── 基本参数 ────────────────────────────────────────

    def setParameter(self) -> None:
        self.checkBox_filter_forever.setChecked(self.filter_forever)

    def _on_accept(self) -> None:
        self.alter = True

        self.filter_forever = self.checkBox_filter_forever.isChecked()
        self.game_setting.set_value(
            "DEFAULT/filter_forever", self.filter_forever)
        self._save_allowed_controls()

        self.game_setting.sync()
        self.Dialog.close()
