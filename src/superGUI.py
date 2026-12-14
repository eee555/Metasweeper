from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCore import QEvent, Qt
from PySide6.QtCore import QTranslator

from PySide6.QtWidgets import QApplication
import configparser
import math
import shutil
import tempfile
from PySide6.QtGui import QPalette, QPixmap, QIcon
from ui.ui_main_board import Ui_MainWindow
from pathlib import Path
from utils.path_utils import resource_path
from utils.pixmap_utils import render_svg_pixmap, scale_bitmap_pixmap
from dialogs.gameScoreBoard import gameScoreBoardManager
from country_name import country_name
import os
import sys
from typing import List, Tuple

from shared_types.events import LanguageChangeEvent
from shared_types.commands import SKIN_LED_KEYS, SKIN_FACE_KEYS
from config.constants import (
    APP_VERSION,
    BOARD_BEGINNER, BOARD_INTERMEDIATE, BOARD_EXPERT,
    FACE_SMILE, FACE_CLICK, FACE_LOST, FACE_WIN, FACE_SMILE_DOWN,
    LEVEL_NAME_BEGINNER, LEVEL_NAME_INTERMEDIATE, LEVEL_NAME_EXPERT, LEVEL_NAME_CUSTOM,
    READY, BOARD_READY, MIN_PIX_SIZE, MAX_PIX_SIZE,
)
from config.key_bindings import apply_bindings, load_bindings
from utils.app_logger import logger
from plugin_sdk import GameServerBridge
from app import data_paths

version = f"元{APP_VERSION}"
# AES-GCM 加密。请勿开发恶意篡改历史记录的工具，可以开发有益的应用。
STATS_DAT_KEY = bytes([173, 239, 218, 129, 84, 35, 95, 237,
                      23, 47, 166, 30, 121, 187, 124, 187])  # 16字节 AES-128 key


class IniConfig:
    def __init__(self, file_path):
        """
        初始化 IniConfig 对象
        :param file_path: 配置文件的路径
        """
        self.file_path = file_path
        # QSettings的键名是无序的，无法使用
        # ConfigParser会将%转义，而这里要求%是原义
        self.config = configparser.RawConfigParser()
        self.config.optionxform = str
        self.config.default_section = ""
        # 如果文件不存在则创建
        if not os.path.exists(file_path):
            with open(file_path, 'w', encoding="utf-8"):
                pass
        # 读取配置文件
        self.config.read(file_path, encoding="utf-8")

    def _parse_key(self, key):
        """
        解析 "section/key" 格式的键，返回节和键
        :param key: 格式为 "section/key" 的键
        :return: 节和键的元组
        """
        parts = key.split('/', 1)
        if len(parts) == 2:
            section, key = parts
        else:
            section = 'DEFAULT'
            key = parts[0]
        return section, key

    def value(self, key, default=None, value_type=str):
        """
        根据键获取值，如果键不存在则返回默认值
        :param key: 格式为 "section/key" 的键
        :param default: 键不存在时的默认值，默认为 None
        :param value_type: 值的类型，默认为字符串类型
        :return: 获取到的值或默认值
        """
        section, key = self._parse_key(key)
        if not self.config.has_section(section):
            return default
        if self.config.has_option(section, key):
            if value_type == int:
                return self.config.getint(section, key)
            elif value_type == float:
                return self.config.getfloat(section, key)
            elif value_type == bool:
                return self.config.getboolean(section, key)
            else:
                return self.config.get(section, key)
        else:
            return default

    def get_or_set_value(self, key, default=None, value_type=str):
        """
        获取值，如果键不存在则设置默认值并返回
        :param key: 格式为 "section/key" 的键
        :param default: 键不存在时的默认值，默认为 None
        :param value_type: 值的类型，默认为字符串类型
        :return: 获取到的值或默认值
        """
        section, key = self._parse_key(key)
        value = self.value(key=f"{section}/{key}",
                           default=default, value_type=value_type)
        if value == default:
            self.set_value(key=f"{section}/{key}", value=default)
        return value

    def get_or_set_section(self, section, default: List[Tuple[str, str]],
                           force_add=False) -> List[Tuple[str, str]]:
        """
        获取或设置 section 的内容。如果 section 为空，则重新设置为默认内容。
        :param section: 要获取或设置的 section 名称
        :param default: 默认的 section 内容，默认为 section_dict
        :param force_add: 是否强制补全default中的所有键
        :return: section 的内容
        """
        if not self.config.has_section(section):
            self.config.add_section(section)
            for (key, value) in default:
                self.config.set(section, str(key), str(value))
            return default
        if len(self.config[section]) == 0:
            for (key, value) in default:
                self.config.set(section, str(key), str(value))
            return default
        if force_add:
            for (key, value) in default:
                self.get_or_set_value(f"{section}/{key}", str(value))
        return list(self.config.items(section))

    def set_value(self, key, value):
        """
        设置键值对
        :param key: 格式为 "section/key" 的键
        :param value: 要设置的值
        """
        section, key = self._parse_key(key)
        if not self.config.has_section(section):
            self.config.add_section(section)
        self.config.set(section, key, str(value))

    def set_section(self, section, section_value: List[Tuple[str, str]]):
        """
        设置 section 的内容。全量替换。假如有重复的键，例如key，改为key, key(2), key(3)...
        key假如为空字符串，替换为行号的id
        :param section: 要获取或设置的 section 名称
        :param section_value: section 内容
        """
        # key假如为空字符串，替换为行号的id
        section_value = [(idv, v[1]) if v[0] == "" else v for (
            idv, v) in enumerate(section_value)]
        # 假如有重复的键，例如key，改为key, key(2), key(3)...
        key_set = set()
        for (idv, v) in enumerate(section_value):
            key = v[0]
            if key not in key_set:
                key_set.add(key)
            else:
                idx = 2
                while (new_key := key + f"({idx})") in key_set:
                    idx += 1
                key_set.add(new_key)
                section_value[idv] = (new_key, v[1])

        if not self.config.has_section(section):
            self.config.add_section(section)

        # 遍历并删除每个 option
        for option in list(self.config[section].keys()):
            self.config.remove_option(section, option)

        for (key, value) in section_value:
            self.set_value(f"{section}/{key}", str(value))

    def sync(self):
        """
        将内存中的配置写入文件
        """
        target = Path(self.file_path)
        temp_file = tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=target.parent,
            prefix=f".{target.name}.", suffix=".tmp", delete=False,
        )
        try:
            with temp_file as stream:
                self.config.write(stream)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_file.name, target)
        finally:
            Path(temp_file.name).unlink(missing_ok=True)


