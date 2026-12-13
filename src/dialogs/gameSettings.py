from PySide6 import QtGui
import configparser
import sys
from pathlib import Path
from ui.ui_gameSettings import Ui_Form
from ui.uiComponents import RoundQDialog
from country_name import country_name
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt, QCoreApplication
from PySide6.QtCore import QSortFilterProxyModel
from PySide6.QtWidgets import (
    QAbstractSpinBox, QComboBox, QSpinBox, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QVBoxLayout, QFileDialog, QMessageBox,
)
from config.constants import BOARD_BEGINNER, BOARD_INTERMEDIATE, BOARD_EXPERT
from utils.path_utils import resource_path
from app import data_paths


class ui_Form(Ui_Form):
    def __init__(self, mainWindow):
        # 设置界面的参数，不能用快捷键修改的从配置文件里来；能用快捷键修改的从mainWindow来
        self.mainWindow = mainWindow
        self.game_setting = mainWindow.game_setting
        # config = configparser.ConfigParser()
        # config.read(self.game_setting_path, encoding='utf-8')
        self.gameMode = mainWindow.gameMode
        self.pixSize = mainWindow.pixSize
        self.row = mainWindow.row
        self.column = mainWindow.column
        self.minenum = mainWindow.minenum

        self.auto_replay = self.game_setting.value(
            'DEFAULT/auto_replay', None, int)
        self.auto_notification = self.game_setting.value(
            'DEFAULT/auto_notification', None, bool)
        self.plugins_enabled = self.game_setting.value(
            'DEFAULT/plugins_enabled', True, bool)
        self.player_identifier = self.game_setting.value(
            'DEFAULT/player_identifier', None, str)
        self.race_identifier = self.game_setting.value(
            'DEFAULT/race_identifier', None, str)
        self.unique_identifier = self.game_setting.value(
            'DEFAULT/unique_identifier', None, str)
        self.country = self.game_setting.value('DEFAULT/country', None, str)
        self.autosave_video = self.game_setting.value(
            'DEFAULT/autosave_video', None, bool)
        self.autosave_video_set = self.game_setting.value(
            'DEFAULT/autosave_video_set', None, bool)
        self.end_then_flag = self.game_setting.value(
            'DEFAULT/end_then_flag', None, bool)
        self.cursor_limit = mainWindow.cursor_limit
        self.double_click_restart = self.game_setting.value(
            'DEFAULT/double_click_restart', False, bool)
        self.board_shake = self.game_setting.value(
            'DEFAULT/board_shake', False, bool)
        self.board_constraint = mainWindow.board_constraint
        self.attempt_times_limit = mainWindow.attempt_times_limit
        # 文件位置：设置目录固定（由安装规则决定），数据目录可配置（仅 Windows）
        self.current_data_dir = Path(mainWindow.data_path)
        self.data_dir = self.current_data_dir
        self.data_dir_changed = False
        self.default_data_dir = (
            Path(mainWindow.setting_path) if sys.platform == 'win32'
            else self.data_dir)

        self.alter = False

        self.Dialog = RoundQDialog(mainWindow.mainWindow)
        self.setupUi(self.Dialog)
        self._build_location_ui()
        # NoButtons 配合全局 QSS 会将内部文本区挤成 1px；使用标准按钮布局，
        # 再隐藏按钮子控件，维持无箭头的外观并让数值正常显示。
        for spin_box in self.Dialog.findChildren(QSpinBox):
            spin_box.setButtonSymbols(
                QAbstractSpinBox.ButtonSymbols.UpDownArrows)
        self.Dialog.setStyleSheet(
            self.Dialog.styleSheet()
            + "QSpinBox::up-button, QSpinBox::down-button { "
              "width: 0px; height: 0px; }"
        )
        for combo_box in self.Dialog.findChildren(QComboBox):
            combo_box.view().setStyleSheet("""
                QListView {
                    background-color: #f4f4f4;
                    color: #3d3d3d;
                }
                QListView::item:selected {
                    background-color: #c7e3fa;
                    color: #3d3d3d;
                }
                QListView::item:hover {
                    background-color: #dceeff;
                    color: #3d3d3d;
                }
            """)
        # self.Dialog.setWindowIcon(QtGui.QIcon (str(self.r_path.with_name('media').joinpath('cat.ico'))))

        self.pushButton_yes.clicked.connect(self.processParameter)
        self.pushButton_no.clicked.connect(self.Dialog.close)
        # self.comboBox_country.activated['QString'].connect(lambda x: self.onchange_combobox_country(x))
        self.country_name = list(country_name.keys())
        self.comboBox_country.lineEdit().setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.comboBox_country.editTextChanged.connect(
            self.onchange_combobox_country)
        self.comboBox_country.lineEdit().setText(self.country)
        self.comboBox_country.addItems(self.country_name)

        self.setParameter()

    # ── 文件位置 ──────────────────────────────────────

    def _build_location_ui(self):
        """在按钮行之前插入“文件位置”分组。"""
        group = QGroupBox(QCoreApplication.translate("Form", "文件位置"))
        layout = QVBoxLayout(group)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(6)

        # 数据目录指针只在 Windows 生效；macOS 保持既有行为，不显示该项
        if sys.platform == 'win32':
            self.lineEdit_data_dir = QLineEdit(group)
            self.lineEdit_data_dir.setReadOnly(True)
            self.lineEdit_data_dir.setMinimumHeight(32)
            self.lineEdit_data_dir.setToolTip(QCoreApplication.translate(
                "Form",
                "录像、统计、插件数据与 onnx 模型的保存位置；"
                "录像位于其下的 replay 文件夹。修改后重启生效。"))
            self.pushButton_data_dir = QPushButton(
                QCoreApplication.translate("Form", "选择…"), group)
            self.pushButton_data_dir.setMinimumWidth(64)
            self.pushButton_data_dir.clicked.connect(self._choose_data_dir)
            self.pushButton_data_dir_reset = QPushButton(
                QCoreApplication.translate("Form", "默认"), group)
            self.pushButton_data_dir_reset.setMinimumWidth(64)
            self.pushButton_data_dir_reset.clicked.connect(self._reset_data_dir)

            data_row = QHBoxLayout()
            data_row.setSpacing(6)
            data_label = QLabel(QCoreApplication.translate("Form", "数据目录"), group)
            data_label.setMinimumWidth(120)
            data_row.addWidget(data_label)
            data_row.addWidget(self.lineEdit_data_dir, 1)
            data_row.addWidget(self.pushButton_data_dir)
            data_row.addWidget(self.pushButton_data_dir_reset)
            layout.addLayout(data_row)

        # verticalLayout 的最后一项是“确定/取消”按钮行
        self.verticalLayout.insertWidget(
            max(0, self.verticalLayout.count() - 1), group)

    def _choose_data_dir(self):
        directory = QFileDialog.getExistingDirectory(
            self.Dialog, QCoreApplication.translate("Form", "选择数据目录"),
            self.lineEdit_data_dir.text() or str(self.default_data_dir))
        if not directory:
            return
        if not data_paths.is_dir_writable(Path(directory)):
            QMessageBox.warning(
                self.Dialog, QCoreApplication.translate("Form", "目录不可写"),
                QCoreApplication.translate(
                    "Form", "该目录不可写，请选择其他位置。"))
            return
        if not self._warn_if_browser_blocked(Path(directory)):
            return
        self.lineEdit_data_dir.setText(directory)

    def _reset_data_dir(self):
        self.lineEdit_data_dir.setText(str(self.default_data_dir))

    def _warn_if_browser_blocked(self, directory: Path) -> bool:
        """选中 Chromium 受保护目录时警告，用户确认后仍放行。"""
        reason = data_paths.browser_blocked_reason(directory)
        if not reason:
            return True
        answer = QMessageBox.warning(
            self.Dialog, QCoreApplication.translate("Form", "浏览器无法访问的位置"),
            reason + "\n\n" + QCoreApplication.translate(
                "Form", "是否仍要使用该位置？"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        return answer == QMessageBox.StandardButton.Yes

    def set_country_flag(self, flag_name):
        # 设置国旗图案
        if flag_name not in country_name:
            self.label_national_flag.clear()
            self.label_national_flag.update()
        else:
            fn = country_name[flag_name]
            pixmap = QPixmap(str(resource_path('media') /
                                 (fn + ".svg"))).scaled(51, 31)
            self.label_national_flag.setPixmap(pixmap)
            self.label_national_flag.update()

    # 修改comboBox_country里的国家选项的回调

    def onchange_combobox_country(self, qtext):
        # 记录光标位置
        line_edit = self.comboBox_country.lineEdit()
        cursor_position = line_edit.cursorPosition()

        self.comboBox_country.blockSignals(True)  # 避免清空时再次触发信号
        self.comboBox_country.clear()
        # 过滤逻辑：只保留包含输入的国家（不区分大小写）
        filtered = [c for c in self.country_name if qtext.lower() in c.lower()]
        # 重新填充
        self.comboBox_country.addItems(filtered)
        # 恢复用户已输入的文本
        self.comboBox_country.setEditText(qtext)
        line_edit.setCursorPosition(cursor_position)
        self.comboBox_country.blockSignals(False)
        self.set_country_flag(qtext)

    def setParameter(self):
        self.spinBox_pixsize.setValue(self.pixSize)
        self.spinBox_auto_replay.setValue(abs(self.auto_replay))
        self.checkBox_auto_replay.setChecked(self.auto_replay >= 0)
        self.checkBox_auto_notification.setChecked(self.auto_notification)
        self.checkBox_plugins_enabled.setChecked(self.plugins_enabled)
        self.checkBox_autosave_video.setChecked(self.autosave_video)
        self.checkBox_autosave_video_set.setChecked(self.autosave_video_set)
        self.lineEdit_constraint.setText(self.board_constraint)
        self.spinBox_attempt_times_limit.setValue(self.attempt_times_limit)
        self.lineEdit_label.setText(self.player_identifier)
        self.lineEdit_race_label.setText(self.race_identifier)
        self.lineEdit_unique_label.setText(self.unique_identifier)
        # self.lineEdit_country.setText(self.country)
        # self.onchange_combobox_country(self.country)
        self.comboBox_country.setCurrentText(self.country)
        self.checkBox_end_then_flag.setChecked(self.end_then_flag)
        self.checkBox_cursor_limit.setChecked(self.cursor_limit)
        self.checkBox_double_click_restart.setChecked(self.double_click_restart)
        self.checkBox_board_shake.setChecked(self.board_shake)

        if not self.checkBox_auto_replay.isChecked():
            self.spinBox_auto_replay.setEnabled(False)
            self.label_auto_replay_percent.setEnabled(False)
        # gameMode = 0，4, 5, 6, 7, 8, 9, 10, 11–16代表：
        # 标准、win7、经典无猜、强无猜、弱无猜、准无猜、强可猜、弱可猜、
        # 双击递归、标雷递归、双击标雷递归、无猜双击递归、无猜标雷递归、无猜双击标雷递归
        self.comboBox_gamemode.setCurrentIndex(
            [0, 999, 999, 999, 1, 4, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13][self.gameMode])
        if sys.platform == 'win32':
            self.lineEdit_data_dir.setText(str(self.data_dir))

    def processParameter(self):
        # 只有点确定才能进来

        self.alter = True
        self.pixSize = self.spinBox_pixsize.value()
        v = self.spinBox_auto_replay.value()
        self.auto_replay = v if self.checkBox_auto_replay.isChecked() else -v
        self.auto_notification = self.checkBox_auto_notification.isChecked()
        self.plugins_enabled = self.checkBox_plugins_enabled.isChecked()
        self.player_identifier = self.lineEdit_label.text().strip()
        self.race_identifier = self.lineEdit_race_label.text().strip()
        self.unique_identifier = self.lineEdit_unique_label.text().strip()
        self.country = self.comboBox_country.currentText()
        self.autosave_video = self.checkBox_autosave_video.isChecked()
        self.autosave_video_set = self.checkBox_autosave_video_set.isChecked()
        self.board_constraint = self.lineEdit_constraint.text()
        self.attempt_times_limit = self.spinBox_attempt_times_limit.value()
        self.end_then_flag = self.checkBox_end_then_flag.isChecked()  # 游戏结束后自动标雷
        self.cursor_limit = self.checkBox_cursor_limit.isChecked()
        self.double_click_restart = self.checkBox_double_click_restart.isChecked()
        self.board_shake = self.checkBox_board_shake.isChecked()
        if sys.platform == 'win32':
            data_text = self.lineEdit_data_dir.text().strip()
            self.data_dir = (
                Path(data_text) if data_text else Path(self.default_data_dir))
            self.data_dir_changed = not data_paths.same_path(
                self.data_dir, self.current_data_dir)
        self.gameMode = [0, 4, 6, 7, 5, 8, 9,
                         10, 11, 12, 13, 14, 15, 16][self.comboBox_gamemode.currentIndex()]
        # gameMode = 0，4, 5, 6, 7, 8, 9, 10, 11–16代表：
        # 标准、win7、经典无猜、强无猜、弱无猜、准无猜、强可猜、弱可猜、
        # 双击递归、标雷递归、双击标雷递归、无猜双击递归、无猜标雷递归、无猜双击标雷递归

        self.game_setting.set_value("DEFAULT/auto_replay", self.auto_replay)
        self.game_setting.set_value(
            "DEFAULT/end_then_flag", self.end_then_flag)
        self.game_setting.set_value("DEFAULT/cursor_limit", self.cursor_limit)
        self.game_setting.set_value("DEFAULT/board_shake", self.board_shake)
        self.game_setting.set_value(
            'DEFAULT/double_click_restart', self.double_click_restart)
        self.game_setting.set_value(
            "DEFAULT/auto_notification", self.auto_notification)
        self.game_setting.set_value(
            "DEFAULT/plugins_enabled", self.plugins_enabled)
        self.game_setting.set_value(
            "DEFAULT/autosave_video", self.autosave_video)
        self.game_setting.set_value(
            "DEFAULT/autosave_video_set", self.autosave_video_set)
        self.game_setting.set_value(
            "DEFAULT/player_identifier", self.player_identifier)
        self.game_setting.set_value(
            "DEFAULT/race_identifier", self.race_identifier)
        self.game_setting.set_value(
            "DEFAULT/unique_identifier", self.unique_identifier)
        self.game_setting.set_value("DEFAULT/country", self.country)
        if (self.row, self.column, self.minenum) == BOARD_BEGINNER:
            self.game_setting.set_value("BEGINNER/gamemode", self.gameMode)
            self.game_setting.set_value(
                "BEGINNER/board_constraint", self.board_constraint)
            self.game_setting.set_value(
                "BEGINNER/attempt_times_limit", self.attempt_times_limit)
            self.game_setting.set_value("BEGINNER/pixsize", self.pixSize)
        elif (self.row, self.column, self.minenum) == BOARD_INTERMEDIATE:
            self.game_setting.set_value("INTERMEDIATE/gamemode", self.gameMode)
            self.game_setting.set_value(
                "INTERMEDIATE/board_constraint", self.board_constraint)
            self.game_setting.set_value(
                "INTERMEDIATE/attempt_times_limit", self.attempt_times_limit)
            self.game_setting.set_value("INTERMEDIATE/pixsize", self.pixSize)
        elif (self.row, self.column, self.minenum) == BOARD_EXPERT:
            self.game_setting.set_value("EXPERT/gamemode", self.gameMode)
            self.game_setting.set_value(
                "EXPERT/board_constraint", self.board_constraint)
            self.game_setting.set_value(
                "EXPERT/attempt_times_limit", self.attempt_times_limit)
            self.game_setting.set_value("EXPERT/pixsize", self.pixSize)
        else:
            self.game_setting.set_value("CUSTOM/gamemode", self.gameMode)
            self.game_setting.set_value(
                "CUSTOM/board_constraint", self.board_constraint)
            self.game_setting.set_value(
                "CUSTOM/attempt_times_limit", self.attempt_times_limit)
            self.game_setting.set_value("CUSTOM/pixsize", self.pixSize)

        self.game_setting.sync()
        self.Dialog.close()
