from PySide6 import QtCore, QtWidgets
from PySide6.QtCore import Qt
from PySide6.QtCore import QTimer, QFileInfo
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QKeySequence
import sys
# 重写QMainWindow


class MainWindow(QtWidgets.QMainWindow):
    keyRelease = QtCore.Signal(str)
    closeEvent_ = QtCore.Signal()
    dropFileSignal = QtCore.Signal(str)
    # 拖拽边缘调整窗口大小时发出：界面比例应跟随窗口尺寸变化
    dragResize = QtCore.Signal()
    # 拖拽结束：吸附到与界面比例精确匹配的窗口尺寸
    dragResizeFinished = QtCore.Signal()
    # 屏幕 DPR 变化（跨屏拖动、改显示缩放）：界面图元需要按新比例重出
    dprChanged = QtCore.Signal()
    flag_drag_border = False
    _aspect_fixing = False
    _programmatic = False
    _drag_aspect = 1.0
    _last_drag_w = 0
    _last_drag_h = 0
    _drag_idle_timer = None
    _native_aspect = False

    def __init__(self):
        super(MainWindow, self).__init__()
        self.setAcceptDrops(True)
        self._probability_sequence = QKeySequence("Space")
        self._last_dpr = self.devicePixelRatioF()
        self._screen_hooked = False
        # macOS cocoa 平台上优先用 NSWindow.setAspectRatio 让窗口管理器
        # 在拖拽期间原生强制等比缩放；没有 pyobjc 或非 cocoa 平台
        # （offscreen 测试平台的 winId 不是真实 NSView，不能强转）时退回
        # resizeEvent 反馈修正
        if sys.platform == "darwin" and QApplication.platformName() == "cocoa":
            try:
                import objc
                self._objc = objc
                self._native_aspect = True
            except ImportError:
                pass

    def set_interface_aspect(self, w, h):
        # 把界面固有宽高比交给窗口管理器强制，保证拖拽等比缩放
        if w <= 0 or h <= 0:
            return
        if self._native_aspect:
            try:
                # winId() 是 NSView（QNSView），需经 window() 拿到 NSWindow；
                # 用 contentAspectRatio 精确约束内容区比例（10.13+），旧系统回退
                view = self._objc.objc_object(c_void_p=int(self.winId()))
                nswin = view.window()
                if hasattr(nswin, 'setContentAspectRatio_'):
                    nswin.setContentAspectRatio_((w, h))
                else:
                    nswin.setAspectRatio_((w, h))
                return
            except Exception:
                pass  # 窗口句柄暂不可用（如未 show）时保持原生路径，下次再试
        self._drag_aspect = w / h

    def closeEvent(self, event):
        self.closeEvent_.emit()

    def set_probability_key(self, key_text):
        """显示概率的按键（按下显示、松开隐藏）支持用户自定义。"""
        self._probability_sequence = QKeySequence(key_text)

    def keyReleaseEvent(self, event):
        # 修饰键可能先于主键释放；仅用主键识别释放，避免概率显示卡住。
        if (not event.isAutoRepeat() and not self._probability_sequence.isEmpty()
                and event.key() == self._probability_sequence[0].key()):
            self.keyRelease.emit('Space')

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # 拖拽边缘调整窗口大小。两个 macOS 限制：
        # 1) 原生拖拽手势的鼠标事件不经过 Qt，QApplication.mouseButtons()
        #    不报告左键，因此不能按鼠标状态判定，只能排除程序化吸附，
        #    其余 resize 一律视为用户拖拽；
        # 2) 实时拖拽期间事件循环处于 tracking 模式，QTimer 不触发，
        #    缩放处理必须在 resizeEvent 里直接做。
        if self._aspect_fixing or self._programmatic:
            return
        if sys.platform != "darwin":
            # Windows/Linux 的原生拖拽会经过 Qt，按左键判定；否则最大化、
            # Aero Snap 贴边、跨屏 DPI 变化等 resize 会被误当成拖拽，
            # 比例被强改、格子尺寸被改大。
            if self.isMaximized() or self.isFullScreen():
                return
            if not (QApplication.mouseButtons() & Qt.MouseButton.LeftButton):
                # 原生边框拖拽在部分 Windows 组合下不上报按键状态，
                # 再按「连续小步变化」兜底：最大化/贴边/换屏是一次跳变，
                # 真实拖拽每帧只有几个像素。
                old = event.oldSize()
                if not old.isValid():
                    return
                if (abs(self.width() - old.width()) > max(48, old.width() // 3)
                        or abs(self.height() - old.height()) > max(
                            48, old.height() // 3)):
                    return
        if not self.flag_drag_border:
            self.flag_drag_border = True
            self._drag_aspect = self.width() / max(1, self.height())
            self._last_drag_w = self.width()
            self._last_drag_h = self.height()
        self.__enforce_drag_aspect()
        self.dragResize.emit()
        # 用户停止调整后静默 300ms 视为拖拽结束：实时拖拽期间定时器被
        # tracking 模式挂起，松手后才会触发，天然形成去抖
        if self._drag_idle_timer is None:
            self._drag_idle_timer = QTimer(self)
            self._drag_idle_timer.setSingleShot(True)
            self._drag_idle_timer.timeout.connect(self.__finish_drag)
        self._drag_idle_timer.start(300)

    def showEvent(self, event):
        super().showEvent(event)
        # windowHandle() 只有在 show 之后才存在，此时才能接屏幕切换信号
        if not self._screen_hooked:
            handle = self.windowHandle()
            if handle is not None:
                handle.screenChanged.connect(self._on_screen_changed)
                self._screen_hooked = True

    def changeEvent(self, event):
        super().changeEvent(event)
        # 同一块屏上改显示缩放时不会触发 screenChanged，只有这个事件
        if event.type() == QtCore.QEvent.Type.DevicePixelRatioChange:
            self._emit_dpr_changed()

    def _on_screen_changed(self, screen):
        self._emit_dpr_changed()

    def _emit_dpr_changed(self):
        # 界面图元按创建时的 DPR 栅格化，比例真的变化时才重出图
        dpr = self.devicePixelRatioF()
        if dpr == self._last_dpr:
            return
        self._last_dpr = dpr
        self.dprChanged.emit()

    def __finish_drag(self):
        if self._drag_idle_timer is not None:
            self._drag_idle_timer.stop()
        if not self.flag_drag_border:
            return
        self.flag_drag_border = False
        self.dragResizeFinished.emit()

    def __enforce_drag_aspect(self):
        # 拖拽过程中锁定宽高比（以拖拽开始时的窗口比例为准），保证等比缩放
        w, h = self.width(), self.height()
        dw = w - self._last_drag_w
        dh = h - self._last_drag_h
        self._last_drag_w = w
        self._last_drag_h = h
        if dw == 0 and dh == 0:
            return
        min_w = max(1, self.minimumSize().width())
        min_h = max(1, self.minimumSize().height())
        if abs(dw) >= abs(dh):
            nh = max(min_h, round(w / self._drag_aspect))
            if nh != h:
                self._aspect_fixing = True
                self.resize(w, nh)
                self._aspect_fixing = False
        else:
            nw = max(min_w, round(h * self._drag_aspect))
            if nw != w:
                self._aspect_fixing = True
                self.resize(nw, h)
                self._aspect_fixing = False

    def dragEnterEvent(self, event: QDragEnterEvent):
        super().dragEnterEvent(event)
        if event.mimeData().hasUrls():
            url = event.mimeData().urls()[0]
            if url.isLocalFile():
                fileType = QFileInfo(url.toLocalFile()).suffix()
                if fileType in ('evf', 'avf', 'rmv', 'mvf', 'evfs'):
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event: QDropEvent):
        super().dropEvent(event)
        files = event.mimeData().urls()
        if len(files) > 0:
            url = files[0]
            if url.isLocalFile():
                filePath = url.toLocalFile()
                self.dropFileSignal.emit(filePath)
