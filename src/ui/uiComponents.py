# -*- coding: utf-8 -*-
"""
Created on Wed Aug 11 20:04:25 2021

@author: jia32
"""
from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtWidgets import QWidget, QDialog, QComboBox
from PySide6.QtCore import (
    Qt, QRectF, Signal, QEvent, QStringListModel, QSortFilterProxyModel,
)
from PySide6.QtGui import QPainter, QPainterPath, QBrush, QColor, QPixmap
from PySide6.QtWidgets import QCompleter
from utils.path_utils import resource_path
# ui相关的小组件，非窗口

GLOBAL_QSS = """
QSpinBox, QLineEdit {
    border-width: 2px;
    border-radius: 8px;
    border-style: solid;
    border-top-color: qlineargradient(spread:pad, x1:0.5, y1:1, x2:0.5, y2:0, stop:0 #85b7e3, stop:1 #9ec1db);
    border-right-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, stop:0 #85b7e3, stop:1 #9ec1db);
    border-bottom-color: qlineargradient(spread:pad, x1:0.5, y1:0, x2:0.5, y2:1, stop:0 #85b7e3, stop:1 #9ec1db);
    border-left-color: qlineargradient(spread:pad, x1:1, y1:0, x2:0, y2:0, stop:0 #85b7e3, stop:1 #9ec1db);
    background-color: #f4f4f4;
    color: #3d3d3d;
    font-family: "Microsoft YaHei", "微软雅黑", "Segoe UI", Arial, sans-serif;
    font-size: 14pt;
}
                                   
QPushButton {
    background-color: #00A2E8;
    color: white;
    border: none;
    color:white;
    font-family: "Microsoft YaHei", "微软雅黑", "Segoe UI", Arial, sans-serif;
    font-size: 16pt;
    font-weight: bold;
}

/* 设置页「文件位置」行的辅助按钮（选择… / 默认）：
   与输入框同排，用更小的字号加内边距，让文字四周留白、不被文字撑满。 */
QPushButton#pushButton_data_dir,
QPushButton#pushButton_data_dir_reset {
    font-size: 12pt;
    padding: 5px 12px;
}

QComboBox {
    border-width: 2px;
    border-radius: 8px;
    border-style: solid;
    border-top-color: qlineargradient(spread:pad, x1:0.5, y1:1, x2:0.5, y2:0, stop:0 #85b7e3, stop:1 #9ec1db);
    border-right-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, stop:0 #85b7e3, stop:1 #9ec1db);
    border-bottom-color: qlineargradient(spread:pad, x1:0.5, y1:0, x2:0.5, y2:1, stop:0 #85b7e3, stop:1 #9ec1db);
    border-left-color: qlineargradient(spread:pad, x1:1, y1:0, x2:0, y2:0, stop:0 #85b7e3, stop:1 #9ec1db);
    background-color: rgba(244,244,244,0);
    color: #3d3d3d;
    font-family: "Microsoft YaHei", "微软雅黑", "Segoe UI", Arial, sans-serif;
    font-size: 14pt;
}
QComboBox::drop-down {
    width: 26px;
}

QGroupBox {
    font-family: "Microsoft YaHei", "微软雅黑", "Segoe UI", Arial, sans-serif;
    font-size: 16pt;
    font-weight: bold;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px 0 5px;
}

QLabel, QCheckBox {
    font-family: "Microsoft YaHei", "微软雅黑", "Segoe UI", Arial, sans-serif;
    font-size: 14pt;
}


QTabBar::tab
{
    font-family: "Microsoft YaHei", "微软雅黑", "Segoe UI", Arial, sans-serif;
    font-size: 14pt;
}

"""

# 下拉候选行的配色：正常下拉的 view() 与自动补全的候选弹窗共用这一份，
# 保证两条路径的底色、选中态、悬停态完全一致（只有这一个来源）。
COMBO_ITEM_VIEW_QSS = """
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
"""