class Ui_MainWindow(Ui_MainWindow):

    def __init__(self, MainWindow, args):
        self.mainWindow = MainWindow
        self.setupUi(self.mainWindow)

        # 设置全局路径，需要读写权限
        # WindowsPath('f:/path/solvable-minesweeper/src/main.py')
        r_path = Path(args[0])
        if sys.platform == 'darwin':
            # macOS：可写数据统一放 ~/Library/Application Support，
            # 避免写入 .app 包内破坏代码签名封印
            appdata_dir = Path.home() / 'Library' / 'Application Support'
            self.setting_path = appdata_dir / ('Metasweeper' + version[1:])
            self.setting_path.mkdir(parents=True, exist_ok=True)
            # 一次性迁移旧版本写在 .app 包内的设置与录像
            for _name in ('gameSetting.ini', 'record.ini', 'scoreBoardSetting.ini'):
                _src, _dst = r_path.with_name(_name), self.setting_path / _name
                if _src.is_file() and not _dst.exists():
                    shutil.copy2(_src, _dst)
            _old_replay = r_path.with_name('replay')
            _new_replay = self.setting_path / 'replay'
            _new_replay.mkdir(parents=True, exist_ok=True)
            if _old_replay.is_dir() and not any(_new_replay.iterdir()):
                shutil.copytree(_old_replay, _new_replay, dirs_exist_ok=True)
            # macOS 不区分设置目录与数据目录，保持既有布局
            self.data_path = self.setting_path
        else:
            # 设置目录由安装规则决定，数据目录默认等于它、可配置（详见 app/data_paths.py）
            self.setting_path = data_paths.resolve_setting_dir(r_path)
            self.setting_path.mkdir(parents=True, exist_ok=True)
            self.data_path = data_paths.resolve_data_dir(self.setting_path)
            self.data_path.mkdir(parents=True, exist_ok=True)
        # r_path是打包后_internal外面那一层，和exe同一级
        self.r_path = r_path
        logger.info("设置目录：{}；数据目录：{}", self.setting_path, self.data_path)

        # 旧数据迁移：设置目录还没有迁移标记时执行一次
        self._migration_pending = False
        self._migration_sources: List[Path] = []
        self._migration_report = None
        if sys.platform != 'darwin' and data_paths.needs_migration(self.setting_path):
            self._migration_pending = True
            self._migration_sources = data_paths.legacy_data_dirs(
                r_path.parent, self.setting_path)
            self._migration_report = data_paths.migrate_settings(
                self.setting_path, self._migration_sources)
            _payload_report = data_paths.migrate_payload(
                self.data_path, self._migration_sources)
            if _payload_report.errors:
                logger.warning("数据迁移有 {} 个错误：{}",
                               len(_payload_report.errors),
                               _payload_report.errors[:3])

        # 记录了全局游戏设置
        game_setting_path = str(self.setting_path / 'gameSetting.ini')
        self.game_setting = IniConfig(game_setting_path)
        # 录像目录、统计记录与插件数据都在数据目录下
        self._refresh_storage_paths()
        self._finish_data_migration()
        # 个人记录，用来弹窗
        record_path = str(self.setting_path / 'record.ini')
        self.record_setting = IniConfig(record_path)

        self.ico_path = str(resource_path('media') / 'cat.ico')
        self.smileface_path = str(resource_path('media') / 'smileface.svg')
        self.clickface_path = str(resource_path('media') / 'clickface.svg')
        self.lostface_path = str(resource_path('media') / 'lostface.svg')
        self.winface_path = str(resource_path('media') / 'winface.svg')
        self.smilefacedown_path = str(
            resource_path('media') / 'smilefacedown.svg')
        self.LED0_path = str(resource_path('media') / 'LED0.png')
        self.LED1_path = str(resource_path('media') / 'LED1.png')
        self.LED2_path = str(resource_path('media') / 'LED2.png')
        self.LED3_path = str(resource_path('media') / 'LED3.png')
        self.LED4_path = str(resource_path('media') / 'LED4.png')
        self.LED5_path = str(resource_path('media') / 'LED5.png')
        self.LED6_path = str(resource_path('media') / 'LED6.png')
        self.LED7_path = str(resource_path('media') / 'LED7.png')
        self.LED8_path = str(resource_path('media') / 'LED8.png')
        self.LED9_path = str(resource_path('media') / 'LED9.png')

        # ── 皮肤内存源（纯内存热替换，由 app.skin_applier 写入）──
        # skin_faces: {FACE_*: 原始 QPixmap}，skin_leds: {0..9: 原始 QPixmap}
        # 这些字段不落盘，主进程退出即还原。国旗图案按需求不纳入换肤。
        self.skin_faces: dict[int, QPixmap] | None = None
        self.skin_leds: dict[int, QPixmap] | None = None
        # key -> 默认磁盘路径，供未覆盖的 key 逐项回退
        self.face_path_map = {
            FACE_SMILE: self.smileface_path, FACE_CLICK: self.clickface_path,
            FACE_LOST: self.lostface_path, FACE_WIN: self.winface_path,
            FACE_SMILE_DOWN: self.smilefacedown_path,
        }
        self.led_path_map = {
            0: self.LED0_path, 1: self.LED1_path, 2: self.LED2_path,
            3: self.LED3_path, 4: self.LED4_path, 5: self.LED5_path,
            6: self.LED6_path, 7: self.LED7_path, 8: self.LED8_path,
            9: self.LED9_path,
        }

        self.mainWindow.setWindowIcon(QIcon(self.ico_path))

        self.predefinedBoardPara = [{}] * 7
        # 缓存了6套游戏模式的配置，以减少快捷键切换模式时的io
        # gameMode = 0，1，2，3，4，5，6，7代表：
        # 标准、win7、经典无猜、强无猜、弱无猜、准无猜、强可猜、弱可猜

        self.read_or_create_record()
        self.label.setPath()
        self.label_2.setPath()

        self.readPredefinedBoardPara()
        self.read_or_create_game_setting()
        self.initMineArea()
        self.retranslateUi(MainWindow)

        self.trans = QTranslator()

        # 记录了计数器的配置，显示哪些指标等等
        score_board_path = str(self.setting_path / 'scoreBoardSetting.ini')
        self.score_board_setting = IniConfig(score_board_path)
        self.score_board_manager = gameScoreBoardManager(self.score_board_setting,
                                                         self.game_setting,
                                                         self.pixSize, MainWindow)
        # self.score_board_manager.ui.QWidget.move(_scoreBoardTop, _scoreBoardLeft)

        self.label_2.leftRelease.connect(self.gameRestart)
        self.MinenumTimeWigdet.mouseReleaseEvent = self.gameRestart

        self.label_2.setPixmap(self.pixmapNum[FACE_SMILE])
        self.label_2.setScaledContents(True)
        pe = QPalette()
        pe.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.black)  # 设置字体颜色
        self.label_info.setPalette(pe)         # 最下面的框
        self.label_info.setText(self.player_identifier)
        self.set_country_flag()

        self.frameShortcut1 = QtGui.QShortcut(
            QtGui.QKeySequence(QtCore.Qt.Key.Key_1), MainWindow)
        self.frameShortcut2 = QtGui.QShortcut(
            QtGui.QKeySequence(QtCore.Qt.Key.Key_2), MainWindow)
        self.frameShortcut3 = QtGui.QShortcut(
            QtGui.QKeySequence(QtCore.Qt.Key.Key_3), MainWindow)
        self.frameShortcut5 = QtGui.QShortcut(
            QtGui.QKeySequence(QtCore.Qt.Key.Key_4), MainWindow)
        self.frameShortcut6 = QtGui.QShortcut(
            QtGui.QKeySequence(QtCore.Qt.Key.Key_5), MainWindow)
        self.frameShortcut7 = QtGui.QShortcut(
            QtGui.QKeySequence(QtCore.Qt.Key.Key_6), MainWindow)
        self.frameShortcut4 = QtGui.QShortcut(
            QtGui.QKeySequence(QtCore.Qt.Key.Key_F2), MainWindow)
        self.frameShortcutF3 = QtGui.QShortcut(
            QtGui.QKeySequence(QtCore.Qt.Key.Key_F3), MainWindow)
        self.frameShortcutCursorLimit = QtGui.QShortcut(
            QtGui.QKeySequence(QtCore.Qt.Key.Key_F4), MainWindow)
        self.frameShortcutCursorLimit.setContext(
            QtCore.Qt.ShortcutContext.ApplicationShortcut)
        self.frameShortcutCursorLimit.setAutoRepeat(False)
        self.frameShortcut8 = QtGui.QShortcut(
            QtGui.QKeySequence(QtCore.Qt.Key.Key_Space), MainWindow)
        self.frameShortcut8.setAutoRepeat(False)
        self.frameShortcut9 = QtGui.QShortcut(
            QtGui.QKeySequence("Ctrl+Space"), MainWindow)
        if sys.platform == "darwin":
            # macOS 上 Qt 把 "Ctrl" 映射为 ⌘，故原快捷键实际是 ⌘Space，
            # 被系统 Spotlight 占用；⌃Space 又被输入源切换热键占用——
            # 该按键组合在 mac 上永远到不了应用，内置截图无法触发。
            # 补充 ⌘⇧A（Qt 写作 "Ctrl+Shift+A"，与微信截图一致，系统未占用）。
            # ⌘Space 保留，供已在系统设置改键的用户使用。
            self.frameShortcut9_mac = QtGui.QShortcut(
                QtGui.QKeySequence("Ctrl+Shift+A"), MainWindow)
        self.shortcut_hidden_score_board = QtGui.QShortcut(
            QtGui.QKeySequence(QtCore.Qt.Key.Key_Slash), MainWindow)  # /键隐藏计数器

        self.shortcut_copy_board = QtGui.QShortcut(
            QtGui.QKeySequence("Ctrl+C"), MainWindow)
        self.shortcut_copy_board.activated.connect(lambda: self.copy_board())

        self.shortcut_paste_board = QtGui.QShortcut(
            QtGui.QKeySequence("Ctrl+V"), MainWindow)
        self.shortcut_paste_board.activated.connect(lambda: self.paste_board())

        self.key_binding_values = load_bindings(self.game_setting)
        apply_bindings(self, self.key_binding_values)

        QtCore.QMetaObject.connectSlotsByName(MainWindow)

        self.minimumWindow()

    def initMineArea(self):

        # self.label.set_rcp(self.row, self.column, self.pixSize)
        self.label.setMinimumSize(self.label.board_pixel_size())
        self.label.leftPressed.connect(self.mineAreaLeftPressed)
        self.label.leftRelease.connect(self.mineAreaLeftRelease)
        self.label.leftDoubleRelease.connect(self.mineAreaLeftDoubleRelease)
        self.label.leftAndRightPressed.connect(
            self.mineAreaLeftAndRightPressed)
        # self.label.leftAndRightRelease.connect(self.mineAreaLeftAndRightRelease)
        self.label.rightPressed.connect(self.mineAreaRightPressed)
        self.label.rightRelease.connect(self.mineAreaRightRelease)
        self.label.mouseMove.connect(self.mineMouseMove)
        self.label.mousewheelEvent.connect(
            lambda x, y, z: self.resizeWheel(x, y, z))
        self.label_11.mousewheelEvent.connect(self.mineNumWheel)
        self.label_12.mousewheelEvent.connect(self.mineNumWheel)
        self.label_13.mousewheelEvent.connect(self.mineNumWheel)

        # 拖拽窗口边缘调整大小：棋盘区域优先吃掉多余空间，界面比例随之缩放
        self.mainWindow.dragResize.connect(self.apply_drag_scale)
        self.mainWindow.dragResizeFinished.connect(self.finish_drag_scale)
        self.frame.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding,
                                 QtWidgets.QSizePolicy.Policy.Expanding)
        self.verticalLayout_2.setStretch(0, 1)    # frame_1 优先于底部信息行伸展
        self.verticalLayout.setStretch(1, 1)      # 板区行优先于 LED 计数条伸展
        self.horizontalLayout_2.setStretch(1, 1)  # 棋盘框优先于两侧弹簧伸展

        self.mainWindow.keyRelease.connect(self.mineKeyReleaseEvent)

        self.label.setObjectName("label")

    def importLEDPic(self, pixSize):
        # 导入原始资源到 pixmapNumPix / pixmapLEDNumPix，再统一缩放。
        # 有内存皮肤源时优先取内存（可逐 key 回退到磁盘默认资源）。
        faces = self.skin_faces
        leds = self.skin_leds
        self.pixmapNumPix = {
            key: (faces[key] if faces and key in faces
                  else QPixmap(self.face_path_map[key]))
            for key in SKIN_FACE_KEYS
        }
        self.pixmapLEDNumPix = {
            key: (leds[key] if leds and key in leds
                  else QPixmap(self.led_path_map[key]))
            for key in SKIN_LED_KEYS
        }
        # 统一按「目标尺寸 × 屏幕 DPR」出图，避免 Retina 屏上位图 DPR=1
        # 被整体拉伸导致的发糊：磁盘默认表情是 SVG，矢量重栅格化；
        # 内存皮肤位图与 LED PNG（无论皮肤或磁盘）走物理分辨率平滑缩放。
        dpr = self.mainWindow.devicePixelRatioF()
        face_size = int(pixSize * 1.5)
        self.pixmapNum = {
            key: (scale_bitmap_pixmap(source, face_size, face_size, dpr)
                  if faces and key in faces
                  else render_svg_pixmap(self.face_path_map[key],
                                         face_size, face_size, dpr))
            for key, source in self.pixmapNumPix.items()
        }
        # 以上是笑脸；以下是上方LED数字的图片（比例 208/368 沿用原逻辑）
        led_width = int(pixSize * 1.5 * 208 / 368)
        self.pixmapLEDNum = {
            key: scale_bitmap_pixmap(value, led_width, face_size, dpr)
            for key, value in self.pixmapLEDNumPix.items()
        }

    def reimportLEDPic(self, pixSize):
        # 重新从磁盘/内存皮肤源导入并缩放到希望的尺寸、比例
        self.importLEDPic(pixSize)

    def readPredefinedBoardPara(self):
        # 从配置中更新出快捷键1, 2, 3, 4、5、6的定义(0是自定义)
        s = [
            ("gamemode", 0),
            ("row", 8),
            ("column", 8),
            ("pixsize", 20),
            ("mine_num", 10),
            ("board_constraint", ""),
            ("attempt_times_limit", 100000),
        ]
        s = self.game_setting.get_or_set_section("CUSTOM", s, True)
        self.predefinedBoardPara[0] = {k: int(v) if isinstance(
            v, str) and v.isdigit() else v for (k, v) in s}
        s = [
            ("gamemode", 0),
            ("row", 8),
            ("column", 8),
            ("pixsize", 20),
            ("mine_num", 10),
            ("board_constraint", ""),
            ("attempt_times_limit", 100000),
        ]
        s = self.game_setting.get_or_set_section("BEGINNER", s, True)
        self.predefinedBoardPara[1] = {k: int(v) if isinstance(
            v, str) and v.isdigit() else v for (k, v) in s}
        s = [
            ("gamemode", 0),
            ("row", 16),
            ("column", 16),
            ("pixsize", 20),
            ("mine_num", 40),
            ("board_constraint", ""),
            ("attempt_times_limit", 100000),
        ]
        s = self.game_setting.get_or_set_section("INTERMEDIATE", s, True)
        self.predefinedBoardPara[2] = {k: int(v) if isinstance(
            v, str) and v.isdigit() else v for (k, v) in s}
        s = [
            ("gamemode", 0),
            ("row", 16),
            ("column", 30),
            ("pixsize", 20),
            ("mine_num", 99),
            ("board_constraint", ""),
            ("attempt_times_limit", 100000),
        ]
        s = self.game_setting.get_or_set_section("EXPERT", s, True)
        self.predefinedBoardPara[3] = {k: int(v) if isinstance(
            v, str) and v.isdigit() else v for (k, v) in s}
        s = [
            ("gamemode", 5),
            ("row", 16),
            ("column", 16),
            ("pixsize", 20),
            ("mine_num", 72),
            ("board_constraint", ""),
            ("attempt_times_limit", 100000),
        ]
        s = self.game_setting.get_or_set_section("CUSTOM_PRESET_4", s, True)
        self.predefinedBoardPara[4] = {k: int(v) if isinstance(
            v, str) and v.isdigit() else v for (k, v) in s}
        s = [
            ("gamemode", 5),
            ("row", 16),
            ("column", 30),
            ("pixsize", 20),
            ("mine_num", 120),
            ("board_constraint", ""),
            ("attempt_times_limit", 100000),
        ]
        s = self.game_setting.get_or_set_section("CUSTOM_PRESET_5", s, True)
        self.predefinedBoardPara[5] = {k: int(v) if isinstance(
            v, str) and v.isdigit() else v for (k, v) in s}
        s = [
            ("gamemode", 5),
            ("row", 24),
            ("column", 36),
            ("pixsize", 20),
            ("mine_num", 200),
            ("board_constraint", ""),
            ("attempt_times_limit", 100000),
        ]
        s = self.game_setting.get_or_set_section("CUSTOM_PRESET_6", s, True)
        self.predefinedBoardPara[6] = {k: int(v) if isinstance(
            v, str) and v.isdigit() else v for (k, v) in s}

    def minimumWindow(self):
        """历史调用名：所有尺寸同步统一走 apply_board_geometry()。"""
        self.apply_board_geometry()

    def board_pixel_size(self, pixSize=None):
        """棋盘控件的目标尺寸（按绘制格距向上取整，避免末尾裁切）。"""
        return self.label.board_pixel_size(pixSize)

    def _pix_size_for(self, width, height, hint):
        """给定窗口可用宽高，反推能放得下的最大格子边长。"""
        chrome_w = hint.width() - self.label.width()
        chrome_h = hint.height() - self.label.height()
        usable_w = width - chrome_w
        usable_h = height - chrome_h
        if usable_w <= 0 or usable_h <= 0:
            return MIN_PIX_SIZE
        pix = min(usable_w // self.column, usable_h // self.row)
        return max(MIN_PIX_SIZE, min(MAX_PIX_SIZE, int(pix)))

    def _apply_clamped_pix_size(self, pix, reason):
        """窗口放不下目标尺寸时反向收紧格子，保证窗口与棋盘不脱钩。"""
        if pix >= self.pixSize or getattr(self, "_geometry_clamping", False):
            return False
        self.last_geometry_clamp = (reason, self.pixSize, pix)
        self._geometry_clamping = True
        try:
            self.pixSize = pix  # 走 setter 重出图并再次同步尺寸
        finally:
            self._geometry_clamping = False
        return True

    def _sync_layout(self):
        """同步刷新整条布局链，避免 minimumSizeHint() 取到上一帧的缓存。

        棋盘 setFixedSize 后，LayoutRequest 是逐层异步上抛的（label→frame→
        frame_1→centralwidget→主窗口），一次 sendPostedEvents 只推进一层，
        多轮之后 hint 才稳定。只 invalidate/activate 顶层布局拿到的仍是旧
        hint，窗口会比棋盘慢一步：放大时棋盘被框裁掉一条、缩小时右侧留白。
        """
        layout = self.mainWindow.layout()
        for _ in range(6):
            QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
            if layout is not None:
                layout.invalidate()
                layout.activate()

    def apply_board_geometry(self):
        """唯一尺寸入口：一次调用内同步棋盘控件与主窗口尺寸。

        给定 pixSize，先按绘制格距算出棋盘控件尺寸，再据布局 hint 直接
        resize 窗口。不置抑制标志、不起 timer，滚轮缩放 / 拖拽 / 切级别 /
        DPR 变化都走这里，因此不存在「格子变了窗口没吸附」的中间态。
        窗口被屏幕或窗口管理器钳制时反向收紧 pixSize，避免两者脱钩。
        """
        mw = self.mainWindow
        pixSize = self.pixSize
        mw._programmatic = True
        try:
            self.label.setFixedSize(self.board_pixel_size(pixSize))
            self._sync_layout()
            hint = mw.minimumSizeHint()
            if not hint.isValid():
                return
            if not getattr(self, "_geometry_clamping", False):
                screen = mw.screen() or QApplication.primaryScreen()
                if screen is not None:
                    avail = screen.availableGeometry()
                    if avail.width() > 0 and avail.height() > 0 and (
                            hint.width() > avail.width()
                            or hint.height() > avail.height()):
                        fit = self._pix_size_for(
                            avail.width(), avail.height(), hint)
                        if self._apply_clamped_pix_size(fit, "screen"):
                            return
            delta_w = (pixSize - MIN_PIX_SIZE) * self.column
            delta_h = (pixSize - MIN_PIX_SIZE) * self.row
            # 允许窗口向缩小方向拖到 MIN_PIX_SIZE，放大方向由 hint 定
            mw.setMinimumSize(max(1, hint.width() - delta_w),
                              max(1, hint.height() - delta_h))
            # 让窗口管理器按界面固有比例约束拖拽（macOS 原生等比锁）
            mw.set_interface_aspect(hint.width(), hint.height())
            mw.resize(hint)
            if mw.flag_drag_border:
                # 同步拖拽基准，避免下一帧把这次吸附算成用户拖拽增量
                mw._last_drag_w, mw._last_drag_h = mw.width(), mw.height()
        finally:
            mw._programmatic = False
        if mw.flag_drag_border or mw.isMaximized() or mw.isFullScreen():
            return
        if (mw.width(), mw.height()) != (hint.width(), hint.height()):
            # 窗口管理器仍钳制（屏幕边界/系统上限）：按实际尺寸反钳
            fit = self._pix_size_for(mw.width(), mw.height(), hint)
            if self._apply_clamped_pix_size(fit, "window"):
                return
            self.last_geometry_mismatch = (
                hint.width(), hint.height(), mw.width(), mw.height())

    def __drag_scale_target(self):
        # 按棋盘框当前可容纳的空间，换算出整数格子边长。
        # 必须以设备像素为基准换算：绘制格距是 round(pixSize*dpr)/dpr，
        # 若直接用 avail//column（逻辑像素）反推，非整数 DPR 下会比当前
        # pixSize 少 1，吸附后再触发拖拽事件就会出现无谓的来回抖动。
        layout = self.mainWindow.layout()
        if layout is not None:
            layout.activate()  # 立即重算布局，避免测量到滞后的棋盘框尺寸
        border = 2 * self.frame.lineWidth()
        avail_w = self.frame.width() - border
        avail_h = self.frame.height() - border
        if avail_w <= 0 or avail_h <= 0:
            return None
        dpr = self.label.devicePixelRatioF() or 1.0
        pitch_dev = min(math.floor(avail_w * dpr) // self.column,
                        math.floor(avail_h * dpr) // self.row)
        # round(pixSize*dpr) <= pitch_dev  =>  pixSize <= (pitch_dev+0.5)/dpr
        pix = int(math.floor((pitch_dev + 0.5) / dpr))
        return max(MIN_PIX_SIZE, min(MAX_PIX_SIZE, pix))

    def apply_drag_scale(self):
        # 拖拽边缘调整窗口大小：界面比例实时跟随（仅未开局时生效，防止局面被重置）
        if self.game_state != READY or\
                self.label.ms_board.game_board_state != BOARD_READY:
            return
        pix = self.__drag_scale_target()
        if pix and pix != self.pixSize:
            self.pixSize = pix

    def finish_drag_scale(self):
        # 松手：把比例调整到位，并让窗口吸附到与界面精确贴合的大小
        if self.game_state == READY and\
                self.label.ms_board.game_board_state == BOARD_READY:
            pix = self.__drag_scale_target()
            if pix and pix != self.pixSize:
                self.pixSize = pix
        self.minimumWindow()

    def trans_language(self, language=""):
        if not language:
            language = self.language
        app = QApplication.instance()
        if language != "zh_CN":
            self.trans.load(str(resource_path(language + '.qm')))
            app.installTranslator(self.trans)
            self.retranslateUi(self.mainWindow)
            self.score_board_manager.retranslateUi(
                self.score_board_manager.ui.QWidget)
            self._retranslate_video_control()
        else:
            app.removeTranslator(self.trans)
            self.retranslateUi(self.mainWindow)
            self.score_board_manager.retranslateUi(
                self.score_board_manager.ui.QWidget)
            self._retranslate_video_control()
        self.game_setting.set_value("DEFAULT/language", language)
        self.game_setting.sync()
        # mm.updata_ini(self.game_setting_path, [("DEFAULT", "language", language)])
        if language != self.language:
            self.language = language
            GameServerBridge.instance().send_event(LanguageChangeEvent(language=language))

    def _retranslate_video_control(self):
        if not hasattr(self, "ui_video_control"):
            return
        try:
            self.ui_video_control.retranslateUi(self.ui_video_control.QWidget)
            self.ui_video_control.retranslate_dynamic_ui()
        except (AttributeError, RuntimeError):
            return

    def read_or_create_game_setting(self):
        '''
        读取或创建游戏设置。
        '''
        transparency = self.game_setting.get_or_set_value(
            'DEFAULT/transparency', 100, int)
        self.mainWindow.setWindowOpacity(transparency / 100)
        mainWinTop = self.game_setting.get_or_set_value(
            "DEFAULT/mainwintop", 100, int)
        mainWinLeft = self.game_setting.get_or_set_value(
            "DEFAULT/mainwinleft", 200, int)

        window_width = self.mainWindow.width()
        window_height = self.mainWindow.height()
        screen = QtGui.QGuiApplication.primaryScreen()
        screen_geometry = screen.geometry()
        screen_width = screen_geometry.width()
        screen_height = screen_geometry.height()
        if mainWinLeft < 0:
            mainWinLeft = 0
        elif mainWinLeft + window_width > screen_width:
            mainWinLeft = screen_width - window_width
        if mainWinTop < 0:
            mainWinTop = 0
        elif mainWinTop + window_height > screen_height:
            mainWinTop = screen_height - window_height
        # 考虑设置导致窗口移出屏幕外（例如使用拓展屏）。然而执行此初始化方法时，屏幕尚未
        # 画局面，因此尺寸较完全初始化后偏小，仍有可能有半个窗口在屏幕外，当然这不影响使用。
        self.mainWindow.move(mainWinLeft, mainWinTop)

        self._row: int = self.game_setting.get_or_set_value(
            "DEFAULT/row", 16, int)
        self._column: int = self.game_setting.get_or_set_value(
            "DEFAULT/column", 30, int)
        self._minenum: int = self.game_setting.get_or_set_value(
            "DEFAULT/minenum", 99, int)
        self.mineUnFlagedNum = self.minenum
        # “自动重开比例”，大于等于该比例时，不自动重开。负号表示禁用，负数表示禁用的值。0相当于禁用，但可以编辑。
        self.auto_replay = self.game_setting.get_or_set_value(
            "DEFAULT/auto_replay", -30, int)
        # self.allow_auto_replay = self.game_setting.get_or_set_value("DEFAULT/allow_auto_replay", True, bool)
        # 是否自动弹窗
        self.auto_notification = self.game_setting.get_or_set_value(
            "DEFAULT/auto_notification", True, bool)
        # 是否启用插件系统（插件管理器、ZMQ 服务与事件发送）
        self.plugins_enabled = self.game_setting.get_or_set_value(
            "DEFAULT/plugins_enabled", True, bool)
        self.player_identifier = self.game_setting.get_or_set_value(
            "DEFAULT/player_identifier", "匿名玩家(anonymous player)", str)
        self.race_identifier = self.game_setting.get_or_set_value(
            "DEFAULT/race_identifier", "", str)
        self.unique_identifier = self.game_setting.get_or_set_value(
            "DEFAULT/unique_identifier", "", str)
        self.country = self.game_setting.get_or_set_value(
            "DEFAULT/country", "", str)
        # 是否自动保存录像。开启时，自动保存所有扫完的、正式的录像。假如要其他保存策略，应使用插件来完成。
        self.autosave_video = self.game_setting.get_or_set_value(
            "DEFAULT/autosave_video", True, bool)
        self.autosave_video_set = self.game_setting.get_or_set_value(
            "DEFAULT/autosave_video_set", False, bool)
        # 是否永远使用筛选法取得无猜局面
        self.filter_forever = self.game_setting.get_or_set_value(
            "DEFAULT/filter_forever", False, bool)
        self.language = self.game_setting.get_or_set_value(
            "DEFAULT/language", "en_US", str)
        self.end_then_flag = self.game_setting.get_or_set_value(
            "DEFAULT/end_then_flag", True, bool)
        self.cursor_limit = self.game_setting.get_or_set_value(
            "DEFAULT/cursor_limit", False, bool)
        self.double_click_restart = self.game_setting.get_or_set_value(
            'DEFAULT/double_click_restart', False, bool)
        # 开格震动特效，默认关闭
        self.board_shake = self.game_setting.get_or_set_value(
            "DEFAULT/board_shake", False, bool)
        self.label.shake_enabled = self.board_shake
        if (self.row, self.column, self.minenum) == BOARD_BEGINNER:
            level = LEVEL_NAME_BEGINNER
        elif (self.row, self.column, self.minenum) == BOARD_INTERMEDIATE:
            level = LEVEL_NAME_INTERMEDIATE
        elif (self.row, self.column, self.minenum) == BOARD_EXPERT:
            level = LEVEL_NAME_EXPERT
        else:
            level = LEVEL_NAME_CUSTOM
        self.pixSize = self.game_setting.get_or_set_value(
            f"{level}/pixsize", 20, int)
        self.label.set_rcp(self.row, self.column, self.pixSize)
        self.gameMode = self.game_setting.get_or_set_value(
            f"{level}/gamemode", 0, int)
        self.board_constraint = self.game_setting.get_or_set_value(
            f"{level}/board_constraint", "", str)
        self.attempt_times_limit = self.game_setting.get_or_set_value(
            f"{level}/attempt_times_limit", 100000, int)
        self.game_setting.sync()

    def read_or_create_record(self):
        record_key_name_list = ["BFLAG", "BNF", "BWIN7", "BSS", "BWS", "BCS", "BTBS", "BSG",
                                "BWG", "IFLAG", "INF", "IWIN7", "ISS", "IWS", "ICS", "ITBS",
                                "ISG", "IWG", "EFLAG", "ENF", "EWIN7", "ESS", "EWS", "ECS",
                                "ETBS", "ESG", "EWG",
                                # 递归模式（evf 11-16）：双击递归、标雷递归、双击标雷递归、
                                # 无猜双击递归、无猜标雷递归、无猜双击标雷递归
                                "BCR", "BFR", "BCFR", "BNCR", "BNFR", "BNCFR",
                                "ICR", "IFR", "ICFR", "INCR", "INFR", "INCFR",
                                "ECR", "EFR", "ECFR", "ENCR", "ENFR", "ENCFR"]
        self.record_key_name_list = record_key_name_list + \
            ["BEGINNER", "INTERMEDIATE", "EXPERT"]
        # self.record = {}
        record_norm = [
            ('rtime', 999.999),
            ('bbbv_s', 0.000),
            ('stnb', 0.000),
            ('ioe', 0.000),
            ('path', 999999.999),
            ('rqp', 999999.999),
        ]
        for k in record_key_name_list:
            self.record_setting.get_or_set_section(k, record_norm, True)
        self.record_setting.get_or_set_section("BEGINNER",
                                               [(i, 999.999)
                                                for i in range(1, 55)],
                                               True)
        self.record_setting.get_or_set_section("INTERMEDIATE",
                                               [(i, 999.999)
                                                for i in range(1, 217)],
                                               True)
        self.record_setting.get_or_set_section("EXPERT",
                                               [(i, 999.999)
                                                for i in range(1, 382)],
                                               True)
        self.record_setting.sync()

    def set_country_flag(self, country=None):
        '''
        设置右下角国旗图案。尽一切可能解析录像中的国旗。
        例如，在vsweep中，国家是用户手动输入的，可能出现”中国“、”China“、”china“、”CN“、
        ”cn“等情况，全部应该要正确解析。
        不修改self.country变量
        '''
        if country == None:
            country = self.country
        if country == None:
            self.label_flag.clear()
            self.label_flag.update()
            return
        if country not in country_name:
            country = country.capitalize()
        if country not in country_name:
            file_path = resource_path('media') / (country.lower() + ".svg")
            if os.path.exists(file_path):
                flag_name = file_path
            else:
                self.label_flag.clear()
                self.label_flag.update()
                return
        else:
            flag_name = resource_path(
                'media') / (country_name[country] + ".svg")
        pixmap = QPixmap(str(flag_name)).scaled(51, 31)
        self.label_flag.setPixmap(pixmap)
        self.label_flag.update()

    def _refresh_storage_paths(self) -> None:
        """按数据目录重新计算录像目录与统计记录位置。

        录像恒为 ``<数据目录>/replay``；数据目录失效（如移动盘拔出）时，
        启动阶段已回退到设置目录，这里再做一次可写性兜底。
        """
        self.replay_path = str(self._ensure_dir(
            data_paths.replay_dir(self.data_path),
            data_paths.replay_dir(self.setting_path)))
        self.stats_path = self.data_path / data_paths.STATS_FILE

    def _ensure_dir(self, preferred: Path, fallback: Path) -> Path:
        if data_paths.is_dir_writable(preferred):
            return Path(preferred)
        logger.warning("目录不可写，回退到 %s（原路径 %s）", fallback, preferred)
        Path(fallback).mkdir(parents=True, exist_ok=True)
        return Path(fallback)

    def change_data_dir(self, new_dir: Path, migrate: bool) -> Tuple[bool, str]:
        """切换数据目录并写入指针（重启后生效）。

        ``migrate`` 为真时把 stats.dat / data/ / replay/ / onnx 复制到新目录；
        复制或写指针失败时返回 False 并保持原目录继续可用（源文件不会被删除
        或修改）。指针写在设置目录里，不随数据目录移动。
        """
        new_dir = Path(new_dir)
        current = Path(self.data_path)
        if data_paths.same_path(new_dir, current):
            return True, "数据目录未变化。"
        if not data_paths.is_dir_writable(new_dir):
            return False, f"新数据目录不可写：{new_dir}"
        if migrate:
            report = data_paths.migrate_data_dir(current, new_dir)
            if report.errors:
                logger.warning("数据目录迁移有 {} 个错误，保持原目录", len(report.errors))
                return False, ("迁移失败，仍使用原数据目录：\n"
                               + "\n".join(report.errors[:5]))
        else:
            report = data_paths.MigrationReport(data_dir=new_dir, skipped=True)
        data_paths.write_migration_marker(new_dir, report)
        if data_paths.same_path(new_dir, self.setting_path):
            data_paths.clear_data_dir_pointer(self.setting_path)
        elif not data_paths.write_data_dir_pointer(self.setting_path, new_dir):
            return False, "无法写入数据目录指针，仍使用原数据目录。"
        logger.info("数据目录已切换到 {}（重启后生效）", new_dir)
        return True, str(new_dir)

    def _finish_data_migration(self) -> None:
        """启动迁移只做一次：写入标记，避免重复复制。"""
        if not self._migration_pending:
            return
        report = self._migration_report or data_paths.MigrationReport(
            data_dir=self.setting_path)
        report.sources = list(self._migration_sources)
        data_paths.write_migration_marker(self.setting_path, report)
        if report.sources or report.replay_count:
            logger.info(
                "数据迁移完成：来源 %s，复制录像 %s 个",
                [str(path) for path in report.sources], report.replay_count)
        self._migration_pending = False

