# 左侧计时器
from ui.ui_score_board import Ui_Form
from ui.uiComponents import RoundQWidget
from utils.safe_eval import VariableNotReady, referenced_names, safe_eval
from utils.app_logger import logger
from config.constants import BOARD_READY, BOARD_PLAYING, BOARD_WIN, BOARD_LOSS, MAX_PIX_SIZE
from config.key_bindings import wheel_modifier
from PySide6 import QtWidgets
from PySide6.QtWidgets import QTableWidgetItem, QAbstractItemDelegate, QApplication
from PySide6.QtGui import QBrush, QColor, QPixmap, QShortcut, QTransform
from PySide6 import QtCore, QtGui
from utils.path_utils import resource_path
from utils.helpers import place_detached_panel


# 只有结算后（index_type >= 2）才有值的指标；其余名字在游戏中随时可取。
# mine_num / optimal_clicks 也放在这里：避免游戏中每次刷新都去算 optimal_clicks。
DEFERRED_NAMES = frozenset({
    "rtime", "etime", "bbbv", "bbbv_s", "zini", "hzini", "bbbv_solved",
    "op", "isl", "stnb", "ioe", "thrp", "corr", "ce", "ce_s", "rce",
    "lce", "dce", "rqp", "qg", "pluck", "mine_num", "optimal_clicks",
})


# 公式里可接受的旧写法：键是规范名（必须真实存在于 providers），
# 值是该指标接受的别名元组。加别名往对应元组里加一项，加指标加一行。
NAME_ALIASES = {
    "bbbv": ("bv",),
    "bbbv_solved": ("solved_bbbv",),
    "op": ("opening",),
    "cl": ("click",),
    "isl": ("island",),
    "double": ("chording",),
    "minenum": ("mine_num",),
    "column": ("width",),
    "row": ("height",),
    "e_path": ("epath",),
    "c_path": ("cpath",),
}

# 别名小写 -> 规范名：启动时反转一次，运行期只查表不遍历。
# 作用域是标识符本身，只归一化名字，不碰表达式文本与字符串字面量。
_ALIAS_TO_NAME = {
    alias.lower(): name
    for name, aliases in NAME_ALIASES.items()
    for alias in aliases
}


def normalize_name(name: str) -> str:
    """公式里的标识符 -> 规范名：大小写不敏感，未登记的别名小写后原样返回。"""
    lowered = name.lower()
    return _ALIAS_TO_NAME.get(lowered, lowered)


def get_optimal_clicks_or_skip(board):
    """已结算局面的 optimal clicks；只有 16×30-99 及以下尺寸才计算，超出返回 '--'。"""
    if board.row > 16 or board.column > 30 or board.mine_num > 99:
        return '--'
    try:
        return board.optimal_clicks
    except Exception:
        return '--'


def evaluate_row(expression, namespace):
    '''求值一行公式，返回 (显示文案, 是否永久错误)。

    变量暂时没有值（VariableNotReady）只显示 '--'，不算错误：
    等数据齐了这一行会自己恢复，不会像旧实现那样被永久打成 error。
    '''
    try:
        return str(safe_eval(expression, namespace)), False
    except VariableNotReady:
        return '--', False
    except Exception:
        return 'error', True


class ScoreBoardNamespace:
    """计数器的选择性命名空间：只取公式真正引用到的变量。

    自由变量由 `safe_eval.referenced_names` 静态收集（含 f-string 里的替换域），
    取值函数由 GUI 注册成「名字 -> f(board)」。一屏公式用不到的重指标
    （pluck、optimal_clicks 等）连 getter 都不会被调用。
    """

    def __init__(self, deferred_names=DEFERRED_NAMES):
        self.values = {}
        self.providers = {}
        # 延时集合也归一成规范名，才能和 required_names 对齐（如 mine_num -> minenum）
        self.deferred_names = frozenset(
            normalize_name(name) for name in deferred_names)
        self.required_names = frozenset()

    @staticmethod
    def collect(expressions):
        """收集一批表达式引用到的名字（归一成规范名）；语法不合法的行直接跳过。"""
        names = set()
        for expression in expressions:
            try:
                names |= {normalize_name(name)
                          for name in referenced_names(expression)}
            except Exception:
                continue
        return frozenset(names)

    def set_providers(self, providers):
        """注册「规范名 -> f(board)」。必须在 refresh 之前完成。"""
        self.providers = dict(providers)

    def set_expressions(self, expressions):
        """公式集变化（初始化、编辑、增删行）时重算并集。"""
        self.required_names = self.collect(expressions)

    def refresh(self, board, index_type):
        """按需刷新：只构造 required_names 里、当前 index_type 可用的键。"""
        for name in self.required_names:
            if index_type < 2 and name in self.deferred_names:
                continue
            provider = self.providers.get(name)
            if provider is None:
                continue
            try:
                self.values[name] = provider(board)
            except Exception:
                # 取值失败等同「暂时没有」，求值时表现为 VariableNotReady
                continue
        return self.values

    def resolve(self, name):
        """求值期取值：公式里写的名字先归一化，再查已算好的值。

        未命中的名字按「暂时没有值」处理，由 evaluate_row 显示 '--'。
        """
        try:
            return self.values[normalize_name(name)]
        except KeyError:
            raise VariableNotReady("变量 %r 当前没有值" % name) from None

    def unknown_names(self, expressions=None):
        """公式引用了、但没人提供取值函数的名字（保存时提示用）。"""
        names = self.collect(expressions if expressions is not None else ())
        return sorted(names - set(self.providers))