class RoundMixin:
    def _init_round(self):
        # 可以随意拖动的圆角、阴影对话框的行为类
        self.border_width = 5
        self._dragging = False
        # 圆角面板填充色。皮肤可通过 skin_bg_color 覆盖；
        # None 时沿用默认的浅色（#f2f2f2），保持原有观感。
        self.skin_bg_color: QColor | None = None
        # 可选的整幅 SVG 栅格源；子窗口可把同一张 frame.svg 直接铺满圆角面板。
        self.skin_bg_pixmap: QPixmap | None = None
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)

    def paintEvent(self, event):
        # 阴影

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # p.fillPath(path, QBrush(Qt.white))

        color = QColor(192, 192, 192, 50)

        for i in range(10):
            i_path = QPainterPath()
            i_path.setFillRule(Qt.FillRule.WindingFill)
            ref = QRectF(10-i, 10-i, self.width()-(10-i)
                         * 2, self.height()-(10-i)*2)
            # i_path.addRect(ref)
            i_path.addRoundedRect(ref, self.border_width, self.border_width)
            color.setAlpha(int(150 - i**0.5*50))
            p.setPen(color)
            p.drawPath(i_path)

        rect = self.rect()
        rect.setLeft(9)
        rect.setTop(9)
        rect.setWidth(rect.width()-9)
        rect.setHeight(rect.height()-9)
        if self.skin_bg_pixmap is not None and not self.skin_bg_pixmap.isNull():
            # 计数器使用同一整幅图，缩放铺满圆角面板，不生成控件级裁切贴图。
            clip = QPainterPath()
            clip.addRoundedRect(QRectF(rect), 10, 10)
            p.save()
            p.setClipPath(clip)
            p.drawPixmap(rect, self.skin_bg_pixmap, self.skin_bg_pixmap.rect())
            p.restore()
        else:
            # 圆角背景由计数器纯色皮肤控制；None 时沿用默认浅灰色。
            p.setBrush(self.skin_bg_color or QtGui.QColor(242, 242, 242, 255))
            p.setPen(Qt.GlobalColor.transparent)
            p.drawRoundedRect(rect, 10, 10)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._drag_offset = e.globalPosition().toPoint() - self.pos()
            e.accept()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._dragging = False

    def mouseMoveEvent(self, e):
        if self._dragging and e.buttons() & Qt.MouseButton.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag_offset)
            e.accept()


class RoundQWidget(RoundMixin, QWidget):
    barSetMineNum = QtCore.Signal(int)
    barSetMineNumCalPoss = QtCore.Signal()
    closeEvent_ = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_round()
        self.setStyleSheet(GLOBAL_QSS)

    def closeEvent(self, event):
        self.closeEvent_.emit()
        event.accept()


