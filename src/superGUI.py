from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCore import Qt, QSize, QTimer
from PySide6.QtCore import QTranslator

from PySide6.QtWidgets import QApplication
import configparser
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
from utils.locale_detect import apply_first_launch_detection
from plugin_sdk import GameServerBridge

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
    minimum_counter = 0  # 最小化展示窗口有关
    # windowSizeState = 'loose'  # loose or tight

    @staticmethod
    def _adopt_legacy_data_dir(appdata_dir: Path, target: Path) -> None:
        """把旧版带版本号的数据目录（如 Metasweeper3.3.4）迁移为无版本目录。

        历史版本的数据目录名形如 Metasweeper<版本号>，每个版本各建一份，
        升级后数据"看似丢失"。从旧目录中挑选一份迁移到 target：有实际
        录像的优先 → 体积大的优先 → 版本号高的优先，避免把新版本首次
        启动生成的空壳目录误当成真数据。

        target 可能已被插件管理器提前创建（只含 .metasweeper 指针文件等
        隐藏文件），此时把旧目录内容逐项并入；target 已有实际数据则不动。
        """
        import re
        if target.exists():
            has_data = any(
                p.is_file() and not p.name.startswith('.')
                for p in target.iterdir())
            if not has_data and (target / 'replay').is_dir():
                has_data = any((target / 'replay').iterdir())
            if has_data:
                return  # 已有实际数据，不迁移

        candidates = []
        for path in appdata_dir.glob('Metasweeper[0-9]*'):
            if not path.is_dir():
                continue
            replay = path / 'replay'
            has_replay = replay.is_dir() and any(replay.iterdir())
            size = sum(f.stat().st_size for f in path.rglob('*') if f.is_file())
            # 目录名里的数字转成元组用于版本比较（"3.10" > "3.4"）
            nums = tuple(int(n) for n in re.findall(r'\d+', path.name))
            candidates.append((has_replay, size, nums, path))
        if not candidates:
            return
        best = max(candidates, key=lambda c: (c[0], c[1], c[2]))
        try:
            if target.exists():
                # 目录已存在（如插件管理器的指针目录）：逐项并入，同名跳过
                for item in best[3].iterdir():
                    dst = target / item.name
                    if not dst.exists():
                        item.rename(dst)
                # 旧目录迁空后清理掉
                if not any(best[3].iterdir()):
                    best[3].rmdir()
            else:
                best[3].rename(target)
        except OSError:
            pass  # 迁移失败则按全新目录处理，不影响启动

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
            # 数据目录不带版本号：升级、重装后原有数据不丢
            self.setting_path = appdata_dir / 'Metasweeper'
            # 一次性迁移：把旧版带版本号的目录（如 Metasweeper3.3.4）整体迁过来
            self._adopt_legacy_data_dir(appdata_dir, self.setting_path)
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
        elif self._can_write_to(r_path.with_name('gameSetting.ini')):
            self.setting_path = r_path.parent
        else:
            # 没权限，改用系统应用数据目录（Windows: %APPDATA%）
            appdata_dir = Path(os.environ['APPDATA'])
            # 数据目录不带版本号：升级、重装后原有数据不丢
            self.setting_path = appdata_dir / 'Metasweeper'
            # 一次性迁移：把旧版带版本号的目录（如 Metasweeper3.3.4）整体迁过来
            self._adopt_legacy_data_dir(appdata_dir, self.setting_path)
            self.setting_path.mkdir(parents=True, exist_ok=True)
        # r_path是打包后_internal外面那一层，和exe同一级
        self.r_path = r_path

        # 录像保存位置
        replay_path_dir = self.setting_path / 'replay'
        self.replay_path = str(replay_path_dir)
        replay_path_dir.mkdir(parents=True, exist_ok=True)
        # 记录了全局游戏设置
        game_setting_path = str(self.setting_path / 'gameSetting.ini')
        self.game_setting = IniConfig(game_setting_path)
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
        # 读配置后应用底部状态栏可见性。放在这里而不是
        # read_or_create_game_setting 内部：那个函数只读值、不调 UI 方法
        # （单测用 SimpleNamespace 构造宿主对象单独测它）
        self.apply_status_bar_visibility()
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
        self.label.setMinimumSize(
            QSize(self.pixSize*self.column + 8, self.pixSize*self.row + 8))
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
        # 收缩窗口至与界面精确贴合；不再锁定窗口尺寸，允许拖拽边缘缩放
        self.label.setFixedSize(QtCore.QSize(self.pixSize*self.column,
                                             self.pixSize*self.row))
        self.windowSizeState = 'tight'
        # 允许窗口向缩小方向拖拽到格子为最小尺寸(MIN_PIX_SIZE)为止
        mw = self.mainWindow
        # 吸附/布局自适应期间抑制拖拽判定，避免滚轮缩放引发的
        # 程序化窗口变化被误判为用户拖拽
        mw._suppress_drag = True
        # 停掉上一轮吸附 timer：每次调用都新建而不停旧的话，旧 timer
        # 泄漏且所有 timer 共享 minimum_counter，互相干扰吸附与状态清除
        if getattr(self, "timer_", None) is not None:
            self.timer_.stop()
        self.timer_ = QTimer()
        self.timer_.timeout.connect(self.__minimumWindow)
        self.timer_.start(1)

    def __minimumWindow(self):
        # 拖拽边缘期间不打断用户调整，松手后由 dragResizeFinished 吸附
        if self.mainWindow.flag_drag_border:
            return
        # minimumSizeHint 依赖布局缓存：棋盘刚 setFixedSize 过时直接取值
        # 会拿到旧棋盘（如高级）的滞后尺寸，据此抬高窗口 minimumSize 会把
        # 后续吸附 resize(新 hint) 卡死（窗口不贴合、拖拽失效）。先强制
        # 同步重算布局再测量
        mw = self.mainWindow
        layout = mw.layout()
        if layout is not None:
            layout.invalidate()
            layout.activate()
        hint = mw.minimumSizeHint()
        if hint.isValid():
            delta_w = (self.pixSize - MIN_PIX_SIZE) * self.column
            delta_h = (self.pixSize - MIN_PIX_SIZE) * self.row
            mw.setMinimumSize(max(1, hint.width() - delta_w),
                              max(1, hint.height() - delta_h))
            # 让窗口管理器按界面固有比例约束拖拽（macOS 原生等比锁）
            mw.set_interface_aspect(hint.width(), hint.height())
            # 程序化吸附打标记，避免被误判为用户拖拽
            mw._programmatic = True
            mw.resize(hint)
            mw._programmatic = False
        self.minimum_counter += 1
        # 收敛判定：窗口已与界面精确贴合（resize 后未被外力改走），提前
        # 结束吸附并复位拖拽抑制。此前固定跑满 100 轮，期间 _suppress_drag
        # 一直为 True：用户此刻开始拖边缘时 resizeEvent 被吞（dragResize
        # 不发、pixSize 不跟随），timer 又每轮 resize(hint) 把窗口弹回旧
        # 尺寸——表现为「拖拽调不了尺寸」+ 窗口在目标/hint 之间反复横跳
        # （游戏过程界面抖动）。贴合即停从根上斩断这条循环。
        if mw.width() == hint.width() and mw.height() == hint.height():
            self.minimum_counter = 0
            self.timer_.stop()
            mw._suppress_drag = False
            return
        if self.minimum_counter >= 100:
            self.minimum_counter = 0
            self.timer_.stop()
            mw._suppress_drag = False

    def __drag_scale_target(self):
        # 按棋盘框当前可容纳的空间，换算出整数格子边长
        layout = self.mainWindow.layout()
        if layout is not None:
            layout.activate()  # 立即重算布局，避免测量到滞后的棋盘框尺寸
        border = 2 * self.frame.lineWidth()
        avail_w = self.frame.width() - border
        avail_h = self.frame.height() - border
        if avail_w <= 0 or avail_h <= 0:
            return None
        pix = min(avail_w // self.column, avail_h // self.row)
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
        # 首次启动（设置文件中尚无 language 键）时自动检测语言/地区；
        # 必须先取 has_option 再调 get_or_set_value，否则默认值会先被写入
        first_launch = not self.game_setting.config.has_option(
            "DEFAULT", "language")
        self.language = self.game_setting.get_or_set_value(
            "DEFAULT/language", "en_US", str)
        if first_launch:
            self.language = apply_first_launch_detection(
                self.game_setting, self.country)
            if not self.country:
                self.country = self.game_setting.get_or_set_value(
                    "DEFAULT/country", "", str)
        self.end_then_flag = self.game_setting.get_or_set_value(
            "DEFAULT/end_then_flag", True, bool)
        self.cursor_limit = self.game_setting.get_or_set_value(
            "DEFAULT/cursor_limit", False, bool)
        self.double_click_restart = self.game_setting.get_or_set_value(
            'DEFAULT/double_click_restart', False, bool)
        # 开格打击感：棋盘抖动特效，默认关闭（2026-11-12 张老师要求：
        # 低分屏 DPR=1 时弱档 1 物理像素振幅=1 整逻辑像素，观感明显）
        self.board_shake = self.game_setting.get_or_set_value(
            "DEFAULT/board_shake", False, bool)
        self.label.shake_enabled = self.board_shake
        # 隐藏底部状态栏（玩家名/国旗行）：低分屏上该行固定 41px 高，
        # 约占窗口高度 1/5，隐藏后棋盘可用空间显著变大。默认显示。
        self.hide_status_bar = self.game_setting.get_or_set_value(
            "DEFAULT/hide_status_bar", False, bool)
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

    def apply_status_bar_visibility(self):
        """按 hide_status_bar 设置显示/隐藏底部状态栏（玩家名+国旗行）。

        Qt 布局对隐藏控件不保留占位，minimumSizeHint 随之缩小；
        切换后调用方需要再走一次 minimumWindow() 让窗口吸附贴合。
        """
        visible = not self.hide_status_bar
        self.label_info.setVisible(visible)
        self.label_flag.setVisible(visible)

    def _can_write_to(self, path: Path) -> bool:
        """检查是否有权限写入目标路径"""
        try:
            # 若文件不存在则尝试新建
            if not path.exists():
                path.touch(exist_ok=True)
                path.unlink()  # 删掉临时文件
            else:
                # 若文件存在则尝试写入一行
                with open(path, 'a', encoding='utf-8') as f:
                    f.write('')
            return True
        except Exception as e:
            logger.exception("Failed to write to path: %s", path)
            return False