class ScoreBoardWidget(RoundQWidget):
    shown = QtCore.Signal()
    # 圆角面板右边界在 9px 阴影内缩处（与 RoundMixin.paintEvent 一致）
    EDGE_INSET = 9
    # 面板右边缘的命中区宽度（px）：面板边框内 6px，再往内多铺 1px 补上
    # 「表格右边缘 → 面板边框」的那 1px 缝，鼠标不会掉进窗口拖动里。
    EDGE_GRIP_WIDTH = 7

    def __init__(self, parent=None, game_setting=None):
        super().__init__(parent)
        self._on_ctrl_wheel = None
        self._game_setting = game_setting
        # 面板右边缘拖动：与表格右边缘共用同一个回调
        self.column_drag_handler = None
        self._edge_drag_x = None
        self._edge_drag_moved = False
        self.setMouseTracking(True)

    def showEvent(self, event):
        super().showEvent(event)
        self.shown.emit()

    def set_ctrl_wheel_handler(self, handler):
        self._on_ctrl_wheel = handler

    def _in_edge_grip(self, x: int) -> bool:
        """右边缘命中区：从面板右边界（阴影内缩处）向内取一格。"""
        return x >= self.width() - self.EDGE_INSET - self.EDGE_GRIP_WIDTH

    def mousePressEvent(self, event):
        if (event.button() == QtCore.Qt.MouseButton.LeftButton
                and self.column_drag_handler is not None
                and self._in_edge_grip(event.position().toPoint().x())):
            self._edge_drag_x = event.globalPosition().toPoint().x()
            self._edge_drag_moved = False
            self.setCursor(QtCore.Qt.CursorShape.SplitHCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._edge_drag_x is not None:
            dx = event.globalPosition().toPoint().x() - self._edge_drag_x
            if dx:
                self._edge_drag_moved = True
                self.column_drag_handler('edge', dx, False)
            event.accept()
            return
        hovering = (not self._dragging
                    and self.column_drag_handler is not None
                    and self._in_edge_grip(event.position().toPoint().x()))
        self.setCursor(QtCore.Qt.CursorShape.SplitHCursor if hovering
                       else QtCore.Qt.CursorShape.ArrowCursor)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if (self._edge_drag_x is not None
                and event.button() == QtCore.Qt.MouseButton.LeftButton):
            moved = self._edge_drag_moved
            dx = event.globalPosition().toPoint().x() - self._edge_drag_x
            self._edge_drag_x = None
            self._edge_drag_moved = False
            if moved:
                self.column_drag_handler('edge', dx, True)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event):
        if self._edge_drag_x is None:
            self.setCursor(QtCore.Qt.CursorShape.ArrowCursor)
        super().leaveEvent(event)

    def wheelEvent(self, event):
        modifier = (wheel_modifier(self._game_setting) if self._game_setting
                    else QtCore.Qt.KeyboardModifier.ControlModifier)
        if self._on_ctrl_wheel and QApplication.keyboardModifiers() == modifier:
            angle = event.angleDelta().y()
            if angle > 0:
                self._on_ctrl_wheel(1)
            elif angle < 0:
                self._on_ctrl_wheel(-1)
            event.accept()
            return
        super().wheelEvent(event)