class RoundQDialog(RoundMixin, QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_round()
        self.setStyleSheet(GLOBAL_QSS)


class StatusLabel (QtWidgets.QLabel):
    # 最上面的脸的控件，在这里重写一些方法
    leftRelease = QtCore.Signal()  # 定义信号

    def __init__(self, parent=None):
        super(StatusLabel, self).__init__(parent)

        self.setFrameShape(QtWidgets.QFrame.Shape.Panel)
        self.setFrameShadow(QtWidgets.QFrame.Shadow.Raised)
        self.setLineWidth(1)
        self.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        # 皮肤内存源：按下/松开两张脸的原始 QPixmap；None 表示用磁盘默认资源。
        # 由 app.skin_applier 在运行时写入，不落盘、重启即还原。
        self.skin_face_down: QPixmap | None = None
        self.skin_face_normal: QPixmap | None = None

    def _face_base(self, kind: str) -> QPixmap:
        """取按下/松开态的原始图：优先内存皮肤源，否则读磁盘默认资源。"""
        if kind == "down":
            src = self.skin_face_down
            return src if src is not None else QPixmap(self.smilefacedown_path)
        src = self.skin_face_normal
        return src if src is not None else QPixmap(self.smileface_path)

    def reloadFace(self, pixSize):
        # 重新修改脸的大小，叫rescale_face更妥。
        # 统一按「目标尺寸 × 屏幕 DPR」出图，避免 Retina 屏上发糊：
        # 磁盘默认资源是 SVG，矢量重栅格化；内存皮肤源是位图（无法矢量化），
        # 走物理分辨率平滑缩放，二者都不再被 DPR 整体拉伸二次重采样。
        from utils.pixmap_utils import render_svg_pixmap, scale_bitmap_pixmap
        self.pixSize = pixSize
        face_size = int(pixSize * 1.5)
        dpr = self.devicePixelRatioF()
        base1 = self._face_base("down")
        base2 = self._face_base("normal")
        if self.skin_face_down is not None:
            self.pixmap1 = scale_bitmap_pixmap(base1, face_size, face_size, dpr)
        else:
            self.pixmap1 = render_svg_pixmap(
                self.smilefacedown_path, face_size, face_size, dpr)
        if self.skin_face_normal is not None:
            self.pixmap2 = scale_bitmap_pixmap(base2, face_size, face_size, dpr)
        else:
            self.pixmap2 = render_svg_pixmap(
                self.smileface_path, face_size, face_size, dpr)
        self.pixmap1_svg = base1
        self.pixmap2_svg = base2
        self.setMinimumSize(QtCore.QSize(face_size, face_size))
        self.setMaximumSize(QtCore.QSize(face_size, face_size))

    def setPath(self):
        self.smileface_path = str(resource_path(
            'media').joinpath('smileface.svg'))
        self.smilefacedown_path = str(resource_path(
            'media').joinpath('smilefacedown.svg'))

        # config = configparser.ConfigParser()
        # config.read(game_setting_path, encoding='utf-8')
        # self.pixSize = config.getint('DEFAULT','pixSize')
        # self.pixSize = 5
        self.pixmap1_svg = self._face_base("down")
        self.pixmap2_svg = self._face_base("normal")
        # self.reloadFace(self.pixSize)
        # self.resize(QtCore.QSize(int(self.pixSize * 1.5), int(self.pixSize * 1.5)))

    def mousePressEvent(self, e):  # 重载一下鼠标点击事件
        if e.button() == QtCore.Qt.MouseButton.LeftButton:
            self.setPixmap(self.pixmap1)

    def mouseReleaseEvent(self, e):
        if e.button() == QtCore.Qt.MouseButton.LeftButton:
            self.setPixmap(self.pixmap2)
            if self.pixSize * 1.5 >= e.localPos().x() >= 0 and 0 <= e.localPos().y() <= self.pixSize*1.5:
                self.leftRelease.emit()


# 录像播放控制面板上的调节速度的标签
class SpeedLabel(QtWidgets.QLabel):
    speed_gear_id = 7
    speed_gear = ['0.01', '0.02', '0.05', '0.1', '0.2', '0.5', '0.8', '1', '1.2',
                  '1.5', '2', '3', '5', '8', '10', '15', '20']
    wEvent = QtCore.Signal(float)

    def wheelEvent(self, event):
        angle = event.angleDelta()
        v = angle.y()
        if v > 0:
            self.speed_gear_id += 1
            if self.speed_gear_id > 16:
                self.speed_gear_id = 16
        elif v < 0:
            self.speed_gear_id -= 1
            if self.speed_gear_id < 0:
                self.speed_gear_id = 0
        text = self.speed_gear[self.speed_gear_id]
        self.setText(text + "×")
        self.wEvent.emit(float(text))


class ScoreTable(QtWidgets.QTableWidget):
    """计数器表格：表头隐藏，列宽的手动拖动由自己命中检测与上报。

    中缝拖动重新分配两列宽度，右边缘拖动只改第二列；具体怎么算宽度、
    面板怎么跟着变，都交给外部的 `column_drag_handler(kind, dx, finished)`。
    """

    # 命中区宽度（px）：中缝以此为总宽、以列边界为中心对称分布，
    # 右边缘从表格内侧向内取同样宽度。
    GRIP_WIDTH = 6

    def __init__(self, parent=None):
        super().__init__(parent)
        self.column_drag_handler = None
        self._drag_kind = None
        self._drag_x = 0
        self._drag_moved = False
        # 不按键也要收 mouseMoveEvent，才能悬停变光标
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)

    def _hit_test(self, x: int):
        """命中检测：返回 'divider'/'edge'/None。

        x 是 viewport 坐标：QAbstractScrollArea 转发过来的鼠标事件本身就
        以 viewport 为基准，列边界不含 frameWidth 偏移。
        """
        if abs(x - self.columnWidth(0)) <= self.GRIP_WIDTH // 2:
            return 'divider'
        if x >= self.viewport().width() - self.GRIP_WIDTH:
            return 'edge'
        return None

    def _set_drag_cursor(self, active: bool) -> None:
        cursor = (Qt.CursorShape.SplitHCursor if active
                  else Qt.CursorShape.ArrowCursor)
        self.viewport().setCursor(cursor)
        self.setCursor(cursor)

    def _report(self, kind: str, dx: int, finished: bool) -> None:
        handler = self.column_drag_handler
        if handler is not None:
            handler(kind, dx, finished)

    def mousePressEvent(self, event):
        if (event.button() == Qt.MouseButton.LeftButton
                and self.column_drag_handler is not None):
            kind = self._hit_test(event.position().toPoint().x())
            if kind is not None:
                self._drag_kind = kind
                self._drag_x = event.globalPosition().toPoint().x()
                self._drag_moved = False
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_kind is not None:
            dx = event.globalPosition().toPoint().x() - self._drag_x
            if dx:
                self._drag_moved = True
                self._report(self._drag_kind, dx, False)
            event.accept()
            return
        self._set_drag_cursor(
            self.column_drag_handler is not None
            and self._hit_test(event.position().toPoint().x()) is not None)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if (self._drag_kind is not None
                and event.button() == Qt.MouseButton.LeftButton):
            kind = self._drag_kind
            moved = self._drag_moved
            dx = event.globalPosition().toPoint().x() - self._drag_x
            self._drag_kind = None
            self._drag_moved = False
            if moved:
                self._report(kind, dx, True)
            self._set_drag_cursor(
                self._hit_test(event.position().toPoint().x()) is not None)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event):
        if self._drag_kind is None:
            self._set_drag_cursor(False)
        super().leaveEvent(event)