class ui_Form(Ui_Form):
    # barSetMineNum = QtCore.pyqtSignal(int)
    # barSetMineNumCalPoss = QtCore.pyqtSignal(int)
    # doubleClick = QtCore.pyqtSignal (int, int)
    # leftClick = QtCore.pyqtSignal (int, int)
    # 设计基准：主界面 pixSize = 26 时，计时器各尺寸（80,150,25...）为基准值
    BASE_PIX = 26
    # apply_scale 的缩放下限为 10/12（最小号基准字号 12 不小于 10px），
    # pix_size 低于 BASE_PIX*10/12≈21.7 后所有尺寸都不再变化。
    # 可交互的最小值直接取该临界点，避免滚轮继续空转到一个看不见的更小值，
    # 否则反向放大时要先把这段死区滚回来才会变大（表现为“不能立即放大”）。
    MIN_PIX = (BASE_PIX * 10 + 11) // 12  # 22

    # 两列列宽以「基准 26px 时的等效像素」为单位保存，实际宽度 = int(units * scale)。
    # 这样 Ctrl+滚轮缩放后按 units 重算时，手动拖出来的列宽比例不会被重置。
    BASE_COL0_UNITS = 80
    BASE_COL1_UNITS = 150
    # 两列各自的最小宽度（同为 units，随缩放一起变化）
    MIN_COL0_UNITS = 40
    MIN_COL1_UNITS = 60

    def __init__(self, pix_size, parent, game_setting=None):
        self.QWidget = ScoreBoardWidget(parent, game_setting)
        self.setupUi(self.QWidget)
        self._skin_colors: dict[str, str | None] = {}
        self._frame_background_active = False
        self._frame_background_source: QPixmap | None = None
        self._frame_palette_snapshot = None
        self._table_palette_default = self.tableWidget.palette()
        self._viewport_palette_default = self.tableWidget.viewport().palette()
        self._viewport_auto_fill_default = (
            self.tableWidget.viewport().autoFillBackground())
        self.QWidget.shown.connect(self._restore_frame_background_after_show)

        self.QWidget.setWindowIcon(QtGui.QIcon(
            str(resource_path('media') / 'cat.ico')))
        self._game_setting = game_setting
        self.scale = max(pix_size / self.BASE_PIX, 10 / 12)
        self.col0_units = self._load_column_units(
            'scoreboard_col0_units', self.BASE_COL0_UNITS, self.MIN_COL0_UNITS)
        self.col1_units = self._load_column_units(
            'scoreboard_col1_units', self.BASE_COL1_UNITS, self.MIN_COL1_UNITS)
        self._drag_units = None
        # 表格中缝/右边缘与面板右边缘的拖动都走同一套列宽计算
        self.tableWidget.column_drag_handler = self._on_column_drag
        self.QWidget.column_drag_handler = self._on_column_drag
        self.apply_scale(pix_size)

    def _restore_frame_background_after_show(self) -> None:
        """Qt 首次 show/polish 会重设 view palette，布局完成后重铺共享 SVG。"""
        if self._frame_background_source is None:
            return
        QtCore.QTimer.singleShot(
            0, lambda: self.apply_frame_background(self._frame_background_source)
            if self._frame_background_source is not None else None)

    def _style_item(self, item: QTableWidgetItem, row: int) -> None:
        """对表格项直接设置 brush，确保 Qt 样式委托不会绘制回白底。"""
        # 统一单元格底色，避免 QTableWidget 的行交替绘制覆盖 item brush。
        bg = None if self._frame_background_active else self._skin_colors.get("sb_bg")
        fg = self._skin_colors.get("sb_text")
        item.setBackground(QBrush(QColor(bg)) if bg else QBrush())
        item.setForeground(QBrush(QColor(fg)) if fg else QBrush())

    def apply_frame_background(self, pixmap: QPixmap | None) -> None:
        """让计数器用同一张完整 SVG 背景，不裁成窗口/单元格贴图。"""
        active = pixmap is not None and not pixmap.isNull()
        table = self.tableWidget
        viewport = table.viewport()
        if active:
            if not self._frame_background_active:
                self._frame_palette_snapshot = (
                    table.palette(), viewport.palette(),
                    table.autoFillBackground(), viewport.autoFillBackground(),
                    table.styleSheet(), table.font(),
                )
            self._frame_background_active = True
            self._frame_background_source = pixmap
            # 圆角面板和 viewport 共用一张完整图的等比例区域，不创建局部裁切图。
            inner_size = self.QWidget.size()
            inner_size.setWidth(max(1, inner_size.width() - 9))
            inner_size.setHeight(max(1, inner_size.height() - 9))
            panel_pixmap = pixmap.scaled(
                inner_size,
                QtCore.Qt.AspectRatioMode.IgnoreAspectRatio,
                QtCore.Qt.TransformationMode.SmoothTransformation,
            )
            self.QWidget.skin_bg_pixmap = panel_pixmap

            # 移除表格 QSS 背景，让 Base texture 负责整幅 SVG；保留字号到 QFont。
            self.tableWidget.setStyleSheet("")
            table_font = self.tableWidget.font()
            table_font.setPixelSize(max(1, int(15 * max(
                self.pix_size / self.BASE_PIX, 10 / 12))))
            self.tableWidget.setFont(table_font)

            # viewport 使用同一整幅面板纹理，通过 brush transform 对齐到 panel
            # 坐标，不裁成图片。Item 无背景 brush，只绘制文字。
            viewport_origin = viewport.mapTo(self.QWidget, QtCore.QPoint(0, 0))
            texture = QBrush(panel_pixmap)
            transform = QTransform()
            transform.translate(viewport_origin.x() - 9,
                                viewport_origin.y() - 9)
            texture.setTransform(transform)
            palette = table.palette()
            palette.setBrush(QtGui.QPalette.ColorRole.Base, texture)
            palette.setBrush(QtGui.QPalette.ColorRole.AlternateBase, texture)
            grid_color = self._skin_colors.get("sb_grid")
            if grid_color:
                palette.setColor(QtGui.QPalette.ColorRole.Mid,
                                 QColor(grid_color))
            table.setPalette(palette)
            viewport.setPalette(palette)
            table.setAutoFillBackground(True)
            viewport.setAutoFillBackground(True)
            for row in range(table.rowCount()):
                for column in range(table.columnCount()):
                    item = table.item(row, column)
                    if item is not None:
                        self._style_item(item, row)
        else:
            self._frame_background_active = False
            self._frame_background_source = None
            self.QWidget.skin_bg_pixmap = None
            if self._frame_palette_snapshot is not None:
                (table_palette, viewport_palette, table_fill, viewport_fill,
                 table_stylesheet, table_font) = self._frame_palette_snapshot
                table.setPalette(table_palette)
                viewport.setPalette(viewport_palette)
                table.setAutoFillBackground(table_fill)
                viewport.setAutoFillBackground(viewport_fill)
                table.setStyleSheet(table_stylesheet)
                table.setFont(table_font)
                self._frame_palette_snapshot = None
            else:
                table.setPalette(self._table_palette_default)
                viewport.setPalette(self._viewport_palette_default)
                viewport.setAutoFillBackground(self._viewport_auto_fill_default)
            self.apply_skin_colors(self._skin_colors)

        for row in range(table.rowCount()):
            for column in range(table.columnCount()):
                item = table.item(row, column)
                if item is not None:
                    self._style_item(item, row)
        self.QWidget.update()
        viewport.update()

    def apply_skin_colors(self, colors: dict[str, str | None] | None) -> None:
        """更新计数器配色，并立即应用到当前所有表格项。"""
        self._skin_colors = dict(colors or {})
        for row in range(self.tableWidget.rowCount()):
            for column in range(self.tableWidget.columnCount()):
                item = self.tableWidget.item(row, column)
                if item is not None:
                    self._style_item(item, row)
        self.tableWidget.viewport().update()

    def apply_scale(self, pix_size):
        # 统一兜底：低于可见临界点的值只会产生空转，直接钳到最小可见值
        pix_size = max(self.MIN_PIX, pix_size)
        self.pix_size = pix_size
        # 最小缩放：最小号基准字号(12) 不小于 10px
        scale = max(pix_size / self.BASE_PIX, 10 / 12)
        self.scale = scale

        col0 = max(1, int(self.col0_units * scale))
        col1 = max(1, int(self.col1_units * scale))
        fs_label = max(1, int(12 * scale))
        fs_table = max(1, int(15 * scale))
        btn_h = max(1, int(15 * scale))
        label_h = max(1, int(27 * scale))

        self.tableWidget.setColumnWidth(0, col0)
        self.tableWidget.setColumnWidth(1, col1)
        font = self.tableWidget.font()
        font.setPointSize(fs_table)
        fm = QtGui.QFontMetrics(font)
        row_h = fm.height() + 2
        vh = self.tableWidget.verticalHeader()
        vh.setDefaultSectionSize(row_h)
        vh.show()
        for r in range(self.tableWidget.rowCount()):
            vh.resizeSection(r, row_h)
        vh.hide()

        font = self.label_counter.font()
        font.setPointSize(fs_label)
        self.label_counter.setFont(font)
        self.label_counter.setMinimumHeight(label_h)
        self.label_counter.setMaximumHeight(label_h)

        # 皮肤配色：apply_scale 每次都会重设样式表，需把皮肤规则一起拼回来，
        # 否则滚轮缩放后计数器会变回默认配色。
        skin_table_qss = ""
        try:
            from app import skin_applier
            skin_table_qss = skin_applier._SCORE_BOARD_QSS_EXTRA.get(
                "sb_table_rules", "")
        except Exception:
            pass
        self.tableWidget.setStyleSheet(
            f"font-size: {fs_table}px; {skin_table_qss}".strip())

        self.pushButton_add.setMinimumHeight(btn_h)
        self.pushButton_add.setMaximumHeight(btn_h)

        self._fix_widget_size()
        if self._frame_background_source is not None:
            self.apply_frame_background(self._frame_background_source)

    def _fix_widget_size(self):
        self.QWidget.setMinimumSize(0, 0)
        self.QWidget.setMaximumSize(99999, 99999)
        self.QWidget.layout().setSizeConstraint(QtWidgets.QLayout.SizeConstraint.SetDefaultConstraint)
        m = self.QWidget.layout().contentsMargins()
        sp = self.QWidget.layout().spacing() or 0
        fw = self.tableWidget.frameWidth()
        n_rows = self.tableWidget.rowCount()
        col0 = self.tableWidget.columnWidth(0)
        col1 = self.tableWidget.columnWidth(1)
        row_h = self.tableWidget.verticalHeader().defaultSectionSize()
        table_w = col0 + col1 + 2 * fw
        table_h = n_rows * row_h + 2 * fw
        self.tableWidget.setFixedSize(table_w, table_h)
        total_w = m.left() + table_w + m.right()
        total_h = (m.top()
                   + self.label_counter.minimumHeight() + sp
                   + table_h + sp
                   + self.pushButton_add.minimumHeight()
                   + m.bottom())
        self.QWidget.setFixedSize(total_w, total_h)

    def _load_column_units(self, key: str, default: int, minimum: int) -> float:
        """从设置 ini 读一列的列宽 units；缺失或损坏时用默认值，且不低于下限。"""
        value = float(default)
        if self._game_setting is not None:
            try:
                value = float(self._game_setting.value(
                    f"DEFAULT/{key}", default, float))
            except (TypeError, ValueError):
                value = float(default)
        return max(float(minimum), value)

    def _save_column_units(self) -> None:
        """拖动结束才落盘，避免拖一次写几百次 ini。"""
        if self._game_setting is None:
            return
        self._game_setting.set_value(
            "DEFAULT/scoreboard_col0_units", round(self.col0_units, 3))
        self._game_setting.set_value(
            "DEFAULT/scoreboard_col1_units", round(self.col1_units, 3))
        self._game_setting.sync()

    def _on_column_drag(self, kind: str, dx: int, finished: bool) -> None:
        """列宽拖动：中缝保持两列总 units 不变重新分配，右边缘只改第二列。"""
        if self._drag_units is None:
            self._drag_units = (self.col0_units, self.col1_units)
        units0, units1 = self._drag_units
        delta = dx / self.scale
        if kind == 'divider':
            total = units0 + units1
            upper = max(self.MIN_COL0_UNITS, total - self.MIN_COL1_UNITS)
            units0 = min(max(units0 + delta, self.MIN_COL0_UNITS), upper)
            units1 = total - units0
        else:
            units1 = max(units1 + delta, self.MIN_COL1_UNITS)
        self._apply_column_units(units0, units1, clamp_right=kind == 'edge')
        if finished:
            self._drag_units = None
            self._save_column_units()

    def _apply_column_units(self, units0: float, units1: float,
                            clamp_right: bool) -> None:
        """按 units 改两列宽度，并同步控件尺寸与整幅面板背景。

        clamp_right=True（拖右边缘）时左边缘完全不动、右边缘跟着鼠标走，
        宽度上限取「面板左边缘到屏幕可用区右边界」，超出就收住。
        """
        col0 = max(1, int(units0 * self.scale))
        col1 = max(1, int(units1 * self.scale))
        if clamp_right:
            col1 = min(col1, self._edge_drag_max_total() - col0)
            col1 = max(col1, 1, int(self.MIN_COL1_UNITS * self.scale))
        # 像素宽度没变化就不必重铺整幅 SVG（拖动时每个鼠标事件都会走到这里）
        if (self.tableWidget.columnWidth(0) == col0
                and self.tableWidget.columnWidth(1) == col1):
            return
        self.col0_units = col0 / self.scale
        self.col1_units = col1 / self.scale
        self.tableWidget.setColumnWidth(0, col0)
        self.tableWidget.setColumnWidth(1, col1)
        self._fix_widget_size()
        if self._frame_background_source is not None:
            self.apply_frame_background(self._frame_background_source)

    def _edge_drag_max_total(self) -> int:
        """拖右边缘时允许的最大 col0+col1：面板左边缘到屏幕可用区右边的距离。"""
        panel = self.QWidget
        m = panel.layout().contentsMargins()
        fw = self.tableWidget.frameWidth()
        avail = panel.screen().availableGeometry()
        return max(0, avail.right() + 1 - panel.geometry().x()
                   - m.left() - m.right() - 2 * fw)

    def show(self, index_value_list: list[str]):
        # 更新数值,指标数量不变
        for idx in range(self.tableWidget.rowCount()):
            item = QTableWidgetItem(index_value_list[idx])
            self._style_item(item, idx)
            self.tableWidget.setItem(idx, 1, item)

    def reshow(self, index_name_list: list[str], index_value_list: list[str]):
        # 更新数值、指标。指标数量可能变
        self.tableWidget.setRowCount(len(index_name_list))
        self._fix_widget_size()
        for idx, i in enumerate(index_name_list):
            item = QTableWidgetItem(i)
            self._style_item(item, idx)
            self.tableWidget.setItem(idx, 0, item)
        self.show(index_value_list)

    def setSignal(self):
        ...

    def setParameter(self):
        ...

    def processParameter(self):
        ...


class gameScoreBoardManager():
    # 管理精确定时器
    # 5种表达式
    # game_static = ["race_designator", "mode"]
    # game_dynamic = ["rtime", "left", "right", "double", "cl", "left_s",
    #                 "right_s", "double_s", "path", "flag", "flag_s"]
    # video_static = ["bbbv", "op", "isl", "cell0", "cell1", "cell2", "cell3",
    #                 "cell4", "cell5", "cell6", "cell7", "cell8", "fps"]
    # video_dynamic = ["etime", "stnb", "rqp", "ioe", "thrp", "corr", "ce",
    #                  "ce_s", "bbbv_solved", "bbbv_s", "op_solved", "isl_solved"]
    game_index = ["race_designator", "mode", "rtime", "left", "right", "double",
                  "cl", "left_s", "right_s", "double_s", "path", "flag", "flag_s"]
    video_index = ["bbbv", "op", "isl", "cell0", "cell1", "cell2", "cell3",
                   "cell4", "cell5", "cell6", "cell7", "cell8", "fps", "etime",
                   "stnb", "rqp", "qg", "ioe", "thrp", "corr", "ce",
                   "ce_s", "bbbv_solved", "bbbv_s", "op_solved", "isl_solved",
                   "pluck", "zini", "hzini", "optimal_clicks"]

    # is_visible = False
    # 5、错误的表达式，一旦算出报错，永远不再算，显示error
    def __init__(self, score_board_setting, game_setting, pix_size, parent):
        # 从文件中读取指标并设置
        # self.ms_board = None
        self.namespace_provider = ScoreBoardNamespace(DEFERRED_NAMES)
        # 求值用的解析器：公式里的名字先归一化别名，再查已算好的值
        self.namespace = self.namespace_provider.resolve
        self.scoreboard_pixsize = game_setting.value(
            "DEFAULT/scoreboard_pixsize", pix_size, int)
        self.scoreboard_pixsize = max(ui_Form.MIN_PIX, min(
            MAX_PIX_SIZE, self.scoreboard_pixsize))

        # 时间与定时器
        self.total_time = 0.0  # total_time = delta_time + rtime
        self.delta_time = 0.0

        self.initialized = False
        self.game_setting = game_setting
        self.score_board_setting = score_board_setting
        default_config = [
            ("游戏模式", "mode"),
            ("RTime", "f'{time:.3f}'"),
            ("Est RTime", "f'{etime:.3f}'"),
            ("3BV", "f'{bbbv_solved}/{bbbv}'"),
            ("3BV/s", "f'{bbbv_s:.3f}'"),
            ("OC/zini", "'--/'+f'{zini}@{zini/max(etime,1e-6):.3f}' if row>16 or column>30 or mine_num>99 else f'{optimal_clicks}/{zini}@{zini/max(etime,1e-6):.3f}'"),
            ("Ops", "op"),
            ("Isls", "isl"),
            ("Left", "f'{left}@{left_s:.3f}'"),
            ("Right", "f'{right}@{right_s:.3f}'"),
            ("Double", "f'{double}@{double_s:.3f}'"),
            ("STNB", "f'{stnb:.3f}'"),
            ("IOE", "f'{ioe:.3f}'"),
            ("Thrp", "f'{thrp:.3f}'"),
            ("Corr", "f'{corr:.3f}'"),
            ("EPath/CPath/Path", "f'{e_path:.1f}/{c_path:.1f}/{path:.1f}'"),
            ("Pluck", "f'{pluck:.3f}'"),
        ]
        self.score_board_items = self.score_board_setting.get_or_set_section(
            "DEFAULT", default_config)

        self.score_board_setting.sync()

        self.update_score_board_items_type()
        self.index_num = len(self.score_board_items_type)
        self.ui = ui_Form(self.scoreboard_pixsize, parent, self.game_setting)
        self.ui.QWidget.set_ctrl_wheel_handler(self.adjust_scale)
        self.ui.tableWidget.doubleClicked.connect(self.__table_change)
        self.ui.tableWidget.clicked.connect(self.__table_ok)
        # self.ui.tableWidget.cellChanged.connect(self.__cell_changed)
        self.ui.pushButton_add.clicked.connect(self.__add_blank_line)
        self.ui.QWidget.closeEvent_.connect(self.close)
        QShortcut(QtGui.QKeySequence(QtCore.Qt.Key.Key_Return), self.ui.QWidget).\
            activated.connect(self.__table_ok)
        # 无记忆位置时首次启动：贴合主窗口左侧、顶边对齐；有记忆位置时
        # 钳制回主窗口所在屏幕，防止扩展屏断开后面板留在屏幕外不可见
        place_detached_panel(
            self.ui.QWidget, parent,
            game_setting.value("DEFAULT/scoreboardtop", None, int),
            game_setting.value("DEFAULT/scoreboardleft", None, int))
        self.editing_row = -1  # -1不在编辑状态，-2不能编辑（正在游戏）
        self.editing_column = -1

    def update_score_board_items_type(self):
        self.score_board_items_type = []
        # 整理出计时器上各指标的类型，1表示游戏时更新，2表示录像、游戏时更新
        for i in self.score_board_items:
            expression_i = i[1]
            for j in self.video_index:
                if j in expression_i:
                    self.score_board_items_type.append(2)
                    break
            else:
                self.score_board_items_type.append(1)
        # 公式变了，重新收集自由变量并集：命名空间只取这些名字
        self.namespace_provider.set_expressions(
            [expression for _, expression in self.score_board_items])

    def set_variable_providers(self, providers: dict):
        '''注册「变量名 -> f(board)」取值表。取名只发生在被公式引用时。'''
        self.namespace_provider.set_providers(providers)
        self.namespace_provider.set_expressions(
            [expression for _, expression in self.score_board_items])

    def warn_unknown_names(self, expression):
        '''公式里出现了没有取值函数的名字时记一笔，避免只能在运行时才发现。'''
        unknown = self.namespace_provider.unknown_names([expression])
        if unknown:
            logger.warning(
                "计数器公式引用了未知变量，将显示 '--'：%s | %s",
                ", ".join(unknown), expression)
        return unknown

    def reset(self):
        # 清零到默认
        ...

    def cal_index_value(self, ms_board, index_type):
        # 原地修改指标数值
        self.update_namespace(ms_board, index_type)
        index_value = []
        # for (idx, (_, expression), _type) in enumerate(zip(self.score_board_items, self.score_board_items_type)):
        for idx in range(len(self.score_board_items)):
            _type = self.score_board_items_type[idx]
            expression = self.score_board_items[idx][1]
            if _type <= index_type:
                text, fatal = evaluate_row(expression, self.namespace)
                if fatal:
                    self.score_board_items_type[idx] = 5
                index_value.append(text)
            elif _type == 5:
                index_value.append('error')
            else:
                index_value.append('--')
        return index_value

    # def set_current_time(self, current_time):
    #     #
    #     self.current_time = current_time
    #     self.ms_board.set_current_time(current_time)

    def visible(self):
        # 仅控制可见性
        self.ui.QWidget.show()

    def invisible(self):
        # 仅控制可见性
        self.ui.QWidget.hide()

    def adjust_scale(self, delta: int):
        new_size = self.scoreboard_pixsize + delta
        new_size = max(ui_Form.MIN_PIX, min(MAX_PIX_SIZE, new_size))
        if new_size == self.scoreboard_pixsize:
            return
        self.scoreboard_pixsize = new_size
        self.ui.apply_scale(self.scoreboard_pixsize)
        if hasattr(self, 'ms_board') and self.ms_board is not None:
            self.reshow(self.ms_board)

    def update_namespace(self, ms_board, index_type):
        # 选择性更新：只取本屏公式引用到、且当前 index_type 可用的名字
        self.namespace_provider.refresh(ms_board, index_type)

    def show(self, ms_board, index_type):
        # 刷新，指标数量不变。游戏过程中用。index_type是2
        # race_designator", "mode"]
        # game_dynamic = ["rtime", "left", "right", "double", "cl", "left_s",
        #                 "right_s", "double_s", "path", "flag", "flag_s"]
        # video_static = ["bbbv", "op", "isl", "cell0", "cell1", "cell2", "cell3",
        #                 "cell4", "cell5", "cell6", "cell7", "cell8", "fps"]
        # video_dynamic = ["etime", "stnb", "rqp", "qg", "ioe", "thrp", "corr", "ce",
        #                  "ce_s", "bbbv_solved", "bbbv_s", "op_solved", "isl_solved
        self.ms_board = ms_board
        index_value_list = self.cal_index_value(ms_board, index_type)
        self.ui.show(index_value_list)
        # if self.ui.QWidget.isVisible():
        #     self.visible()

    def reshow(self, ms_board, index_type=0):
        if not index_type:
            if self.ms_board.game_board_state == BOARD_READY\
                or self.ms_board.game_board_state == BOARD_PLAYING\
                    or self.ms_board.game_board_state == 5:
                index_type = 1
            elif self.ms_board.game_board_state == BOARD_WIN\
                    or self.ms_board.game_board_state == BOARD_LOSS:
                index_type = 2
            elif self.ms_board.game_board_state == 6:
                index_type = 3

        # 指标数量有变。增删指标用。游戏开始前。index_type是2
        self.ms_board = ms_board
        index_value_list = self.cal_index_value(ms_board, index_type)
        self.ui.reshow([i[0]
                       for i in self.score_board_items], index_value_list)
        # self.visible()
        ...

    # 重写窗口的翻译方法。主要是模式的翻译问题
    def retranslateUi(self, Form):
        self.ui.retranslateUi(Form)
        if hasattr(self, "ms_board"):
            # mode 由取值表实时翻译，这里只要重画一次
            self.show(self.ms_board, index_type=1)

    def __table_change(self, e):
        # 编辑开始时，把数值换成公式
        if e.column() == 1 and self.editing_row == -1:
            r = e.row()
            self.editing_row = r
            self.editing_column = 1
            self.ui.tableWidget.editItem(self.ui.tableWidget.item(r, 1))
            item = QTableWidgetItem(self.score_board_items[r][1])
            self.ui._style_item(item, r)
            self.ui.tableWidget.setItem(r, 1, item)
        elif e.column() == 0 and self.editing_row == -1:
            r = e.row()
            self.editing_row = r
            self.editing_column = 0
            self.ui.tableWidget.editItem(self.ui.tableWidget.item(r, 0))

    def __table_ok(self, e=None):
        # 编辑完成后的回调，e is None表示是回车键结束的
        if e is None or (self.editing_row >= 0 and self.editing_column >= 0 and (self.editing_row != e.row() or
                                                                                 self.editing_column != e.column())):
            # 编辑完成后修改指标值
            editor = self.ui.tableWidget.focusWidget()
            if editor is not None and hasattr(editor, 'text'):
                new_formula = editor.text()
                self.ui.tableWidget.closeEditor(
                    editor, QAbstractItemDelegate.EndEditHint.SubmitModelCache)
            else:
                item = self.ui.tableWidget.item(
                    self.editing_row, self.editing_column)
                new_formula = item.text() if item is not None else ''

            if self.editing_column == 0:
                if not new_formula:
                    # 删除键名后并完成编辑后，删除此指标
                    self.score_board_items.pop(self.editing_row)
                    self.score_board_items_type.pop(self.editing_row)
                else:
                    # 正常修改键名
                    self.score_board_items[self.editing_row] = (
                        new_formula, self.score_board_items[self.editing_row][1])
            else:
                # 正常修改公式
                self.score_board_items[self.editing_row] = (
                    self.score_board_items[self.editing_row][0], new_formula)
                self.update_score_board_items_type()
                self.warn_unknown_names(new_formula)
            self.reshow(self.ms_board)
            self.editing_row = -1
            self.editing_column = -1

    # def __cell_changed(self, x, y):
    #     # 把计数器里的公式改成新设置的公式
    #     if y == 0:
    #         t = self.ui.tableWidget.item(x, y).text()
    #         if self.score_board_items[x][0] != t:
    #             self.score_board_items[x][0] = self.ui.tableWidget.item(x, 0).text()

    def __add_blank_line(self):
        # 添加一个空开的行，并刷新显示
        self.score_board_items.append(["", ""])
        self.score_board_items_type.append(1)
        self.reshow(self.ms_board)

    def close(self):
        self.score_board_setting.set_section("DEFAULT", self.score_board_items)
        self.score_board_setting.sync()
        # 注意：ini 键名历史原因是 top/left 反着存 y/x
        self.game_setting.set_value(
            "DEFAULT/scoreboardtop", self.ui.QWidget.x())
        self.game_setting.set_value(
            "DEFAULT/scoreboardleft", self.ui.QWidget.y())
        self.game_setting.set_value(
            "DEFAULT/scoreboard_pixsize", self.scoreboard_pixsize)
        self.game_setting.sync()