class CountryComboBox(QComboBox):
    def __init__(self, countries, parent=None):
        super().__init__(parent)
        # 补全候选列表要等补全器建好才能设，建好前收到的样式事件直接跳过。
        self._completer_popup: QtWidgets.QListView | None = None

        # 1. 基础设置
        self.setEditable(True)
        self.lineEdit().setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.view().setTextElideMode(Qt.TextElideMode.ElideNone)
        self.view().setSpacing(2)
        self.view().setLayoutDirection(Qt.LayoutDirection.LeftToRight)

        # 2. 设置 model
        self._model = QStringListModel(countries)
        self._proxy_model = QSortFilterProxyModel(self)
        self._proxy_model.setSourceModel(self._model)
        self._proxy_model.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._proxy_model.setFilterKeyColumn(0)

        self.setModel(self._model)

        # 3. 设置补全器
        self._completer = QCompleter(self._proxy_model, self)
        self._completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self._completer.setFilterMode(Qt.MatchFlag.MatchContains)  # 包含搜索
        # 候选列表自己建：Qt 默认的 popup 是 QCompleter 内部现建的 QListView，
        # 弹出时会被 reparent 成顶层 Qt::Popup 窗口——既不在对话框的字体继承
        # 链上，也匹配不到 `QComboBox QAbstractItemView` 这类后代选择器，字号和
        # 配色都会掉回应用默认值。自建后样式与字体全部显式给足。
        self._completer_popup = QtWidgets.QListView()
        self._completer_popup.setObjectName("combo_completer_popup")
        self._completer_popup.setTextElideMode(Qt.TextElideMode.ElideNone)
        self._completer_popup.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self._completer_popup.setUniformItemSizes(True)
        self._completer_popup.setWordWrap(False)
        # 配色与正常下拉共用 COMBO_ITEM_VIEW_QSS；居中要单独写一句，因为弹窗
        # 不在 combo 的子控件里，`QComboBox QAbstractItemView` 选不中它。
        self._completer_popup.setStyleSheet(
            COMBO_ITEM_VIEW_QSS + "QListView { text-align: center; }")
        self._completer.setPopup(self._completer_popup)
        self._sync_completer_popup()

        self.setCompleter(self._completer)

        # 4. 信号绑定：输入时过滤
        self.lineEdit().textEdited.connect(self._on_text_edited)

        # 5. 居中下拉框中的文字
        self.setStyleSheet("""
            QComboBox QAbstractItemView {
                text-align: center;
            }
        """)

    def _sync_completer_popup(self):
        """把下拉框已解析好的字体、行距、宽度显式同步给补全候选列表。

        补全弹窗是独立的顶层窗口，这些属性既不会继承也不会被 combo 的样式
        表命中，只能整套设置；不依赖任何继承，也不写死像素值。
        """
        if self._completer_popup is None:
            return
        # self.font() 是全局 QSS 里 `QComboBox { font-size: 14pt; }` 解析后的
        # 字体，与正常下拉候选（view() 继承它）完全一致。
        self._completer_popup.setFont(self.font())
        self._completer_popup.setSpacing(self.view().spacing())
        self._completer_popup.setMinimumWidth(self.width())

    def changeEvent(self, event):
        super().changeEvent(event)
        # 首次套用全局 QSS、换肤、DPI 缩放、语言切换都会让下拉框字体重新解析，
        # 顶层补全弹窗不会跟着变，这里重新同步一次。
        if event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange):
            self._sync_completer_popup()

    def showEvent(self, event):
        super().showEvent(event)
        # 对话框第一次显示时 QSS 才真正落到控件上，再同步一次，
        # 保证第一次弹出候选的字号就是对的。
        self._sync_completer_popup()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # 候选列表宽度跟随下拉框
        if self._completer_popup is not None:
            self._completer_popup.setMinimumWidth(self.width())

    def _on_text_edited(self, text):
        self._proxy_model.setFilterFixedString(text)
        self._completer.complete()  # 打开补全框
