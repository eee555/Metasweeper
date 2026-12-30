"""
插件管理器主窗口

独立进程的主界面，用于管理和展示插件
- 支持标签页双击/拖拽弹出为独立窗口
- 支持将独立插件窗口拖回标签栏
- 关闭独立窗口时释放插件界面（析构 widget）；程序化嵌回入口仍保留
- 在连接异常时显示提示
"""
from __future__ import annotations
import loguru
import re
import requests
import sys
from datetime import datetime

from ctypes.wintypes import MSG
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from PySide6.QtCore import Qt, QCoreApplication, Signal, Slot, QPoint, QRect, QRectF, QSize, QTimer, QEvent, QThread, QSignalBlocker
from PySide6.QtGui import QColor, QCursor, QMouseEvent, QIcon, QKeySequence, QPainter, QPalette, QResizeEvent, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QListView,
    QMainWindow,
    QMessageBox,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QSystemTrayIcon,
    QTabBar,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from config.constants import APP_VERSION
from shared_types.widgets import TaskProgressDialog
from .plugin_download import PluginDownloader
from .plugin_info_dialog import PluginInfoDialog
from .plugin_list_delegate import PluginListDelegate, PluginListWidget, set_plugin_row
from .plugin_market_dialog import PluginMarketDialog
from .plugin_uninstall import (
    is_managed_plugin,
    plan_removal,
    queue_removal,
    remove_plugin,
    run_removal_in_thread,
)
from .plugin_updates import PluginAutoUpdateTask, prepare_plugin_dependencies
from .plugin_data_transfer import DataTransferResult
from .plugin_state import PluginStateManager, PluginState
from .settings_manager import SettingsManager, normalize_pip_indexes
from plugin_sdk.plugin_base import (
    PluginLifecycle,
    WindowMode,
    LogLevel,
    BasePlugin,
    resolve_display_name,
)
from shared_types.widgets.toggle_switch import ToggleSwitch
from .plugin_readme_dialog import _PluginReadmeDialog
from shared_types.commands import command_hint, command_label
from plugin_sdk.control_auth import ControlAuthorizationManager
from plugin_sdk.config_types import OtherInfoBase
from .app_paths import get_all_plugin_dirs, get_data_dir, get_executable_dir
from .icons import action_icon, set_action_icon, set_button_box_icons
from .plugin_lib_env import (
    check_package_updates_async,
    install_debugpy,
    install_plugin_requirements,
    is_venv_dir,
    list_installed_packages,
    python_tag_text,
    resolve_lib_path,
    upgrade_installed_package,
)

if TYPE_CHECKING:
    from .plugin_manager import PluginManager


def _resolve_plugin_config_path(plugin: BasePlugin | None) -> Path | None:
    """解析插件 config.json 路径；兼容未重启时旧版 BasePlugin 无 config_file_path。"""
    if plugin is None or plugin.other_info is None:
        return None
    path = getattr(plugin, "config_file_path", None)
    if path is not None:
        return path
    try:
        from .config_manager import PluginConfigManager
        from .app_paths import get_plugin_data_dir

        data_dir = get_plugin_data_dir(type(plugin))
        return PluginConfigManager(data_dir).config_path(plugin.info.name)
    except Exception:
        return None


logger = loguru.logger.bind(name="MainWindow")
_DIAGNOSTIC_ROLE = Qt.ItemDataRole.UserRole + 6


# ═══════════════════════════════════════════════════════════════════
# 可分离标签页组件
# ═══════════════════════════════════════════════════════════════════

class DetachedPluginWindow(QDialog):
    """
    弹出的独立插件窗口

    特性：
    - 用户点击窗口 X 关闭时，走 close_requested 请求析构插件 widget（不嵌回标签页）
    - 程序化把独立窗口切回标签页由 _open_tab_window 直接调用 _attach_tab
    - ``_plugin_name`` 始终是稳定标识；窗口标题使用可本地化的显示名
    """

    # 用户主动关闭窗口：请求释放插件视图（不嵌回、不回写配置）
    close_requested = Signal(str)
    drag_position_changed = Signal(object)
    drag_finished = Signal(str, QPoint)

    _WM_MOVING = 0x0216
    _WM_ENTERSIZEMOVE = 0x0231
    _WM_EXITSIZEMOVE = 0x0232

    def __init__(self, plugin_name: str, widget: QWidget, parent=None,
                 title: str | None = None):
        super().__init__(parent)
        self._plugin_name = plugin_name
        self._widget = widget
        self._display_title = title or plugin_name
        self._icon: QIcon | None = None
        self._dragging = False
        self._drag_offset = QPoint()
        self._native_drag_origin: QPoint | None = None
        self._native_moving = False

        self._apply_title()
        self.setMinimumSize(400, 300)
        self.resize(600, 450)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        # 将 widget 从旧父窗口转移到新窗口，并确保可见
        widget.setParent(self)
        layout.addWidget(widget)
        widget.setVisible(True)
        widget.show()

    def _apply_title(self) -> None:
        """按当前显示名重建窗口标题；稳定标识不参与显示。"""
        self.setWindowTitle(
            self.tr("{name} - 插件").format(name=self._display_title))

    def set_display_title(self, title: str) -> None:
        """更新显示名（语言切换时由管理器调用），保持稳定标识不变。"""
        if not title or title == self._display_title:
            return
        self._display_title = title
        self._apply_title()

    def changeEvent(self, event) -> None:
        """语言切换时刷新标题中的固定文本。"""
        if event.type() == QEvent.Type.LanguageChange:
            self._apply_title()
        super().changeEvent(event)

    def start_drag(self, global_pos: QPoint) -> None:
        """启动拖拽模式（从外部调用）"""
        self._dragging = True
        # 计算鼠标相对于窗口左上角的偏移
        self._drag_offset = global_pos - self.pos()
        # 捕获鼠标
        self.grabMouse()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._drag_offset = event.globalPos() - self.pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._dragging and event.buttons() & Qt.MouseButton.LeftButton:
            position = event.globalPosition().toPoint()
            self.move(position - self._drag_offset)
            self.drag_position_changed.emit(position)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            was_dragging = self._dragging
            self._dragging = False
            self.releaseMouse()
            if was_dragging:
                self.drag_position_changed.emit(None)
                self.drag_finished.emit(self._plugin_name, event.globalPosition().toPoint())
        super().mouseReleaseEvent(event)

    def nativeEvent(self, event_type, message):
        if event_type == b"windows_generic_MSG":
            event = MSG.from_address(int(message)).message
            if event == self._WM_ENTERSIZEMOVE:
                self._native_drag_origin = self.pos()
                self._native_moving = False
            elif event == self._WM_MOVING:
                self._native_moving = True
                self.drag_position_changed.emit(QCursor.pos())
            elif event == self._WM_EXITSIZEMOVE:
                moved = self._native_moving and self.pos() != self._native_drag_origin
                if self._native_moving:
                    self.drag_position_changed.emit(None)
                self._native_moving = False
                self._native_drag_origin = None
                if moved:
                    self.drag_finished.emit(self._plugin_name, QCursor.pos())
        return False, 0

    def closeEvent(self, event) -> None:
        """用户点 X：请求析构插件视图；程序化 close() 不触发该请求。

        ``_cleanup_detached`` / ``_remove_plugin_window`` 会先 blockSignals(True)
        再 close()，此时 signalsBlocked() 为真，直接走默认关闭，不 emit
        close_requested，从而避免信号重入与二次析构。
        """
        if self.signalsBlocked():
            super().closeEvent(event)
            return
        self.close_requested.emit(self._plugin_name)
        super().closeEvent(event)


class _DetachableTabBar(QTabBar):
    """支持拖拽弹出的标签栏。

    ``tabText`` 是当前语言下的显示名；稳定标识存放在 ``tabData``，
    拖拽信号只携带稳定标识，避免显示名影响任何查找逻辑。
    """

    drag_initiated = Signal(int, str, QPoint)  # index, plugin_key, global_pos

    def __init__(self, parent=None):
        super().__init__(parent)
        self._drag_start_pos: QPoint | None = None

    def _key_at(self, index: int) -> str:
        """读取标签的稳定标识，未显式设置时回退到显示名。"""
        data = self.tabData(index)
        return str(data) if data is not None else self.tabText(index)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_pos = event.globalPos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if (
            self._drag_start_pos is not None
            and (event.buttons() & Qt.MouseButton.LeftButton)
        ):  # type: ignore
            distance = (event.globalPos() -
                        self._drag_start_pos).manhattanLength()
            if distance > QApplication.startDragDistance():
                idx = self.tabAt(self.mapFromGlobal(self._drag_start_pos))
                if idx >= 0:
                    # 判断是否向下拖出了标签栏区域（垂直偏移大）
                    delta_y = event.globalPos().y() - self._drag_start_pos.y()
                    if abs(delta_y) > QApplication.startDragDistance():
                        key = self._key_at(idx)
                        self.drag_initiated.emit(idx, key, event.globalPos())
                        self._drag_start_pos = None
                        return
        super().mouseMoveEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            idx = self.tabAt(event.pos())
            if idx >= 0:
                self.drag_initiated.emit(
                    idx, self._key_at(idx), event.globalPos())
                return
        super().mouseDoubleClickEvent(event)


class DetachableTabWidget(QTabWidget):
    """
    可分离的 TabWidget

    操作方式：
    - 双击标签页 → 弹出为独立窗口
    - 向下拖拽标签页 → 弹出为独立窗口
    - 将独立窗口拖到标签栏 → 嵌回标签页
    - 关闭独立窗口 → 析构插件视图（不嵌回）
    - 程序化 _open_tab_window → 可把独立窗口嵌回标签页
    """

    tab_detached = Signal(str)             # 标签页被弹出 (plugin_key)
    tab_attach_requested = Signal(str)      # 请求嵌回 (plugin_key)
    tab_close_requested = Signal(str)       # 请求关闭标签页 (plugin_key)
    window_close_requested = Signal(str)    # 独立窗口被用户关闭 (plugin_key)

    def __init__(self, parent=None):
        super().__init__(parent)

        # 用自定义的标签栏替换默认的
        self._tab_bar = _DetachableTabBar(self)
        self.setTabBar(self._tab_bar)

        self.setDocumentMode(True)
        self.setTabsClosable(True)   # 每个标签页显示关闭按钮
        self.setMovable(True)         # 允许内部重排序

        self._detached_windows: dict[str, DetachedPluginWindow] = {}
        self._dock_preview_window: DetachedPluginWindow | None = None
        self._dock_preview = QFrame(self)
        self._dock_preview.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._dock_preview.hide()
        self._dock_marker = QFrame(self._dock_preview)

        # 连接自定义标签栏的拖拽信号
        self._tab_bar.drag_initiated.connect(self._on_drag_from_bar)

        # 连接关闭按钮信号
        self.tabCloseRequested.connect(self._on_tab_close_requested)

        self._context_tab: QWidget | None = None
        self._tab_menu = QMenu(self)
        self._tab_menu_actions = {}
        for operation, icon in (
            ("current", "window-close"),
            ("left", "close"),
            ("right", "close"),
            ("others", "window-close"),
            ("all", "clear"),
        ):
            action = self._tab_menu.addAction("")
            set_action_icon(action, icon)
            action.triggered.connect(
                lambda checked=False, op=operation: self._close_context_tabs(op))
            self._tab_menu_actions[operation] = action
        self._retranslate_tab_menu()
        self._tab_bar.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._tab_bar.customContextMenuRequested.connect(self._show_tab_context_menu)

    def _retranslate_tab_menu(self) -> None:
        self._tab_menu_actions["current"].setText(self.tr("关闭当前标签页"))
        self._tab_menu_actions["left"].setText(self.tr("关闭左侧标签页"))
        self._tab_menu_actions["right"].setText(self.tr("关闭右侧标签页"))
        self._tab_menu_actions["others"].setText(self.tr("关闭其他标签页"))
        self._tab_menu_actions["all"].setText(self.tr("关闭所有标签页"))

    def changeEvent(self, event) -> None:
        if event.type() == QEvent.Type.LanguageChange and hasattr(self, "_tab_menu_actions"):
            self._retranslate_tab_menu()
        super().changeEvent(event)

    def _show_tab_context_menu(self, pos: QPoint) -> None:
        index = self._tab_bar.tabAt(pos)
        if index < 0:
            return
        self._context_tab = self.widget(index)
        count = self.count()
        self._tab_menu_actions["current"].setEnabled(True)
        self._tab_menu_actions["left"].setEnabled(index > 0)
        self._tab_menu_actions["right"].setEnabled(index < count - 1)
        self._tab_menu_actions["others"].setEnabled(count > 1)
        self._tab_menu_actions["all"].setEnabled(True)
        try:
            self._tab_menu.exec(self._tab_bar.mapToGlobal(pos))
        finally:
            self._context_tab = None

    def _close_context_tabs(self, operation: str) -> None:
        target = self._context_tab
        if target is None:
            return
        try:
            index = self.indexOf(target)
        except RuntimeError:  # 菜单打开期间目标视图已被销毁
            return
        if index < 0:
            return
        indices = {
            "current": range(index, index + 1),
            "left": range(index),
            "right": range(index + 1, self.count()),
            "others": (i for i in range(self.count()) if i != index),
            "all": range(self.count()),
        }.get(operation, ())
        # 快照视图对象：关闭信号可能同步重排、移除或重建其他标签。
        widgets = [self.widget(i) for i in indices]
        for widget in widgets:
            if widget is None:
                continue
            try:
                current_index = self.indexOf(widget)
            except RuntimeError:  # 另一个关闭回调已销毁此视图
                continue
            if current_index >= 0:
                self._on_tab_close_requested(current_index)

    def tab_key(self, index: int) -> str | None:
        """返回标签页的稳定标识（不是显示名），无标签时返回 None。

        稳定标识优先从视图的 ``_plugin_key`` 属性读取（随视图移动，
        不受标签重排影响），其次回退到 ``QTabBar`` 的 item data，
        最后兼容未标记的旧调用点直接使用标签文本。
        """
        if index < 0 or index >= self.count():
            return None
        widget = self.widget(index)
        if widget is not None:
            key = widget.property("_plugin_key")
            if key:
                return str(key)
        data = self.tabBar().tabData(index)
        if data:
            return str(data)
        return self.tabText(index)

    def _set_tab_key(self, index: int, key: str) -> None:
        """记录标签页的稳定标识（视图属性 + tab bar data 双份）。"""
        widget = self.widget(index)
        if widget is not None:
            widget.setProperty("_plugin_key", key)
        self.tabBar().setTabData(index, key)

    def index_of_key(self, key: str) -> int:
        """按稳定标识查找标签页下标；不依赖当前语言下的标题文本。"""
        for index in range(self.count()):
            if self.tab_key(index) == key:
                return index
        return -1

    def set_tab_display_name(self, key: str, display_name: str) -> None:
        """更新单个标签页的显示名，保留稳定标识与图标。"""
        index = self.index_of_key(key)
        if index >= 0:
            self.setTabText(index, display_name)
        window = self._detached_windows.get(key)
        if window is not None:
            window.set_display_title(display_name)

    def apply_display_names(self, names: dict[str, str]) -> None:
        """按 ``{稳定标识: 显示名}`` 刷新所有标签页与独立窗口标题。"""
        for index in range(self.count()):
            key = self.tab_key(index)
            if key is not None and key in names:
                self.setTabText(index, names[key])
        for key, window in list(self._detached_windows.items()):
            if key in names:
                window.set_display_title(names[key])

    def add_detachable_tab(self, widget: QWidget, name: str, icon=None,
                           key: str | None = None, *, index: int = -1) -> int:
        """添加一个可分离的标签页，返回 index。

        Args:
            widget: 插件视图。
            name: 当前语言下的显示名（仅用于展示）。
            icon: 标签页图标。
            key: 稳定标识；默认与显示名相同，便于旧调用点兼容。
            index: 插入位置，默认追加到末尾。
        """
        key = name if key is None else key
        # The first tab can emit currentChanged from inside insertTab().
        widget.setProperty("_plugin_key", key)
        idx = self.insertTab(index, widget, name)
        self._set_tab_key(idx, key)
        if icon is not None:
            self.setTabIcon(idx, icon)
        return idx

    def _on_drag_from_bar(self, index: int, key: str, pos: QPoint) -> None:
        """响应标签栏发起的拖拽/双击弹出"""
        self._detach_tab(index, key, pos=pos)

    def _detach_tab(self, index: int, key: str, pos: QPoint | None = None) -> None:
        """将指定标签页弹出为独立窗口（``key`` 为稳定标识）。"""
        widget = self.widget(index)
        if widget is None:
            return

        icon = self.tabIcon(index)
        title = self.tabText(index)
        self.removeTab(index)

        window = DetachedPluginWindow(key, widget, parent=self.window(), title=title)
        window._icon = icon
        if icon and not icon.isNull():
            window.setWindowIcon(icon)
        # 用户点独立窗口 X → 转发给管理器走析构路径。
        # 程序化嵌回由 _open_tab_window 直接调用 _attach_tab，无需信号连线。
        window.close_requested.connect(self.window_close_requested)
        window.drag_position_changed.connect(self._on_window_drag_position)
        window.drag_finished.connect(self._on_window_drag_finished, Qt.ConnectionType.QueuedConnection)
        self._detached_windows[key] = window

        if pos is not None:
            # 先显示窗口以获取正确的尺寸
            window.show()
            # 将标题栏中心移动到鼠标位置
            # 水平居中，垂直方向标题栏高度约 30px
            title_height = window.frameGeometry().height() - window.height()
            new_x = pos.x() - window.width() // 2
            new_y = pos.y() - title_height // 2
            window.move(new_x, new_y)
            # 启动拖拽模式，让窗口跟随鼠标
            window.start_drag(pos)
        else:
            window.show()
        window.activateWindow()

        self.tab_detached.emit(key)

    def _dock_area(self) -> QRect:
        height = max(self._tab_bar.height(), self.fontMetrics().height() + 8)
        return self.rect().intersected(QRect(0, 0, self.width(), height))

    def _dock_insertion(self, x: int) -> tuple[int, int]:
        """返回插入索引及其在标签区内的横坐标。"""
        bar = self._tab_bar
        rtl = bar.isRightToLeft()
        marker_x = self.width() if rtl else 0
        for index in range(self.count()):
            if not bar.isTabVisible(index):
                continue
            rect = bar.tabRect(index).translated(bar.pos())
            before_center = x >= rect.center().x() if rtl else x <= rect.center().x()
            if before_center:
                return index, rect.right() + 1 if rtl else rect.left()
            marker_x = rect.left() if rtl else rect.right() + 1
        return self.count(), marker_x

    @Slot(object)
    def _on_window_drag_position(self, global_pos: QPoint | None) -> None:
        window = self.sender()
        if not self.isVisible() or global_pos is None:
            self._clear_dock_preview()
            return
        area = self._dock_area()
        position = self.mapFromGlobal(global_pos)
        if not area.contains(position):
            self._clear_dock_preview()
            return
        _, marker_x = self._dock_insertion(position.x())
        marker_left = max(2, min(marker_x - area.x() - 2, area.width() - 6))
        marker = QRect(marker_left, 3, 4, max(0, area.height() - 6))
        if (self._dock_preview_window is window
                and self._dock_preview.geometry() == area
                and self._dock_marker.geometry() == marker):
            return
        if self._dock_preview_window is not window:
            self._clear_dock_preview()
            color = self.palette().highlight().color()
            border = color.name()
            fill = f"rgba({color.red()}, {color.green()}, {color.blue()}, 72)"
            self._dock_preview.setStyleSheet(
                f"background-color: {fill}; border: 2px solid {border};")
            self._dock_marker.setStyleSheet(f"background-color: {border}; border: none;")
            self._dock_preview_window = window
            window.setWindowOpacity(0.78)
        self._dock_preview.setGeometry(area)
        self._dock_marker.setGeometry(marker)
        self._dock_preview.raise_()
        self._dock_preview.show()
        self._dock_preview.repaint()

    def _clear_dock_preview(self) -> None:
        window = self._dock_preview_window
        if window is not None:
            self._dock_preview_window = None
            self._dock_preview.hide()
            window.setWindowOpacity(1.0)

    def hideEvent(self, event) -> None:
        self._clear_dock_preview()
        super().hideEvent(event)

    @Slot(str, QPoint)
    def _on_window_drag_finished(self, name: str, global_pos: QPoint) -> None:
        if not self.isVisible() or self._detached_windows.get(name) is not self.sender():
            return
        position = self.mapFromGlobal(global_pos)
        if not self._dock_area().contains(position):
            return
        insertion_index, _ = self._dock_insertion(position.x())
        self._attach_tab(name, index=insertion_index)
        index = self.index_of_key(name)
        if index >= 0:
            self.setCurrentIndex(index)

    def _cleanup_detached(self, name: str) -> None:
        """安全清理 detached 窗口引用"""
        if name in self._detached_windows:
            w = self._detached_windows.pop(name)
            if self._dock_preview_window is w:
                self._clear_dock_preview()
            w.blockSignals(True)
            w.close()
            w.deleteLater()

    def _attach_tab(self, name: str, *, index: int = -1) -> None:
        """将弹出的窗口嵌回标签页"""
        if name not in self._detached_windows:
            return

        window = self._detached_windows[name]
        if self._dock_preview_window is window:
            self._clear_dock_preview()
        saved_icon = window._icon  # type: ignore[attr-defined]
        title = window._display_title
        # 防止重复调用：手动关闭时已清理过的情况
        layout = window.layout()
        item = layout.itemAt(0) if layout is not None else None
        widget = item.widget() if item is not None else None
        if widget is None:
            self._cleanup_detached(name)
            return

        # 从窗口取出 widget
        layout.removeWidget(widget)
        widget.setParent(None)  # type: ignore

        window.deleteLater()
        del self._detached_windows[name]

        # 检查是否已存在同一稳定标识的标签页
        existing = self.index_of_key(name)
        if existing >= 0:
            self.insertTab(existing, widget, title)
            self._set_tab_key(existing, name)
            if saved_icon and not saved_icon.isNull():
                self.setTabIcon(existing, saved_icon)
            widget.setVisible(True)
            return

        self.add_detachable_tab(widget, title, icon=saved_icon, key=name, index=index)
        widget.setVisible(True)
        self.tab_attach_requested.emit(name)

    def _on_tab_close_requested(self, index: int) -> None:
        """处理标签页关闭按钮点击：仅移交关闭请求，视图由插件管理器销毁。"""
        key = self.tab_key(index)
        if key is None or self.widget(index) is None:
            return
        self.removeTab(index)
        self.tab_close_requested.emit(key)


# ═══════════════════════════════════════════════════════════════════
# 连接状态组件
# ═══════════════════════════════════════════════════════════════════

# ═══════════════════════════════════════════════════════════════════
# 插件设置编辑对话框
# ═══════════════════════════════════════════════════════════════════

class PluginSettingsDialog(QDialog):
    """编辑单个插件的持久化状态

    ``plugin_name`` / ``_name`` 始终是稳定标识（状态键、配置路径）；
    窗口标题中的名称使用可本地化的 ``display_name``。
    """

    def __init__(
        self,
        plugin_name: str,
        state: PluginState,
        other_info: OtherInfoBase | None = None,
        parent=None,
        plugin: BasePlugin | None = None,
        display_name: str | None = None,
    ):
        super().__init__(parent)
        self._name = plugin_name
        self._display_name = display_name or plugin_name
        self._other_info = other_info
        self._plugin = plugin

        if plugin is not None:
            self.setWindowIcon(plugin.plugin_icon)
        self._apply_title()
        self.setMinimumWidth(400)
        self.setMinimumHeight(300)
        self.setModal(True)

        layout = QVBoxLayout(self)

        # ── 启用 / 显示窗口 ──
        grp = QGroupBox(self.tr("基本设置"))
        form = QFormLayout(grp)

        self._chk_enabled = ToggleSwitch()
        self._chk_enabled.blockSignals(True)
        self._chk_enabled.setChecked(state.enabled)
        self._chk_enabled.blockSignals(False)
        form.addRow(self.tr("启用插件:"), self._chk_enabled)

        self._chk_show = ToggleSwitch()
        self._chk_show.blockSignals(True)
        self._chk_show.setChecked(state.show_window)
        self._chk_show.blockSignals(False)
        show_hint = QLabel(self.tr("仅影响下次启动；打开/关闭当前窗口不会更改此设置"))
        show_hint.setWordWrap(True)
        show_hint.setStyleSheet("color: #666; font-size: 11px;")
        self._chk_show.setToolTip(
            self.tr("仅影响下次启动；打开/关闭当前窗口不会更改此设置"))
        form.addRow(self.tr("启动时显示窗口:"), self._chk_show)
        form.addRow("", show_hint)
        layout.addWidget(grp)

        # ── 窗口模式 ──
        grp2 = QGroupBox(self.tr("窗口加载方式"))
        form2 = QFormLayout(grp2)

        self._combo_mode = QComboBox()
        for mode in WindowMode:
            label = self.tr(WindowMode.LABELS().get(mode, mode))
            self._combo_mode.addItem(label, mode)
        # WindowMode 继承自 str，直接 str() 转换
        idx = self._combo_mode.findData(str(state.window_mode))
        if idx >= 0:
            self._combo_mode.setCurrentIndex(idx)
        else:
            self._combo_mode.setCurrentIndex(0)  # default to tab
        form2.addRow(self.tr("窗口位置:"), self._combo_mode)
        layout.addWidget(grp2)

        # ── 日志级别 ──
        grp3 = QGroupBox(self.tr("日志设置"))
        form3 = QFormLayout(grp3)

        self._combo_loglevel = QComboBox()
        for level in LogLevel:
            label = self.tr(LogLevel.LABELS().get(level, level))
            self._combo_loglevel.addItem(label, level)
        # LogLevel 继承自 str，直接 str() 转换
        _lvl_idx = self._combo_loglevel.findData(str(state.log_level).upper())
        if _lvl_idx >= 0:
            self._combo_loglevel.setCurrentIndex(_lvl_idx)
        else:
            self._combo_loglevel.setCurrentIndex(1)  # default DEBUG
        form3.addRow(self.tr("日志级别:"), self._combo_loglevel)
        layout.addWidget(grp3)

        # ── 插件自定义配置 ──
        self._config_widget = None
        if other_info is not None:
            from .config_widget import OtherInfoScrollArea

            grp4 = QGroupBox(self.tr("插件配置"))
            grp4_layout = QVBoxLayout(grp4)

            scroll_area = OtherInfoScrollArea(other_info, grp4)
            scroll_area.setMinimumHeight(150)
            grp4_layout.addWidget(scroll_area)

            if plugin is not None:
                config_path = _resolve_plugin_config_path(plugin)
                if config_path is not None:
                    hints_fn = getattr(
                        type(other_info), "settings_extra_hints", None)
                    if callable(hints_fn):
                        for text in hints_fn(config_path):
                            hint = QLabel(text)
                            hint.setWordWrap(True)
                            hint.setTextInteractionFlags(
                                Qt.TextInteractionFlag.TextSelectableByMouse)
                            hint.setStyleSheet("color: #666; font-size: 11px;")
                            grp4_layout.addWidget(hint)
                    upload_field = other_info._fields.get("upload_token")
                    if upload_field is not None:
                        path_line = self.tr("配置文件：{path}").format(
                            path=str(config_path))
                        scroll_area.set_field_description(
                            "upload_token",
                            f"{upload_field.description}\n\n{path_line}",
                        )

            layout.addWidget(grp4)
            self._config_widget = scroll_area

        layout.addStretch()

        # 按钮：确定时先用控件当前值校验，通过才关闭
        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btns.accepted.connect(self._on_ok_clicked)
        btns.rejected.connect(self.reject)
        set_button_box_icons(btns)
        layout.addWidget(btns)

    def _apply_title(self) -> None:
        """按当前显示名重建标题；稳定标识仅作为回退。"""
        self.setWindowTitle(
            self.tr("插件设置 - {n}").format(n=self._display_name))

    def changeEvent(self, event) -> None:
        """语言切换时刷新标题中的固定文本。"""
        if event.type() == QEvent.Type.LanguageChange:
            self._apply_title()
        super().changeEvent(event)

    def _on_ok_clicked(self) -> None:
        """点确定：字段 validator → plugin.validate_config，失败不关窗。"""
        if self._config_widget is None:
            self.accept()
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            errors = self._config_widget.validate_pending(self._plugin)
        except Exception as e:
            errors = {"_plugin": str(e)}
        finally:
            QApplication.restoreOverrideCursor()

        if errors:
            self._config_widget.highlight_errors(errors)
            lines = [
                self.tr("{label}：{reason}").format(
                    label=self._config_widget.field_label(name),
                    reason=reason,
                )
                for name, reason in errors.items()
            ]
            QMessageBox.warning(
                self,
                self.tr("配置无效"),
                "\n".join(lines),
            )
            return

        self._config_widget.clear_highlights()
        self.accept()

    @property
    def result_state(self) -> PluginState:
        return PluginState(
            enabled=self._chk_enabled.isChecked(),
            show_window=self._chk_show.isChecked(),
            window_mode=WindowMode(str(self._combo_mode.currentData())),
            log_level=LogLevel(str(self._combo_loglevel.currentData())),
        )

    def apply_config(self) -> None:
        """应用配置到 other_info 对象"""
        if self._config_widget:
            self._config_widget.apply_to_config()


# ═══════════════════════════════════════════════════════════════════
# 插件依赖环境
# ═══════════════════════════════════════════════════════════════════

class _EnvironmentWorker(QThread):
    def __init__(self, target: Path, parent=None):
        super().__init__(parent)
        self.target = target
        self.error: str | None = None

    def run(self) -> None:
        try:
            if self.target.exists() and (
                    not self.target.is_dir() or any(self.target.iterdir())):
                raise ValueError("directory is not empty or is not a directory")
            self.target.mkdir(exist_ok=True)
        except (OSError, ValueError) as exc:
            self.error = str(exc)


class _InstallWorker(QThread):
    """在工作线程运行手动安装，并通过信号转发输出。"""

    output = Signal(str)

    def __init__(self, installer, args: tuple, parent=None):
        super().__init__(parent)
        self._installer = installer
        self._args = args
        self.error: str | None = None

    def run(self) -> None:
        try:
            self.error = self._installer(
                *self._args, output_callback=self.output.emit)
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__


class _DataTransferWorker(QThread):
    """Run a manager-level plugin data export/import outside the GUI thread."""

    output = Signal(str)
    completed = Signal(object, object)

    def __init__(self, operation, archive: Path, parent=None):
        super().__init__(parent)
        self._operation = operation
        self._archive = archive

    def run(self) -> None:
        try:
            result = self._operation(self._archive, progress=self.output.emit)
            self.completed.emit(result, None)
        except Exception as exc:
            self.completed.emit(None, str(exc) or type(exc).__name__)


class _InstallProgressDialog(TaskProgressDialog):
    """显示手动安装输出，直到工作线程结束才允许关闭。"""

    installation_finished = Signal(object)

    def __init__(self, title: str, installer, args: tuple, parent=None):
        super().__init__(title, self.tr("正在安装…"), parent)
        # 线程归应用所有，窗口意外销毁也不会销毁活动线程。应用退出时等待收尾。
        app = QApplication.instance()
        self._worker = _InstallWorker(installer, args, app)
        self._worker.output.connect(self.task_output.emit, Qt.ConnectionType.QueuedConnection)
        worker = self._worker
        app.aboutToQuit.connect(worker.wait)

        def release_worker() -> None:
            app.aboutToQuit.disconnect(worker.wait)
            worker.deleteLater()

        worker.finished.connect(release_worker, Qt.ConnectionType.QueuedConnection)
        worker.finished.connect(self._on_finished, Qt.ConnectionType.QueuedConnection)

    def start(self) -> None:
        self.set_task_running(True)
        parent = self.parent()
        update_buttons = getattr(parent, "_update_buttons", None)
        if callable(update_buttons):
            update_buttons()
        self.show()
        self._worker.start()

    def _on_finished(self) -> None:
        error = self._worker.error
        if error:
            self.set_completed(self.tr("安装失败：{error}").format(error=error), success=False)
        else:
            self.set_completed(self.tr("安装完成"))
        self.installation_finished.emit(error)


class _InstalledPackagesDialog(QDialog):
    """显示已安装发行包，并在 GUI 线程接收后台查询结果。"""

    def __init__(self, directory: Path, indexes: list[str], parent=None) -> None:
        super().__init__(parent)
        self._directory = directory
        self._indexes = list(indexes)
        self._future = None
        self._progress = None
        self.setWindowTitle(self.tr("已安装的包"))
        self.resize(680, 400)
        layout = QVBoxLayout(self)
        path_label = QLabel(str(directory))
        path_label.setWordWrap(True)
        layout.addWidget(path_label)
        self._table = QTableWidget(0, 3, self)
        self._table.setHorizontalHeaderLabels([
            self.tr("包名"), self.tr("版本"), self.tr("可用新版本")])
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column in (1, 2):
            self._table.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        self._table.itemSelectionChanged.connect(self._update_buttons)
        layout.addWidget(self._table)
        self._status = QLabel()
        self._status.setWordWrap(True)
        layout.addWidget(self._status)
        self._restart_hint = QLabel()
        self._restart_hint.setWordWrap(True)
        layout.addWidget(self._restart_hint)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self._refresh_button = buttons.addButton(self.tr("刷新"), QDialogButtonBox.ButtonRole.ActionRole)
        self._upgrade_button = buttons.addButton(self.tr("升级所选包"), QDialogButtonBox.ButtonRole.ActionRole)
        self._refresh_button.clicked.connect(self._refresh)
        self._upgrade_button.clicked.connect(self._upgrade)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self._check_result)
        self.finished.connect(self._stop_check)
        self._refresh()

    def _update_buttons(self) -> None:
        busy = self._future is not None or (self._progress is not None and self._progress._active)
        self._refresh_button.setEnabled(not busy)
        self._upgrade_button.setEnabled(not busy and self._table.currentRow() >= 0)

    def _refresh(self) -> None:
        if self._future is not None or (self._progress is not None and self._progress._active):
            return
        try:
            packages = list_installed_packages(self._directory)
        except (OSError, ValueError) as exc:
            self._table.setRowCount(0)
            self._status.setText(self.tr("无法读取包列表：{error}").format(error=exc))
            self._update_buttons()
            return
        self._table.setRowCount(len(packages))
        for row, (name, version) in enumerate(packages):
            for column, text in enumerate((name, version, "—")):
                self._table.setItem(row, column, QTableWidgetItem(text))
        if not packages:
            self._status.setText(self.tr("已安装 {count} 个包").format(count=0))
            self._update_buttons()
            return
        self._status.setText(self.tr("正在检查可用新版本…"))
        try:
            self._future = check_package_updates_async(self._directory, self._indexes)
        except Exception as exc:
            self._status.setText(self.tr("检查新版本失败：{error}").format(error=str(exc) or type(exc).__name__))
        else:
            self._timer.start()
        self._update_buttons()

    @Slot()
    def _check_result(self) -> None:
        future = self._future
        if future is None or not future.done():
            return
        self._timer.stop()
        self._future = None
        try:
            updates = future.result()
        except Exception as exc:
            self._status.setText(self.tr("检查新版本失败：{error}").format(error=str(exc) or type(exc).__name__))
        else:
            for row in range(self._table.rowCount()):
                name_item = self._table.item(row, 0)
                update_item = self._table.item(row, 2)
                if name_item is not None and update_item is not None:
                    key = re.sub(r"[-_.]+", "-", name_item.text()).lower()
                    update_item.setText(updates.get(key, "—"))
            self._status.setText(self.tr("已安装 {count} 个包").format(count=self._table.rowCount()))
        self._update_buttons()

    @Slot()
    def _upgrade(self) -> None:
        row = self._table.currentRow()
        if row < 0 or self._future is not None or (self._progress is not None and self._progress._active):
            return
        item = self._table.item(row, 0)
        if item is None:
            return
        progress = _InstallProgressDialog(
            self.tr("升级所选包"), upgrade_installed_package,
            (self._directory, self._indexes, item.text()), self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        self._progress = progress
        progress.installation_finished.connect(self._upgrade_finished)
        progress.finished.connect(self._progress_closed)
        self._update_buttons()
        progress.start()

    @Slot(object)
    def _upgrade_finished(self, error) -> None:
        if not error:
            message = self.tr("升级完成。重启插件管理器后生效。")
            if self._progress is not None:
                self._progress.set_result(message)
            self._restart_hint.setText(message)
            self._refresh()
        self._update_buttons()

    @Slot()
    def _progress_closed(self) -> None:
        progress = self._progress
        self._progress = None
        if progress is not None:
            progress.deleteLater()
        self._update_buttons()

    @Slot()
    def _stop_check(self) -> None:
        self._timer.stop()
        if self._future is not None:
            self._future.cancel()
            self._future = None

    def reject(self) -> None:
        if self._progress is None or not self._progress._active:
            super().reject()

    def closeEvent(self, event) -> None:
        if self._progress is not None and self._progress._active:
            event.ignore()
        else:
            super().closeEvent(event)


class PluginEnvironmentDialog(QDialog):
    settings_changed = Signal()

    def __init__(self, settings_manager: "SettingsManager", parent=None) -> None:
        super().__init__(parent)
        self._settings_manager = settings_manager
        self._worker = None
        self.setWindowTitle(self.tr("插件依赖环境"))
        self.setMinimumWidth(480)
        layout = QVBoxLayout(self)
        hint = QLabel(self.tr("使用当前运行环境安装兼容的 wheel。目录变更后需重启插件管理器。"))
        hint.setWordWrap(True)
        layout.addWidget(hint)

        source_label = QLabel(self.tr(
            "依赖下载源（每行一个，第一行为主源，其余为备用源）："))
        layout.addWidget(source_label)
        self._pip_indexes_edit = QPlainTextEdit(
            "\n".join(settings_manager.plugin_pip_indexes))
        self._pip_indexes_edit.setMaximumHeight(86)
        self._pip_indexes_edit.setPlaceholderText(
            "https://pypi.tuna.tsinghua.edu.cn/simple\nhttps://pypi.org/simple")
        layout.addWidget(self._pip_indexes_edit)

        layout.addWidget(QLabel(self.tr("当前运行环境：{tag}").format(tag=python_tag_text())))

        row = QHBoxLayout()
        self._lib_dir_edit = QLineEdit(settings_manager.plugin_lib_dir)
        self._lib_dir_edit.setPlaceholderText(self.tr("选择插件依赖环境目录"))
        row.addWidget(self._lib_dir_edit, 1)
        self._lib_browse_btn = QPushButton(self.tr("选择…"))
        self._lib_browse_btn.clicked.connect(self._on_browse_lib_dir)
        row.addWidget(self._lib_browse_btn)
        self._lib_clear_btn = QPushButton(self.tr("恢复默认"))
        self._lib_clear_btn.clicked.connect(
            lambda: self._lib_dir_edit.setText(str(self._settings_manager.default_plugin_lib_dir)))
        row.addWidget(self._lib_clear_btn)
        layout.addLayout(row)

        self._lib_status_label = QLabel()
        self._lib_status_label.setWordWrap(True)
        layout.addWidget(self._lib_status_label)
        self._create_btn = QPushButton(self.tr("创建依赖目录"))
        self._create_btn.clicked.connect(self._on_create_lib_dir)
        layout.addWidget(self._create_btn)
        self._packages_btn = QPushButton(self.tr("查看已安装的包"))
        self._packages_btn.clicked.connect(self._show_installed_packages)
        layout.addWidget(self._packages_btn)
        self._buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self._buttons.accepted.connect(self._on_accept)
        self._buttons.rejected.connect(self.reject)
        set_button_box_icons(self._buttons)
        layout.addWidget(self._buttons)
        self._lib_dir_edit.textChanged.connect(self._refresh_lib_status)
        self._refresh_lib_status()

    def _start_worker(self, worker: _EnvironmentWorker) -> None:
        self._worker = worker
        worker.finished.connect(self._worker_finished)
        worker.start()

    @Slot()
    def _worker_finished(self) -> None:
        worker = self._worker
        if worker is None:
            return
        self._worker = None
        self._buttons.setEnabled(True)
        self._lib_dir_edit.setEnabled(True)
        self._lib_browse_btn.setEnabled(True)
        self._lib_clear_btn.setEnabled(True)
        if worker.error:
            QMessageBox.warning(self, self.tr("创建依赖目录失败"), worker.error)
        worker.deleteLater()
        self._refresh_lib_status()

    def _refresh_lib_status(self) -> None:
        raw = self._lib_dir_edit.text().strip()
        can_create = False
        try:
            path = Path(raw).expanduser() if raw else None
            if path is None:
                text = self.tr("未选择依赖环境目录")
            elif is_venv_dir(path):
                text = self.tr("所选目录是虚拟环境")
            elif path.is_dir():
                text = self.tr("所选目录不是虚拟环境（可作为普通库目录）")
            elif path.exists():
                text = self.tr("所选路径不是目录")
            else:
                can_create = path.parent.is_dir()
                if not can_create:
                    text = self.tr("目录及其父目录不存在")
                else:
                    text = self.tr("目录尚不存在；可点击“创建依赖目录”手动创建")
        except (OSError, ValueError) as exc:
            text = self.tr("无法检查目录：{error}").format(error=exc)
        self._lib_status_label.setText(text)
        self._create_btn.setEnabled(bool(can_create and not self._worker))

    def _show_installed_packages(self) -> None:
        raw = self._lib_dir_edit.text().strip()
        if not raw:
            QMessageBox.warning(self, self.tr("已安装的包"), self.tr("请先选择依赖目录。"))
            return
        try:
            indexes = normalize_pip_indexes(self._pip_indexes_edit.toPlainText().splitlines())
        except ValueError as exc:
            QMessageBox.warning(self, self.tr("无效的依赖下载源"), str(exc))
            return
        dialog = _InstalledPackagesDialog(Path(raw).expanduser(), indexes, self)
        dialog.exec()
        dialog.deleteLater()

    def _on_browse_lib_dir(self) -> None:
        start = self._lib_dir_edit.text().strip() or str(get_data_dir())
        chosen = QFileDialog.getExistingDirectory(self, self.tr("选择插件依赖环境目录"), start)
        if chosen:
            self._lib_dir_edit.setText(chosen)

    def _on_create_lib_dir(self) -> None:
        raw = self._lib_dir_edit.text().strip()
        if not raw or self._worker:
            return
        target = Path(raw).expanduser()
        try:
            if target.exists() and (
                    not target.is_dir() or any(target.iterdir())):
                raise ValueError(self.tr("目标目录必须为空"))
            if not target.parent.is_dir():
                raise ValueError(self.tr("目标目录的父目录不存在"))
        except (OSError, ValueError) as exc:
            title = self.tr("创建依赖目录失败")
            QMessageBox.warning(self, title, str(exc))
            self._refresh_lib_status()
            return
        self._lib_dir_edit.setEnabled(False)
        self._lib_browse_btn.setEnabled(False)
        self._lib_clear_btn.setEnabled(False)
        self._buttons.setEnabled(False)
        self._start_worker(_EnvironmentWorker(target, self))
        self._refresh_lib_status()

    def _on_accept(self) -> None:
        if self._worker is not None:
            return
        raw = self._lib_dir_edit.text().strip()
        try:
            indexes = normalize_pip_indexes(
                self._pip_indexes_edit.toPlainText().splitlines())
        except ValueError as exc:
            QMessageBox.warning(self, self.tr("无效的依赖下载源"), str(exc))
            return
        try:
            candidate = (Path(raw).expanduser().resolve() if raw
                         else self._settings_manager.default_plugin_lib_dir)
            if not candidate.exists():
                candidate.mkdir(exist_ok=True)
            target, message = resolve_lib_path(str(candidate))
        except (OSError, RuntimeError, ValueError) as exc:
            target, message = None, str(exc)
        if target is None:
            QMessageBox.warning(self, self.tr("插件依赖环境"), message)
            return
        changed = False
        if str(candidate) != self._settings_manager.plugin_lib_dir:
            self._settings_manager.set_plugin_lib_dir(str(candidate))
            changed = True
        if indexes != self._settings_manager.plugin_pip_indexes:
            self._settings_manager.set_plugin_pip_indexes(indexes)
            changed = True
        if changed:
            self.settings_changed.emit()
        self.accept()

    def reject(self) -> None:
        if self._worker is None:
            super().reject()

    def closeEvent(self, event) -> None:
        if self._worker is not None:
            event.ignore()
        else:
            super().closeEvent(event)


# ═══════════════════════════════════════════════════════════════════
# 基础设置对话框
# ═══════════════════════════════════════════════════════════════════

class BasicSettingsDialog(QDialog):
    """
    插件管理器基础设置对话框

    包含日志等级等基础配置。
    """

    # 设置变更信号
    settings_changed = Signal()

    def __init__(self, settings_manager: "SettingsManager", parent=None) -> None:
        super().__init__(parent)
        self._settings_manager = settings_manager
        self.setWindowTitle(
            QCoreApplication.translate("SettingsDialog", "基础设置"))
        self.setWindowIcon(action_icon("app"))
        self.setMinimumWidth(400)
        self._setup_ui()

    def _setup_ui(self) -> None:
        _translate = QCoreApplication.translate
        layout = QVBoxLayout(self)

        # ── 主进程日志设置组 ──
        main_log_group = QGroupBox(_translate("SettingsDialog", "主进程文件日志"))
        main_log_layout = QFormLayout(main_log_group)

        self._file_log_level_combo = QComboBox()
        self._file_log_level_combo.addItems(SettingsManager.LOG_LEVELS)
        index = self._file_log_level_combo.findText(
            self._settings_manager.file_log_level)
        if index >= 0:
            self._file_log_level_combo.setCurrentIndex(index)

        file_log_label = QLabel(_translate("SettingsDialog", "日志等级"))
        file_log_label.setToolTip(_translate("SettingsDialog", "主进程日志文件的记录等级"))
        main_log_layout.addRow(file_log_label, self._file_log_level_combo)

        layout.addWidget(main_log_group)

        # ── 日志查看器设置组 ──
        viewer_group = QGroupBox(_translate("SettingsDialog", "日志查看器"))
        viewer_layout = QFormLayout(viewer_group)

        self._viewer_log_level_combo = QComboBox()
        self._viewer_log_level_combo.addItems(SettingsManager.LOG_LEVELS)
        index = self._viewer_log_level_combo.findText(
            self._settings_manager.viewer_log_level)
        if index >= 0:
            self._viewer_log_level_combo.setCurrentIndex(index)

        viewer_log_label = QLabel(_translate("SettingsDialog", "日志等级"))
        viewer_log_label.setToolTip(
            _translate("SettingsDialog", "日志查看器显示的日志等级"))
        viewer_layout.addRow(viewer_log_label, self._viewer_log_level_combo)

        self._auto_scroll_cb = ToggleSwitch()
        self._auto_scroll_cb.setChecked(
            self._settings_manager.viewer_auto_scroll)
        viewer_layout.addRow(_translate(
            "SettingsDialog", "自动滚动"), self._auto_scroll_cb)

        self._show_source_cb = ToggleSwitch()
        self._show_source_cb.setChecked(
            self._settings_manager.viewer_show_source)
        viewer_layout.addRow(_translate(
            "SettingsDialog", "显示来源"), self._show_source_cb)

        layout.addWidget(viewer_group)

        # 按钮盒
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self._on_accept)
        button_box.rejected.connect(self.reject)
        set_button_box_icons(button_box)
        layout.addWidget(button_box)

    def _on_accept(self) -> None:
        """保存设置"""
        changed = False

        # 主进程文件日志等级
        new_file_level = self._file_log_level_combo.currentText()
        if new_file_level != self._settings_manager.file_log_level:
            self._settings_manager.set_file_log_level(
                new_file_level)  # type: ignore
            changed = True

        # 日志查看器等级
        new_viewer_level = self._viewer_log_level_combo.currentText()
        if new_viewer_level != self._settings_manager.viewer_log_level:
            self._settings_manager.set_viewer_log_level(
                new_viewer_level)  # type: ignore
            changed = True

        # 自动滚动
        new_auto_scroll = self._auto_scroll_cb.isChecked()
        if new_auto_scroll != self._settings_manager.viewer_auto_scroll:
            self._settings_manager.set_viewer_auto_scroll(new_auto_scroll)
            changed = True

        # 显示来源
        new_show_source = self._show_source_cb.isChecked()
        if new_show_source != self._settings_manager.viewer_show_source:
            self._settings_manager.set_viewer_show_source(new_show_source)
            changed = True

        if changed:
            self.settings_changed.emit()
        self.accept()


# ═══════════════════════════════════════════════════════════════════
# 日志查看对话框
# ═══════════════════════════════════════════════════════════════════

class LogViewerDialog(QDialog):
    """
    日志查看对话框（非模态）

    通过 loguru sink 实时显示日志。
    """

    # 日志信号: time_str, level, source, message
    _log_signal = Signal(str, str, str, str)

    # 支持的日志等级
    LOG_LEVELS = ["TRACE", "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

    def __init__(
        self,
        plugin_names: list[str],
        initial_log: str = "main",
        initial_level: str = "DEBUG",
        auto_scroll: bool = True,
        show_source: bool = False,
        parent=None,
        display_names: dict[str, str] | None = None,
    ) -> None:
        """
        Args:
            plugin_names: 插件稳定标识列表（日志源 key）
            initial_log: 初始显示的日志（"main" 或插件标识）
            initial_level: 初始日志等级
            auto_scroll: 自动滚动默认值
            show_source: 显示来源信息默认值
            parent: 父窗口
            display_names: ``{稳定标识: 显示名}``；缺失时回退到标识本身
        """
        super().__init__(parent)
        self.setWindowTitle(QCoreApplication.translate(
            "LogViewerDialog", "日志查看"))
        self.setWindowIcon(action_icon("app"))
        self.setMinimumSize(900, 600)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMaximizeButtonHint)

        self._plugin_names = plugin_names
        self._display_names: dict[str, str] = dict(display_names or {})
        self._current_log = initial_log
        self._current_level = initial_level
        self._auto_scroll_default = auto_scroll
        self._show_source_default = show_source
        self._sink_id: int | None = None

        self._setup_ui()
        self._log_signal.connect(self._append_log_line)
        self._attach_sink(initial_log)

    def _plugin_label(self, key: str) -> str:
        """日志源下拉项文本：显示名 + 模板；稳定标识仅用于查找。"""
        return QCoreApplication.translate(
            "LogViewerDialog", "插件: {name}").replace(
                "{name}", self._display_names.get(key, key))

    def update_display_names(self, display_names: dict[str, str]) -> None:
        """语言切换时刷新插件来源项文本；选择项与 sink 保持不变。"""
        self._display_names.update(display_names)
        for index in range(self._log_combo.count()):
            key = self._log_combo.itemData(index)
            if key in (None, "main"):
                continue
            self._log_combo.setItemText(index, self._plugin_label(str(key)))

    def _setup_ui(self) -> None:
        _translate = QCoreApplication.translate
        layout = QVBoxLayout(self)

        # 顶部：日志选择
        top_layout = QHBoxLayout()

        top_layout.addWidget(QLabel(_translate("LogViewerDialog", "日志源:")))

        self._log_combo = QComboBox()
        self._log_combo.addItem(_translate("LogViewerDialog", "主进程"), "main")
        for name in self._plugin_names:
            self._log_combo.addItem(self._plugin_label(name), name)
        self._log_combo.currentIndexChanged.connect(self._on_log_changed)
        top_layout.addWidget(self._log_combo)

        top_layout.addSpacing(20)

        # 日志等级
        top_layout.addWidget(QLabel(_translate("LogViewerDialog", "等级:")))

        self._level_combo = QComboBox()
        self._level_combo.addItems(self.LOG_LEVELS)
        self._level_combo.setCurrentText(self._current_level)
        self._level_combo.currentIndexChanged.connect(self._on_level_changed)
        top_layout.addWidget(self._level_combo)

        top_layout.addSpacing(20)

        # 自动滚动
        top_layout.addWidget(QLabel(_translate("LogViewerDialog", "自动滚动")))
        self._auto_scroll_cb = ToggleSwitch()
        self._auto_scroll_cb.setChecked(self._auto_scroll_default)
        top_layout.addWidget(self._auto_scroll_cb)

        # 显示来源
        top_layout.addWidget(QLabel(_translate("LogViewerDialog", "显示来源")))
        self._show_source_cb = ToggleSwitch()
        self._show_source_cb.setChecked(self._show_source_default)
        top_layout.addWidget(self._show_source_cb)

        # 清空按钮
        clear_btn = QPushButton(_translate("LogViewerDialog", "清空"))
        set_action_icon(clear_btn, "clear")
        clear_btn.clicked.connect(self._clear_log)
        top_layout.addWidget(clear_btn)

        top_layout.addStretch()
        layout.addLayout(top_layout)

        # 中部：日志内容
        self._log_view = QPlainTextEdit()
        self._log_view.setReadOnly(True)
        self._log_view.setMaximumBlockCount(5000)  # 限制行数
        self._log_view.setStyleSheet("""
            QPlainTextEdit {
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                background-color: #1e1e1e;
                color: #d4d4d4;
            }
        """)
        layout.addWidget(self._log_view)

        # 底部：按钮
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        button_box.rejected.connect(self.close)
        set_button_box_icons(button_box)
        layout.addWidget(button_box)

    def _attach_sink(self, log_name: str) -> None:
        """添加 loguru sink"""
        # 移除旧 sink
        if self._sink_id is not None:
            try:
                loguru.logger.remove(self._sink_id)
            except ValueError:
                pass
            self._sink_id = None

        self._current_log = log_name

        # 清空显示
        self._log_view.clear()

        # 保存信号引用（闭包需要）
        log_signal = self._log_signal

        # 根据日志源设置过滤器
        if log_name == "main":
            # 主进程日志：排除插件日志
            def filter_func(record):  # type: ignore
                return True
        else:
            # 插件日志：只显示该插件
            def filter_func(record, pn=log_name):
                return record["extra"].get("plugin") == pn

        # sink 函数
        def sink_write(message):
            record = message.record
            time_obj = record["time"]
            time_str = time_obj.strftime(
                "%Y-%m-%d %H:%M:%S.%f")[:-3]  # 去掉最后3位微秒
            level = record["level"].name
            # 来源信息: name:function:line
            source = f"{record['name']}:{record['function']}:{record['line']}"
            text = str(message)
            log_signal.emit(time_str, level, source, text)

        # 添加 sink
        self._sink_id = loguru.logger.add(
            sink_write,
            level=self._current_level,
            filter=filter_func,
            format="{message}",
        )
        logger.debug(
            f"Log viewer sink attached: {log_name}, level={self._current_level}, sink_id={self._sink_id}")

    def _append_log_line(self, time_str: str, level: str, source: str, message: str) -> None:
        """追加一行日志"""
        if self._show_source_cb.isChecked():
            line = f"{time_str} | {level:<7} | {source} | {message}"
        else:
            line = f"{time_str} | {level:<7} | {message}"

        # 简单的颜色标记
        if "ERROR" in level or "CRITICAL" in level:
            self._log_view.appendHtml(
                f'<span style="color:#f44747">{line}</span>')
        elif "WARNING" in level:
            self._log_view.appendHtml(
                f'<span style="color:#dcdcaa">{line}</span>')
        elif "DEBUG" in level or "TRACE" in level:
            self._log_view.appendHtml(
                f'<span style="color:#808080">{line}</span>')
        elif "INFO" in level:
            self._log_view.appendHtml(
                f'<span style="color:#4ec9b0">{line}</span>')
        else:
            self._log_view.appendPlainText(line)

        if self._auto_scroll_cb.isChecked():
            self._log_view.ensureCursorVisible()

    def _on_log_changed(self, index: int) -> None:
        """日志源切换"""
        log_name = self._log_combo.itemData(index)
        self._attach_sink(log_name)

    def _on_level_changed(self, index: int) -> None:
        """日志等级切换"""
        self._current_level = self._level_combo.currentText()
        self._attach_sink(self._current_log)

    def _clear_log(self) -> None:
        """清空日志显示"""
        self._log_view.clear()

    def clear_display(self) -> None:
        """清空日志显示（供外部在日志文件被清理后同步界面）。"""
        self._clear_log()

    def closeEvent(self, event) -> None:
        """关闭时移除 sink"""
        if self._sink_id is not None:
            try:
                loguru.logger.remove(self._sink_id)
            except ValueError:
                pass
            self._sink_id = None
        super().closeEvent(event)

    def show_log(self, log_name: str) -> None:
        """切换到指定日志，并确保 sink 存在。

        对话框关闭后 ``closeEvent`` 会移除 sink；如果重开时日志源、
        等级都没变化，``update_settings`` 也不会重建 sink。这里在切换
        index 后兜底 attach（同时清屏），保证重开后日志继续刷新。
        """
        # 如果日志源不在列表中，添加它
        index = self._log_combo.findData(log_name)
        if index < 0 and log_name != "main":
            self._log_combo.addItem(self._plugin_label(log_name), log_name)
            index = self._log_combo.count() - 1

        if index >= 0:
            self._log_combo.setCurrentIndex(index)
        # 源/等级未变的重开路径不会触发上述信号，也不进 update_settings
        # 的 attach 分支；显式确保 sink 存在。
        self.ensure_sink()

    def update_settings(self, level: str, auto_scroll: bool, show_source: bool) -> None:
        """更新设置"""
        # 更新日志等级
        if level != self._current_level:
            self._current_level = level
            self._level_combo.setCurrentText(level)
            self._attach_sink(self._current_log)

        # 更新自动滚动
        self._auto_scroll_cb.setChecked(auto_scroll)

        # 更新显示来源
        self._show_source_cb.setChecked(show_source)

    def ensure_sink(self) -> None:
        """确保 sink 存在（对话框关闭后重开时调用）。

        关闭时 ``closeEvent`` 会移除 sink；若重开时日志等级与日志源都没变，
        ``update_settings`` / ``show_log`` 都不会触发 ``_attach_sink``，
        日志将永久停更。这里显式重建 sink 并清屏。
        """
        if self._sink_id is None:
            self._attach_sink(self._current_log)


# ═══════════════════════════════════════════════════════════════════
# 控制授权配置对话框
# ═══════════════════════════════════════════════════════════════════

class ControlAuthorizationDialog(QDialog):
    """
    控制授权配置对话框

    管理插件对控制命令的使用权限。
    只显示声明了需要该控制权限的插件。
    """

    def __init__(
        self,
        plugin_controls: dict[str, list[type]],
        parent=None,
        display_names: dict[str, str] | None = None,
    ):
        """
        Args:
            plugin_controls: {plugin_key: [command_type, ...]}
                插件声明需要的控制权限（key 为稳定标识）
            parent: 父窗口
            display_names: ``{稳定标识: 显示名}``；下拉框只展示显示名，
                授权记录仍写入稳定标识
        """
        super().__init__(parent)
        self._plugin_controls = plugin_controls
        self._display_names: dict[str, str] = dict(display_names or {})
        self._auth_manager = ControlAuthorizationManager.instance()
        # 每行下拉框的初始值（row → plugin_key / None）。
        # 确定时只保存「用户实际改动过」的行，避免把当前不在候选列表里的
        # 既有授权静默撤销。
        self._initial: dict[int, str | None] = {}
        # 每行声明了该权限的候选插件（row → [plugin_key, ...]），
        # 供下拉框变化时刷新状态列复用。
        self._row_eligible: dict[int, list[str]] = {}

        self.setWindowTitle(self.tr("控制授权配置"))
        self.setWindowIcon(action_icon("app"))
        self.setMinimumWidth(500)
        self.setMinimumHeight(300)

        self._setup_ui()
        self._load_authorizations()

    def _combo_label(self, key: str) -> str:
        """下拉框展示文本：显示名优先，未声明时回退到稳定标识。"""
        return self._display_names.get(key, key)

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # 说明文字
        info_label = QLabel(self.tr(
            "每个控制命令只能授权给一个插件。\n"
            "未授权的控制命令，所有插件都不能使用。\n"
            "下拉列表仅显示声明了该权限的插件。"
        ))
        info_label.setStyleSheet("color: gray; padding: 8px;")
        layout.addWidget(info_label)

        # 表格
        self._table = QTableWidget()
        self._table.setColumnCount(3)
        self._table.setHorizontalHeaderLabels([
            self.tr("控制命令"),
            self.tr("授权插件"),
            self.tr("状态"),
        ])
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self._table.setColumnWidth(2, 80)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        layout.addWidget(self._table)

        # 按钮
        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btns.accepted.connect(self._on_accept)
        btns.rejected.connect(self.reject)
        set_button_box_icons(btns)
        layout.addWidget(btns)

    def update_display_names(self, display_names: dict[str, str]) -> None:
        """语言切换时刷新插件下拉框文本；授权记录与选中项保持不变。"""
        self._display_names.update(display_names)
        for combo in getattr(self, "_combos", []):
            for index in range(1, combo.count()):
                key = combo.itemData(index)
                if key is None:
                    continue
                combo.setItemText(index, self._combo_label(str(key)))

    def changeEvent(self, event) -> None:
        """语言切换时刷新表头与“未授权”项。"""
        if event.type() == QEvent.Type.LanguageChange:
            self._table.setHorizontalHeaderLabels([
                self.tr("控制命令"), self.tr("授权插件"), self.tr("状态")])
            for combo in getattr(self, "_combos", []):
                if combo.count():
                    combo.setItemText(0, self.tr("未授权"))
        super().changeEvent(event)

    def _load_authorizations(self) -> None:
        """加载授权状态到表格"""
        control_types = self._auth_manager.get_all_control_types()
        status = self._auth_manager.get_authorization_status()

        self._table.setRowCount(len(control_types))
        self._combos: list[QComboBox] = []
        self._initial.clear()
        self._row_eligible.clear()

        for row, cmd_type in enumerate(control_types):
            try:
                tag = self._auth_manager._get_tag(cmd_type)
            except ValueError:
                continue

            # 控制命令名称：主显示简短中文名，tooltip 给说明与类名，
            # 避免只剩英文类名看不出用途
            cmd_label = command_label(cmd_type)
            name_item = QTableWidgetItem(f"{cmd_label} ({tag})")
            name_item.setToolTip(
                f"{cmd_label}\n"
                f"{command_hint(cmd_type)}\n"
                f"{self.tr('类名:')} {cmd_type.__name__}")
            name_item.setData(Qt.ItemDataRole.UserRole, cmd_type)  # 存储类型
            self._table.setItem(row, 0, name_item)

            # 找出声明了该控制权限的插件
            eligible_plugins = [
                plugin_name
                for plugin_name, controls in self._plugin_controls.items()
                if any(
                    self._is_same_command_type(cmd_type, c)
                    for c in controls
                )
            ]

            # 插件下拉框
            combo = QComboBox()
            combo.addItem(self.tr("未授权"), None)  # index 0 = 未授权

            if eligible_plugins:
                for plugin_name in sorted(eligible_plugins):
                    combo.addItem(self._combo_label(plugin_name), plugin_name)
            else:
                # 没有插件声明需要该权限，禁用下拉框
                combo.setEnabled(False)

            # 设置当前值
            current_plugin = status.get(tag)
            if current_plugin and current_plugin in eligible_plugins:
                idx = combo.findData(current_plugin)
                if idx >= 0:
                    combo.setCurrentIndex(idx)

            self._table.setCellWidget(row, 1, combo)
            self._combos.append(combo)

            # 记录初始值与候选列表（按 row 索引，与 combo 数量对齐）
            self._initial[row] = combo.currentData()
            self._row_eligible[row] = eligible_plugins

            # 状态显示
            self._update_status(row, current_plugin, eligible_plugins)

            # 连接下拉框变化
            combo.currentIndexChanged.connect(
                lambda _, r=row: self._on_combo_changed(r))

    def _is_same_command_type(self, type1: type, type2: type) -> bool:
        """判断两个命令类型是否相同（通过 tag）"""
        try:
            tag1 = self._auth_manager._get_tag(type1)
            tag2 = self._auth_manager._get_tag(type2)
            return tag1 == tag2
        except ValueError:
            return type1 is type2

    def _update_status(
        self,
        row: int,
        plugin_name: str | None,
        eligible_plugins: list[str],
    ) -> None:
        """更新状态列"""
        if not eligible_plugins:
            status_item = QTableWidgetItem(self.tr("无申请"))
            status_item.setForeground(QColor("#9e9e9e"))
        elif plugin_name:
            status_item = QTableWidgetItem(self.tr("● 已授权"))
            status_item.setForeground(QColor("#4caf50"))
        else:
            status_item = QTableWidgetItem(self.tr("○ 未授权"))
            status_item.setForeground(QColor("#ff9800"))
        self._table.setItem(row, 2, status_item)

    def _on_combo_changed(self, row: int) -> None:
        """下拉框变化时更新状态"""
        combo: QComboBox = self._table.cellWidget(row, 1)  # type: ignore
        if combo is None:
            return
        plugin_name = combo.currentData()
        # 复用加载时缓存的候选列表，避免传空列表导致状态列恒显示「无申请」
        eligible_plugins = self._row_eligible.get(row, [])
        self._update_status(row, plugin_name, eligible_plugins)

    def _on_accept(self) -> None:
        """确定按钮：只保存用户实际改动过的行。

        未改动的行保持原授权不变：既不会撤销「已授权但当前不在候选列表」
        的插件，也不会重复写入相同授权。
        """
        for row in range(self._table.rowCount()):
            name_item: QTableWidgetItem = self._table.item(
                row, 0)  # type: ignore
            combo: QComboBox = self._table.cellWidget(row, 1)  # type: ignore
            if name_item is None or combo is None:
                # 该行没有可编辑控件（例如 tag 解析失败），跳过
                continue

            cmd_type = name_item.data(Qt.ItemDataRole.UserRole)
            if cmd_type is None:
                continue

            plugin_name = combo.currentData()
            if row in self._initial and plugin_name == self._initial[row]:
                # 用户未改动该行 → 保持原值
                continue

            if plugin_name is None:
                self._auth_manager.revoke(cmd_type)
            else:
                self._auth_manager.authorize(cmd_type, plugin_name)

        self._auth_manager.save()
        self.accept()


# ═══════════════════════════════════════════════════════════════════
# 主窗口
# ═══════════════════════════════════════════════════════════════════


def _section_border_color(widget: QWidget) -> QColor:
    color = widget.palette().color(QPalette.ColorRole.WindowText)
    color.setAlphaF(0.32)
    return color


class _SectionDivider(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(1)

    def paintEvent(self, event) -> None:
        with QPainter(self) as painter:
            painter.fillRect(event.rect(), _section_border_color(self))


class _SectionFrame(QWidget):
    def __init__(self):
        super().__init__()
        self.setContentsMargins(2, 2, 2, 2)

    def paintEvent(self, event) -> None:
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(_section_border_color(self))
            painter.setBrush(self.palette().base())
            outline = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
            painter.drawRoundedRect(outline, 6, 6)


class PluginManagerWindow(QMainWindow):
    """插件管理器主窗口"""

    connection_changed = Signal(bool)
    _show_requested = Signal()
    _auto_update_task: PluginAutoUpdateTask | None = None
    _after_auto_update: Callable[[], object] | None = None
    _pending_restart_tab: str | None = None

    def __init__(self, plugin_manager: PluginManager, parent=None):
        super().__init__(parent)

        self._manager = plugin_manager
        # 保留进程级应用图标；QMainWindow 未显式设置时继承 QApplication.windowIcon()。
        self._show_requested.connect(
            self.show_and_raise, Qt.ConnectionType.QueuedConnection)

        # 状态持久化
        self._state_mgr = self._manager.state_manager

        # 设置管理
        self._settings_mgr = SettingsManager(get_data_dir())

        self.setWindowTitle(self.tr("插件管理器"))
        self.setMinimumSize(800, 600)

        # 系统托盘不可用时 _setup_tray_icon 会提前返回，先置空避免后续访问未定义属性
        self._tray_icon: QSystemTrayIcon | None = None
        self._tray_menu: QMenu | None = None
        self._tray_act_show = None
        self._tray_act_quit = None

        self._setup_ui()
        self._connect_signals()
        self._setup_tray_icon()

        # 应用已保存的状态到插件
        self._apply_saved_states()

        # 连接所有插件的 ready 信号，就绪后自动刷新列表
        for p in self._manager.plugins.values():
            self._watch_plugin_lifecycle(p)

        self._refresh_plugin_list()

        saved_size = self._settings_mgr.settings.window_size
        if saved_size is not None:
            width, height = saved_size
            screen = self.screen()
            if screen is not None:
                available = screen.availableSize()
                width, height = min(width, available.width()), min(height, available.height())
            self.resize(width, height)
        self._window_size_timer = QTimer(self)
        self._window_size_timer.setInterval(400)
        self._window_size_timer.setSingleShot(True)
        self._window_size_timer.timeout.connect(self._save_window_size)

        # 定时刷新连接状态
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._poll_connection_status)
        self._poll_connection_status()
        self._timer.start(1000)

        self._auto_update_timer = QTimer(self)
        self._auto_update_timer.setSingleShot(True)
        self._auto_update_timer.timeout.connect(self._start_auto_update)
        app = QApplication.instance()
        assert app is not None
        app.aboutToQuit.connect(self._save_window_size)
        app.aboutToQuit.connect(self._stop_auto_update)
        if self._settings_mgr.settings.auto_update_plugins:
            self._auto_update_timer.start(0)

    # ── UI ───────────────────────────────────────────────

    def _setup_ui(self) -> None:
        """构建界面"""
        # ── 菜单栏 ──
        menubar = self.menuBar()
        # macOS：Qt 默认把菜单栏移到屏幕顶部系统菜单栏（原生模式），
        # 窗口内不渲染菜单栏，且原生模式不支持左上角 corner widget
        # （「插件列表」按钮）。这里禁用原生菜单栏，保持与 Windows
        # 一致的窗口内菜单栏布局。
        if sys.platform == "darwin":
            menubar.setNativeMenuBar(False)

        # 插件菜单
        self._menu_plugins = menubar.addMenu(self.tr("插件"))
        self._act_plugin_market = self._menu_plugins.addAction(
            self.tr("插件市场..."))
        set_action_icon(self._act_plugin_market, "market")
        self._act_plugin_market.triggered.connect(self._open_plugin_market)
        self._act_import_zip = self._menu_plugins.addAction(self.tr("从 ZIP 导入插件…"))
        set_action_icon(self._act_import_zip, "import")
        self._act_import_zip.triggered.connect(self._import_plugin_zip)
        self._act_export_plugin_data = self._menu_plugins.addAction(
            self.tr("导出插件数据…"))
        set_action_icon(self._act_export_plugin_data, "upload")
        self._act_export_plugin_data.triggered.connect(self._export_plugin_data)
        self._act_import_plugin_data = self._menu_plugins.addAction(
            self.tr("导入插件数据…"))
        set_action_icon(self._act_import_plugin_data, "import")
        self._act_import_plugin_data.triggered.connect(self._import_plugin_data)
        self._menu_plugins.addSeparator()
        self._act_auto_update = self._menu_plugins.addAction(self.tr("自动更新插件"))
        set_action_icon(self._act_auto_update, "refresh")
        self._act_auto_update.setCheckable(True)
        self._act_auto_update.setChecked(self._settings_mgr.settings.auto_update_plugins)
        self._act_auto_update.triggered.connect(self._set_auto_update)
        self._act_restart = self._menu_plugins.addAction(self.tr("重启插件管理器"))
        set_action_icon(self._act_restart, "refresh")
        self._act_restart.triggered.connect(self.restart_plugin_manager)

        # 顶层菜单不设置图标：Qt 菜单栏可能只绘制图标而隐藏标题。
        self._menu_settings = menubar.addMenu(self.tr("设置"))

        # 基础设置动作
        self._act_basic_settings = self._menu_settings.addAction(
            self.tr("基础设置..."))
        set_action_icon(self._act_basic_settings, "settings")
        self._act_basic_settings.triggered.connect(
            self._open_basic_settings_dialog)

        self._act_plugin_environment = self._menu_settings.addAction(
            self.tr("插件依赖环境..."))
        set_action_icon(self._act_plugin_environment, "dependency")
        self._act_plugin_environment.triggered.connect(
            self._open_plugin_environment_dialog)

        # 控制授权动作
        self._act_control_auth = self._menu_settings.addAction(
            self.tr("控制授权..."))
        set_action_icon(self._act_control_auth, "authorize")
        self._act_control_auth.triggered.connect(
            self._open_control_auth_dialog)

        self._menu_settings.addSeparator()
        self._act_plugin_list = self._menu_settings.addAction(self.tr("插件列表"))
        set_action_icon(self._act_plugin_list, "window")
        self._act_plugin_list.setCheckable(True)
        self._act_plugin_list.setChecked(self._settings_mgr.settings.show_plugin_list)

        # 工具菜单
        self._menu_tools = menubar.addMenu(self.tr("工具"))
        self._act_log_viewer = self._menu_tools.addAction(self.tr("查看日志"))
        set_action_icon(self._act_log_viewer, "log")
        self._act_log_viewer.triggered.connect(lambda: self._open_log_viewer())

        self._act_clear_logs = self._menu_tools.addAction(
            self.tr("清理全部日志..."))
        set_action_icon(self._act_clear_logs, "clear")
        self._act_clear_logs.setToolTip(
            self.tr("清空日志目录下的所有日志文件内容"))
        self._act_clear_logs.triggered.connect(self._clear_all_logs)

        self._menu_tools.addSeparator()
        self._debug_act = self._menu_tools.addAction(self.tr("启动调试"))
        set_action_icon(self._debug_act, "debug")
        self._debug_act.triggered.connect(self._start_debug)

        # 帮助菜单
        self._menu_help = menubar.addMenu(self.tr("帮助"))
        self._act_dev_guide = self._menu_help.addAction(self.tr("插件开发指南"))
        set_action_icon(self._act_dev_guide, "guide")
        self._act_dev_guide.triggered.connect(self._open_dev_guide)
        self._act_about = self._menu_help.addAction(self.tr("关于"))
        set_action_icon(self._act_about, "info")
        self._act_about.triggered.connect(self._open_about)

        self._plugin_list_btn = QToolButton(menubar)
        self._plugin_list_btn.setDefaultAction(self._act_plugin_list)
        self._plugin_list_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._plugin_list_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self._plugin_list_btn.setAutoRaise(True)
        menubar.setCornerWidget(self._plugin_list_btn, Qt.Corner.TopLeftCorner)

        # ── 主布局：左侧插件列表 + 右侧标签页 ──
        central = QWidget()
        central_layout = QVBoxLayout(central)
        central_layout.setContentsMargins(0, 0, 0, 0)
        central_layout.setSpacing(0)
        central_layout.addWidget(_SectionDivider())
        self._setup_notices(central_layout)

        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(6, 4, 6, 6)
        main_layout.setSpacing(6)
        central_layout.addLayout(main_layout, stretch=1)

        # ── 左侧：插件列表面板 ──
        left_panel = _SectionFrame()
        self._plugin_list_panel = left_panel
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)

        # 标题
        heading = QHBoxLayout()
        heading.setContentsMargins(8, 4, 6, 4)
        self._title_label = QLabel(self.tr("插件列表"))
        title_font = self._title_label.font()
        title_font.setBold(True)
        self._title_label.setFont(title_font)
        heading.addWidget(self._title_label, 1)
        self._market_btn = QPushButton(self.tr("插件市场"))
        set_action_icon(self._market_btn, "market")
        self._market_btn.clicked.connect(self._act_plugin_market.trigger)
        heading.addWidget(self._market_btn)
        self._refresh_btn = QToolButton()
        self._refresh_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._refresh_btn.setAccessibleName(self.tr("刷新插件列表"))
        set_action_icon(self._refresh_btn, "refresh")
        self._refresh_btn.setToolTip(self.tr("刷新插件列表"))
        heading.addWidget(self._refresh_btn)
        left_layout.addLayout(heading)
        left_layout.addWidget(_SectionDivider())

        # 插件列表
        lst = PluginListWidget()
        lst.setViewMode(QListView.ViewMode.ListMode)
        lst.setSelectionMode(QListView.SelectionMode.SingleSelection)
        lst.setEditTriggers(QListView.EditTrigger.NoEditTriggers)
        lst.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        lst.setMouseTracking(True)
        lst.setSpacing(0)
        lst.setIconSize(QSize(28, 28))
        lst.setAccessibleName(self.tr("插件列表"))
        lst.menu_requested.connect(self._on_list_context_menu)
        lst.setFrameShape(QFrame.Shape.NoFrame)
        lst.viewport().setBackgroundRole(QPalette.ColorRole.Base)
        self._list = lst
        left_layout.addWidget(lst, 1)

        self._plugin_details_btn = QPushButton(self.tr("查看详情"))
        set_action_icon(self._plugin_details_btn, "info")
        self._plugin_details_btn.hide()
        left_layout.addWidget(self._plugin_details_btn, alignment=Qt.AlignmentFlag.AlignHCenter)

        left_panel.setMinimumWidth(220)
        left_panel.setMaximumWidth(350)
        main_layout.addWidget(left_panel)

        # 记录被关闭（但未销毁）的插件名称
        self._closed_plugins: set[str] = set()

        # ── 右侧：可分离标签页 ──
        self._tab_widget = DetachableTabWidget()
        self._tab_widget.tab_detached.connect(self._on_tab_detached)
        self._tab_widget.tab_attach_requested.connect(self._on_tab_attached)
        self._tab_widget.tab_close_requested.connect(self._on_tab_closed)
        self._tab_widget.window_close_requested.connect(self._on_detached_window_closed)
        self._workspace = QStackedWidget()
        self._workspace.addWidget(self._tab_widget)
        self._empty_workspace = QWidget()
        empty_layout = QVBoxLayout(self._empty_workspace)
        empty_layout.setContentsMargins(24, 24, 24, 24)
        empty_layout.setSpacing(8)
        empty_layout.addStretch()
        self._empty_title = QLabel()
        self._empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_title_font = self._empty_title.font()
        empty_title_font.setBold(True)
        empty_title_font.setPointSizeF(empty_title_font.pointSizeF() + 3)
        self._empty_title.setFont(empty_title_font)
        empty_layout.addWidget(self._empty_title)
        self._empty_hint = QLabel()
        self._empty_hint.setWordWrap(True)
        self._empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(self._empty_hint)
        self._empty_market_btn = QPushButton(self.tr("打开插件市场"))
        set_action_icon(self._empty_market_btn, "market")
        self._empty_market_btn.clicked.connect(self._act_plugin_market.trigger)
        empty_layout.addWidget(self._empty_market_btn, alignment=Qt.AlignmentFlag.AlignHCenter)
        empty_layout.addStretch()
        self._workspace.addWidget(self._empty_workspace)
        right_panel = _SectionFrame()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addWidget(self._workspace)
        main_layout.addWidget(right_panel, stretch=1)

        self.setCentralWidget(central)
        self._set_plugin_list_visible(self._act_plugin_list.isChecked())
        self._act_plugin_list.triggered.connect(self._save_plugin_list_visibility)

    @Slot(bool)
    def _save_plugin_list_visibility(self, visible: bool) -> None:
        try:
            self._settings_mgr.set_show_plugin_list(visible)
        except OSError as exc:
            self._act_plugin_list.setChecked(self._settings_mgr.settings.show_plugin_list)
            QMessageBox.warning(self, self.tr("插件管理器"),
                                self.tr("保存插件设置失败：\n{err}").format(err=exc))
            return
        self._set_plugin_list_visible(visible)

    def _set_plugin_list_visible(self, visible: bool) -> None:
        self._plugin_list_panel.setVisible(visible)
        self._plugin_list_btn.setArrowType(
            Qt.ArrowType.LeftArrow if visible else Qt.ArrowType.RightArrow)

    def _setup_notices(self, layout: QVBoxLayout) -> None:
        self._connection_notice = QLabel()
        self._operation_notice = QLabel()
        for label in (self._connection_notice, self._operation_notice):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            label.setContentsMargins(10, 5, 10, 5)
            label.setStyleSheet(
                "background-color: palette(alternate-base); border-bottom: 1px solid palette(mid);")
            label.hide()
            layout.addWidget(label)
        font = self._connection_notice.font()
        font.setBold(True)
        self._connection_notice.setFont(font)
        self._notice_timer = QTimer(self)
        self._notice_timer.setSingleShot(True)
        self._notice_timer.timeout.connect(self._operation_notice.hide)

    def _show_notice(self, message: str, timeout: int) -> None:
        self._operation_notice.setText(message)
        self._operation_notice.show()
        self._notice_timer.start(timeout)

    def _setup_tray_icon(self) -> None:
        """创建系统托盘图标，关闭主窗口时最小化到托盘"""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            logger.warning("系统不支持托盘图标")
            return

        tray_icon = self.windowIcon()
        if tray_icon.isNull():
            tray_icon = action_icon("app")
        if not tray_icon.availableSizes():
            raster = QIcon()
            for size in (16, 24, 32, 48, 64):
                pm = tray_icon.pixmap(size, size)
                if not pm.isNull():
                    raster.addPixmap(pm)
            if not raster.isNull():
                tray_icon = raster
        tray = QSystemTrayIcon(tray_icon, self)
        tray.setToolTip(self.tr("插件管理器 - 右键打开菜单"))

        menu = QMenu(self)
        act_show = menu.addAction(self.tr("显示主窗口"))
        set_action_icon(act_show, "window")
        act_show.triggered.connect(self.show_and_raise)
        menu.addSeparator()
        act_quit = menu.addAction(self.tr("退出"))
        set_action_icon(act_quit, "quit")
        act_quit.triggered.connect(self._really_quit)
        tray.setContextMenu(menu)

        tray.activated.connect(self._on_tray_activated)
        tray.show()
        self._tray_icon = tray
        self._tray_menu = menu
        self._tray_act_show = act_show
        self._tray_act_quit = act_quit

    def retranslateUi(self) -> None:
        """语言切换时重新应用所有翻译"""
        self.setWindowTitle(self.tr("插件管理器"))
        self._menu_plugins.setTitle(self.tr("插件"))
        self._act_plugin_market.setText(self.tr("插件市场..."))
        self._act_import_zip.setText(self.tr("从 ZIP 导入插件…"))
        self._act_export_plugin_data.setText(self.tr("导出插件数据…"))
        self._act_import_plugin_data.setText(self.tr("导入插件数据…"))
        self._act_auto_update.setText(self.tr("自动更新插件"))
        self._act_restart.setText(self.tr("重启插件管理器"))
        self._menu_settings.setTitle(self.tr("设置"))
        self._act_basic_settings.setText(self.tr("基础设置..."))
        self._act_plugin_environment.setText(self.tr("插件依赖环境..."))
        self._act_control_auth.setText(self.tr("控制授权..."))
        self._act_plugin_list.setText(self.tr("插件列表"))
        self._debug_act.setText(
            self.tr("调试已启动") if self._debug_active else self.tr("启动调试"))
        self._menu_help.setTitle(self.tr("帮助"))
        self._act_dev_guide.setText(self.tr("插件开发指南"))
        self._act_about.setText(self.tr("关于"))
        self._menu_tools.setTitle(self.tr("工具"))
        self._act_log_viewer.setText(self.tr("查看日志"))
        self._act_clear_logs.setText(self.tr("清理全部日志..."))
        self._act_clear_logs.setToolTip(
            self.tr("清空日志目录下的所有日志文件内容"))
        self._market_btn.setText(self.tr("插件市场"))
        self._empty_market_btn.setText(self.tr("打开插件市场"))
        self._plugin_details_btn.setText(self.tr("查看详情"))
        self._refresh_btn.setAccessibleName(self.tr("刷新插件列表"))
        self._refresh_btn.setToolTip(self.tr("刷新插件列表"))
        self._title_label.setText(self.tr("插件列表"))
        self._list.setAccessibleName(self._title_label.text())
        if self._tray_icon is not None:
            self._tray_icon.setToolTip(self.tr("插件管理器 - 右键打开菜单"))
            self._tray_act_show.setText(self.tr("显示主窗口"))
            self._tray_act_quit.setText(self.tr("退出"))
        # 插件显示名随语言变化：先刷新标签页/独立窗口/已打开对话框里的
        # 显示名，再重建列表（列表会用新显示名重新填充）。
        self._refresh_plugin_display_names()
        self._poll_connection_status()
        try:
            self._refresh_plugin_list()
        except (AttributeError, RuntimeError):
            pass

    def changeEvent(self, event):
        if (event.type() == QEvent.Type.LanguageChange
                and hasattr(self, "_menu_plugins")):
            self.retranslateUi()
        super().changeEvent(event)

    def _open_plugin_market(self) -> None:
        if self._defer_for_auto_update(self._open_plugin_market):
            return
        dialog = PluginMarketDialog("", self, settings=self._settings_mgr)
        dialog.restart_requested.connect(self.restart_plugin_manager)
        self._market_dialog = dialog
        try:
            dialog.exec()
        finally:
            self._market_dialog = None
            dialog.deleteLater()

    def activate_installed_package(self, package: Path) -> str:
        new_plugins = []

        def prepare(plugin: BasePlugin) -> None:
            self._watch_plugin_lifecycle(plugin)
            new_plugins.append(plugin)
            state = self._effective_state(plugin.name)
            if not state.show_window or state.window_mode == WindowMode.CLOSED:
                self._closed_plugins.add(plugin.name)

        result = self._manager.load_installed_package(package, prepare)
        for plugin in new_plugins:
            if plugin.name in self._closed_plugins:
                plugin.close_widget()
        self._refresh_plugin_list()
        return result

    def _import_plugin_zip(self) -> None:
        if self._installation_in_progress() or self._defer_for_auto_update(self._import_plugin_zip):
            return
        title = self.tr("从 ZIP 导入插件…")
        filename, _ = QFileDialog.getOpenFileName(
            self, title, "", self.tr("ZIP 压缩包 (*.zip)"))
        if not filename:
            return

        archive = Path(filename)
        installed_package: Path | None = None

        def install(*, output_callback: Callable[[str], None]) -> None:
            nonlocal installed_package
            output_callback(f"{archive.name}\n")

            def prepare(package: Path, module_name: str) -> None:
                prepare_plugin_dependencies(package, module_name, output_callback)

            with requests.Session() as session:
                downloader = PluginDownloader(session, lambda: False, lambda *_: None)
                installed_package = downloader.import_zip(
                    archive, get_executable_dir() / "user_plugins", get_all_plugin_dirs(),
                    before_publish=prepare,
                )

        progress = self._start_installation(title, install, ())
        if progress is None:
            return

        def finish(error: str | None) -> None:
            if error or installed_package is None:
                return
            result = self.activate_installed_package(installed_package)
            if result == "loaded":
                progress.set_result(self.tr("导入完成，插件已加入列表。"))
            elif result == "restart":
                progress.set_result(self.tr("导入完成，重启插件管理器后生效。"))
            else:
                progress.set_result(self.tr("插件已安装，但加载失败。请查看插件列表中的详情或日志。"))

        progress.installation_finished.connect(finish)
        progress.start()

    def _start_data_transfer(self, title: str, status: str, archive: Path,
                             operation, done_message: str) -> None:
        progress = TaskProgressDialog(title, status, self)
        app = QApplication.instance()
        worker = _DataTransferWorker(operation, archive, app)
        worker.output.connect(progress.append_output, Qt.ConnectionType.QueuedConnection)
        app.aboutToQuit.connect(worker.wait)
        progress.set_task_running(True)
        progress.show()

        def finished(result: DataTransferResult | None, error: str | None) -> None:
            if error:
                progress.set_completed(
                    self.tr("数据传输失败：{error}").format(error=error), success=False)
                QMessageBox.warning(self, title, error)
            else:
                assert result is not None
                details = self.tr("成功：{ok}，失败：{failed}，跳过：{skipped}").format(
                    ok=len(result.succeeded), failed=len(result.failed),
                    skipped=len(result.skipped))
                progress.set_completed(
                    f"{done_message}\n{details}", success=not result.failed)
                if result.failed:
                    QMessageBox.warning(
                        self, title,
                        self.tr("部分插件处理失败：\n{details}").format(
                            details="\n".join(
                                f"{name}: {message}"
                                for name, message in result.failed.items())))
            try:
                app.aboutToQuit.disconnect(worker.wait)
            except (RuntimeError, TypeError):
                # The application may already be shutting down; in that case
                # the connection has been removed by Qt.
                pass
            worker.deleteLater()

        worker.completed.connect(finished, Qt.ConnectionType.QueuedConnection)
        worker.start()

    def _export_plugin_data(self) -> None:
        if (self._installation_in_progress()
                or self._defer_for_auto_update(self._export_plugin_data)):
            return
        default = get_data_dir() / f"plugin-data-{datetime.now():%Y%m%d-%H%M%S}.zip"
        filename, _ = QFileDialog.getSaveFileName(
            self, self.tr("导出插件数据…"), str(default),
            self.tr("ZIP 压缩包 (*.zip)"))
        if not filename:
            return
        archive = Path(filename)
        if archive.suffix.lower() != ".zip":
            archive = archive.with_suffix(".zip")
        self._start_data_transfer(
            self.tr("导出插件数据"), self.tr("正在导出插件数据…"), archive,
            self._manager.export_plugin_data, self.tr("插件数据导出完成"))

    def _import_plugin_data(self) -> None:
        if (self._installation_in_progress()
                or self._defer_for_auto_update(self._import_plugin_data)):
            return
        filename, _ = QFileDialog.getOpenFileName(
            self, self.tr("导入插件数据…"), "",
            self.tr("ZIP 压缩包 (*.zip)"))
        if not filename:
            return
        answer = QMessageBox.question(
            self, self.tr("导入插件数据"),
            self.tr("导入会覆盖归档中包含的插件数据文件，继续吗？"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._start_data_transfer(
            self.tr("导入插件数据"), self.tr("正在导入插件数据…"), Path(filename),
            self._manager.import_plugin_data, self.tr("插件数据导入完成"))

    def _export_single_plugin_data(self, name: str) -> None:
        if (self._installation_in_progress()
                or self._defer_for_auto_update(
                    lambda: self._export_single_plugin_data(name))):
            return
        default = get_data_dir() / f"{name}-data-{datetime.now():%Y%m%d-%H%M%S}.zip"
        filename, _ = QFileDialog.getSaveFileName(
            self, self.tr("导出插件数据…"), str(default),
            self.tr("ZIP 压缩包 (*.zip)"))
        if not filename:
            return
        archive = Path(filename)
        if archive.suffix.lower() != ".zip":
            archive = archive.with_suffix(".zip")
        self._start_data_transfer(
            self.tr("导出插件数据"), self.tr("正在导出插件数据…"), archive,
            lambda output, progress=None: self._manager.export_single_plugin_data(
                name, output, progress=progress),
            self.tr("插件数据导出完成"))

    def _import_single_plugin_data(self, name: str) -> None:
        if (self._installation_in_progress()
                or self._defer_for_auto_update(
                    lambda: self._import_single_plugin_data(name))):
            return
        filename, _ = QFileDialog.getOpenFileName(
            self, self.tr("导入插件数据…"), "",
            self.tr("ZIP 压缩包 (*.zip)"))
        if not filename:
            return
        answer = QMessageBox.question(
            self, self.tr("导入插件数据"),
            self.tr("导入会覆盖归档中包含的插件数据文件，继续吗？"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._start_data_transfer(
            self.tr("导入插件数据"), self.tr("正在导入插件数据…"), Path(filename),
            lambda source, progress=None: self._manager.import_single_plugin_data(
                name, source, progress=progress),
            self.tr("插件数据导入完成"))

    def _watch_plugin_lifecycle(self, plugin: BasePlugin) -> None:
        plugin.ready.connect(self._on_plugin_ready, Qt.ConnectionType.QueuedConnection)
        plugin.stopped.connect(self._on_plugin_stopped, Qt.ConnectionType.QueuedConnection)

    @Slot()
    def show_and_raise(self) -> None:
        """显示主窗口并置顶"""
        if self.isMinimized():
            self.showNormal()
        elif not self.isVisible():
            self.show()
        self.raise_()
        self.activateWindow()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        """托盘图标被双击时恢复窗口"""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_and_raise()

    @Slot(bool)
    def _set_auto_update(self, enabled: bool) -> None:
        try:
            self._settings_mgr.set_auto_update_plugins(enabled)
        except OSError as exc:
            self._act_auto_update.setChecked(self._settings_mgr.settings.auto_update_plugins)
            QMessageBox.warning(self, self.tr("插件管理器"),
                                self.tr("保存插件设置失败：\n{err}").format(err=exc))
            return
        if enabled:
            self._auto_update_timer.start(0)
        else:
            self._auto_update_timer.stop()
            if self._auto_update_task is not None:
                self._auto_update_task.requestInterruption()

    @Slot()
    def _start_auto_update(self) -> None:
        if not self._settings_mgr.settings.auto_update_plugins or self._auto_update_task is not None:
            return
        if (QApplication.activeModalWidget() is not None
                or getattr(self, "_market_dialog", None) is not None
                or self._installation_in_progress()):
            self._auto_update_timer.start(30_000)
            return
        task = PluginAutoUpdateTask(self)
        self._auto_update_task = task
        task.finished.connect(self._auto_update_finished)
        task.start()

    @Slot()
    def _auto_update_finished(self) -> None:
        task = self._auto_update_task
        if task is None:
            return
        self._auto_update_task = None
        if task.updated:
            message = self.tr("已自动更新 {count} 个插件。重启插件管理器后生效。").format(
                count=len(task.updated))
            self._show_notice(message, 15_000)
            if self._tray_icon is not None and not self.isVisible():
                self._tray_icon.showMessage(self.tr("插件管理器"), message)
        task.deleteLater()
        after_update, self._after_auto_update = self._after_auto_update, None
        if self._settings_mgr.settings.auto_update_plugins:
            self._auto_update_timer.start(30_000 if after_update else 24 * 60 * 60 * 1000)
        if after_update is not None:
            QTimer.singleShot(0, after_update)

    def _defer_for_auto_update(self, action: Callable[[], object]) -> bool:
        task = self._auto_update_task
        if task is None:
            return False
        self._after_auto_update = action
        task.requestInterruption()
        self._show_notice(self.tr("正在等待自动更新结束…"), 15_000)
        return True

    @Slot()
    def _stop_auto_update(self) -> None:
        self._auto_update_timer.stop()
        task, self._auto_update_task = self._auto_update_task, None
        self._after_auto_update = None
        if task is not None:
            task.requestInterruption()
            task.wait()
            task.deleteLater()

    @Slot(result=bool)
    def restart_plugin_manager(self) -> bool:
        """优雅停止当前管理器并在进程退出后启动接替进程。"""
        from . import restart

        if self._installation_in_progress():
            return False
        if self._defer_for_auto_update(self.restart_plugin_manager):
            return False
        handoff = None
        try:
            visible = self.isVisible() and not self.isMinimized()
            active_tab = self._tab_widget.tab_key(self._tab_widget.currentIndex()) if visible else None
            handoff = restart.prepare_restart(restart.RestartView(visible, active_tab))
            self._save_window_size()
            self._state_mgr.save()
            self._manager.stop()
            handoff.commit()
            QApplication.instance().quit()  # type: ignore
            return True
        except Exception as exc:
            if handoff is not None:
                restart.cancel_restart(handoff)
            QMessageBox.warning(
                self, self.tr("插件管理器"),
                self.tr("重启插件管理器失败：{error}").format(error=str(exc)))
            return False

    def _really_quit(self) -> None:
        """真正退出程序（从托盘菜单触发）"""
        if self._installation_in_progress():
            return
        if self._defer_for_auto_update(self._really_quit):
            return
        market = getattr(self, "_market_dialog", None)
        if market is not None and market._task is not None:
            if not getattr(self, "_market_quit_pending", False):
                self._market_quit_pending = True
                market.finished.connect(self._finish_market_quit)
                market.reject()
            return
        if self._tray_icon is not None:
            self._tray_icon.hide()
        self._save_window_size()
        self._state_mgr.save()
        self._manager.stop()
        QApplication.instance().quit()  # type: ignore

    def _finish_market_quit(self, _result: int) -> None:
        self._market_quit_pending = False
        # 先退出市场的嵌套事件循环，再退出应用的主事件循环。
        QTimer.singleShot(0, self._really_quit)

    def _open_global_settings(self) -> None:
        """打开全局设置（目前显示控制授权对话框）"""
        self._open_control_auth_dialog()

    def _open_dev_guide(self) -> None:
        """用 Qt 控件打开插件开发指南文档。

        复用 :class:`_PluginReadmeDialog`，因此同样支持深浅色自适应，
        以及 README 内本地链接的分流（.md/.txt 用对话框，其他用默认应用）。
        """
        from .app_paths import get_executable_dir

        # 获取 plugin-dev-tutorial.md 的路径
        guide_path = get_executable_dir() / "plugin-dev-tutorial.md"

        if not guide_path.exists():
            QMessageBox.warning(
                self,
                self.tr("插件开发指南"),
                self.tr("未找到插件开发指南文档：\n{path}").format(path=str(guide_path)),
            )
            return

        # 读取文档内容
        try:
            content = guide_path.read_text(encoding="utf-8")
        except Exception as e:
            QMessageBox.warning(
                self,
                self.tr("插件开发指南"),
                self.tr("无法读取文档：\n{error}").format(error=str(e)),
            )
            return

        dlg = _PluginReadmeDialog(
            "plugin-dev-tutorial", content, parent=self,
            base_dir=guide_path.parent,
            title=self.tr("插件开发指南"),
        )
        dlg.resize(900, 700)
        dlg.exec()

    def _open_about(self) -> None:
        version = self.tr("版本 {version}").format(version=APP_VERSION)
        QMessageBox.about(self, self.tr("关于插件管理器"), f"元扫雷（Metasweeper）\n{version}")

    def _connect_signals(self) -> None:
        self._refresh_btn.clicked.connect(self._refresh_plugin_list)
        self._list.itemClicked.connect(self._on_list_clicked)
        self._list.itemDoubleClicked.connect(self._on_list_double_clicked)
        # QListWidget emits itemActivated for the platform's keyboard
        # activation gesture (Enter/Return).  Relying only on QShortcut here
        # is timing-sensitive with Qt 6.12 after the list regains focus.
        self._list.itemActivated.connect(self._on_list_double_clicked)
        self._list.currentItemChanged.connect(self._update_plugin_details_action)
        self._plugin_details_btn.clicked.connect(self._show_current_plugin_diagnostics)
        open_shortcut = QShortcut(self._list)
        open_shortcut.setKeys([QKeySequence(Qt.Key.Key_Return), QKeySequence(Qt.Key.Key_Enter)])
        open_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        open_shortcut.activated.connect(
            lambda: self._on_list_double_clicked(self._list.currentItem()))
        self._tab_widget.currentChanged.connect(self._sync_active_plugin_row)
        self._list.customContextMenuRequested.connect(
            self._on_list_context_menu)
        self.connection_changed.connect(self._on_conn_changed)

    def _open_basic_settings_dialog(self) -> None:
        """打开基础设置对话框"""
        dialog = BasicSettingsDialog(self._settings_mgr, self)
        dialog.settings_changed.connect(self._on_settings_changed)
        dialog.exec()

    def _open_plugin_environment_dialog(self) -> None:
        if self._defer_for_auto_update(self._open_plugin_environment_dialog):
            return
        dialog = PluginEnvironmentDialog(self._settings_mgr, self)
        dialog.settings_changed.connect(self._on_plugin_environment_changed)
        dialog.exec()

    def _on_plugin_environment_changed(self) -> None:
        self._show_notice(
            self.tr("依赖环境设置已保存；下载源用于后续手动安装，目录变更重启后生效。"),
            5000)

    def _on_settings_changed(self) -> None:
        """设置变更后的回调"""
        self._apply_log_level()
        self._show_notice(self.tr("设置已保存"), 2000)

    def _apply_log_level(self) -> None:
        """应用日志等级到日志系统"""
        from .logging_setup import set_console_log_level
        level = self._settings_mgr.file_log_level
        set_console_log_level(level)
        logger.info(f"控制台日志等级已设置为: {level}")

    def _open_log_viewer(self, initial_log: str = "main") -> None:
        """打开日志查看对话框（非模态）"""
        # 获取所有插件名称
        plugin_names = list(self._manager.plugins.keys())

        # 获取日志查看器设置
        viewer_level = self._settings_mgr.viewer_log_level
        auto_scroll = self._settings_mgr.viewer_auto_scroll
        show_source = self._settings_mgr.viewer_show_source

        # 创建或复用对话框
        if not hasattr(self, "_log_viewer_dlg") or self._log_viewer_dlg is None:
            self._log_viewer_dlg = LogViewerDialog(
                plugin_names, initial_log, viewer_level, auto_scroll, show_source, self,
                display_names=self._display_names(),
            )
        else:
            # 更新设置并切换到指定日志；show_log 在日志源未变化时也会
            # 确保 sink 存在（重开后 closeEvent 已移除 sink，等级/源都没变
            # 时 update_settings 不会重建）。
            self._log_viewer_dlg.update_display_names(self._display_names())
            self._log_viewer_dlg.update_settings(
                viewer_level, auto_scroll, show_source)
            self._log_viewer_dlg.show_log(initial_log)

        self._log_viewer_dlg.show()
        self._log_viewer_dlg.raise_()
        self._log_viewer_dlg.activateWindow()

    def _clear_all_logs(self) -> None:
        """清理日志目录下的全部日志文件内容。

        日志文件被 loguru 的文件 sink 以追加模式持有，Windows 下删除会失败，
        因此截断为空即可；之后新日志继续追加写入。清理后若日志查看器已打开，
        一并清屏，避免界面仍显示已不存在的旧内容。
        """
        from .app_paths import get_log_dir
        from .logging_setup import clear_all_logs

        log_dir = get_log_dir()
        reply = QMessageBox.question(
            self,
            self.tr("清理全部日志"),
            self.tr("将清空日志目录下的所有日志文件内容：\n{path}\n\n"
                    "该操作不可撤销，确定继续吗？").replace("{path}", str(log_dir)),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        cleared, failed = clear_all_logs(log_dir)
        # 清屏要在清理成功后再做：失败时保留现场便于排查
        if cleared:
            viewer = getattr(self, "_log_viewer_dlg", None)
            if viewer is not None:
                try:
                    viewer.clear_display()
                except Exception:
                    logger.warning("清理日志后刷新日志查看器失败", exc_info=True)

        if failed:
            logger.warning(f"部分日志文件清理失败: {failed}")
            QMessageBox.warning(
                self,
                self.tr("清理全部日志"),
                self.tr("已清理 {n} 个日志文件，{failed} 个清理失败。\n"
                        "文件可能被其它程序占用。").format(
                    n=cleared, failed=len(failed)),
            )
            return

        logger.info(f"已清理 {cleared} 个日志文件: {log_dir}")
        self._show_notice(
            self.tr("已清理 {n} 个日志文件").format(n=cleared), 3000)

    def _open_control_auth_dialog(self) -> None:
        """打开控制授权配置对话框"""
        # 获取插件声明需要的控制权限
        plugin_controls: dict[str, list[type]] = {}

        for p in self._manager.plugins.values():
            if p.lifecycle == PluginLifecycle.READY:
                required = p.info.required_controls or []
                if required:
                    plugin_controls[p.name] = required

        dialog = ControlAuthorizationDialog(
            plugin_controls, self, display_names=self._display_names())
        self._control_auth_dlg = dialog
        try:
            dialog.exec()
        finally:
            self._control_auth_dlg = None
            dialog.deleteLater()

    # ── 连接状态 ────────────────────────────────────────

    def set_connected(self, ok: bool) -> None:
        self.connection_changed.emit(ok)

    def _on_conn_changed(self, ok: bool) -> None:
        if not ok:
            retries = self._manager.reconnect_count
            message = (self.tr("未连接 (重连 {n} 次)").format(n=retries)
                       if retries else self.tr("未连接到主进程"))
            self._connection_notice.setText(f"{message} · {self.tr('正在连接...')}")
        self._connection_notice.setVisible(not ok)

    def _poll_connection_status(self) -> None:
        try:
            self._on_conn_changed(self._manager.is_connected)
        except Exception:
            pass

    # ── 远程调试 ────────────────────────────────────────

    _debug_active: bool = False

    def _installation_in_progress(self) -> bool:
        for attribute in ("_install_progress", "_uninstall_progress"):
            progress = getattr(self, attribute, None)
            if progress is not None and progress._active:
                progress.show()
                progress.raise_()
                progress.activateWindow()
                return True
        return False

    def _start_installation(self, title: str, installer, args: tuple):
        if self._installation_in_progress():
            return None
        if self._auto_update_task is not None:
            self._show_notice(self.tr("正在自动更新插件…"), 5_000)
            return None
        progress = _InstallProgressDialog(title, installer, args, self)
        self._install_progress = progress
        progress.finished.connect(lambda: setattr(self, "_install_progress", None)
                                  if self._install_progress is progress else None)
        return progress

    def _start_debug(self) -> None:
        """按需启动 debugpy；安装缺失的调试库前先征求用户同意。"""
        if self._installation_in_progress():
            return
        try:
            import debugpy
        except ImportError:
            answer = QMessageBox.question(
                self,
                self.tr("安装调试依赖"),
                self.tr("调试库 debugpy 尚未安装。现在手动安装吗？"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
            progress = self._start_installation(
                self.tr("安装调试依赖"), install_debugpy, (get_data_dir(),))
            if progress is not None:
                self._debug_act.setEnabled(False)
                progress.installation_finished.connect(self._on_debug_install_finished)
                progress.start()
            return

        self._activate_debug(debugpy)

    @Slot(object)
    def _on_debug_install_finished(self, error) -> None:
        self._debug_act.setEnabled(True)
        if error:
            return
        import importlib
        importlib.invalidate_caches()
        try:
            import debugpy
        except ImportError as exc:
            self._install_progress.set_result(
                self.tr("debugpy 安装后仍无法导入：{error}。请重启插件管理器后重试。")
                .format(error=exc))
            return
        self._activate_debug(debugpy)

    def _activate_debug(self, debugpy) -> None:
        try:
            # 在当前进程中运行 adapter，避免调试器子进程依赖打包目录。
            debugpy.listen(("0.0.0.0", 5678), in_process_debug_adapter=True)
            PluginManagerWindow._debug_active = True

            self._debug_act.setText(self.tr("调试已启动"))
            self._debug_act.setEnabled(False)
            self._show_notice(
                self.tr("调试服务已在端口 5678 启动，等待 VS Code 连接。重启插件管理器可关闭调试。"),
                15_000)
            logger.info("Debug server started on port 5678")
        except Exception as e:
            QMessageBox.warning(
                self, self.tr("调试"),
                self.tr("启动调试服务失败：{error}").format(error=e))

    # ── 插件列表 ────────────────────────────────────────

    @staticmethod
    def _plugin_display_name(plugin) -> str:
        """插件面向用户的名称；无 display_name 时回退到稳定标识。"""
        info = getattr(plugin, "info", None)
        fallback = str(getattr(plugin, "name", "") or "")
        value = getattr(info, "display_name", None)
        return resolve_display_name(value, fallback)

    def _display_names(self) -> dict[str, str]:
        """``{稳定标识: 当前语言下的显示名}``，供标签页与标题刷新。"""
        return {
            name: self._plugin_display_name(plugin)
            for name, plugin in self._manager.plugins.items()
        }

    def _refresh_plugin_display_names(self) -> None:
        """语言切换后刷新已创建界面中的插件显示名（稳定标识与状态不变）。

        - 标签页标题与独立窗口标题
        - 已打开的日志查看器插件来源下拉
        - 已打开的控制授权对话框插件下拉
        """
        try:
            names = self._display_names()
        except (AttributeError, RuntimeError):
            return
        tab_widget = getattr(self, "_tab_widget", None)
        if tab_widget is not None:
            tab_widget.apply_display_names(names)
        viewer = getattr(self, "_log_viewer_dlg", None)
        if viewer is not None:
            try:
                viewer.update_display_names(names)
            except RuntimeError:  # 对话框已析构
                self._log_viewer_dlg = None
        auth_dialog = getattr(self, "_control_auth_dlg", None)
        if auth_dialog is not None:
            try:
                auth_dialog.update_display_names(names)
            except RuntimeError:
                self._control_auth_dlg = None

    def _module_display_name(self, module_name: str) -> str:
        """按模块名解析插件显示名；无对应实例时回退到模块名。"""
        loader = getattr(self._manager, "_loader", None)
        plugin_modules = getattr(loader, "_plugin_modules", None)
        if isinstance(plugin_modules, dict):
            for plugin_key, mapped in plugin_modules.items():
                if mapped == module_name:
                    plugin = self._manager.plugins.get(plugin_key)
                    if plugin is not None:
                        return self._plugin_display_name(plugin)
        return module_name

    @Slot(object)
    def _on_plugin_ready(self, plugin) -> None:
        """插件初始化完成，刷新列表显示"""
        self._refresh_plugin_list()
        self._restore_pending_restart_tab()

    def restore_restart_tab(self, name: str) -> None:
        self._pending_restart_tab = name
        self._restore_pending_restart_tab()

    def _restore_pending_restart_tab(self) -> None:
        name = self._pending_restart_tab
        if name is None:
            return
        plugin = self._manager.plugins.get(name)
        if plugin is None:
            self._pending_restart_tab = None
        elif plugin.lifecycle == PluginLifecycle.READY:
            self._pending_restart_tab = None
            self._closed_plugins.discard(name)
            self._open_tab_window(name)
            index = self._tab_widget.index_of_key(name)
            if index >= 0:
                self._tab_widget.setCurrentIndex(index)

    @Slot(object)
    def _on_plugin_stopped(self, plugin) -> None:
        self._refresh_plugin_list()

    @Slot()
    def _sync_active_plugin_row(self) -> None:
        if hasattr(self, "_workspace"):
            self._update_workspace()
        delegate = self._list.itemDelegate()
        if not isinstance(delegate, PluginListDelegate):
            return
        key = self._tab_widget.tab_key(self._tab_widget.currentIndex())
        delegate.active_plugin_key = key
        self._list.viewport().update()
        if key is not None:
            for row in range(self._list.count()):
                item = self._list.item(row)
                if item.data(Qt.ItemDataRole.UserRole) == key:
                    self._list.scrollToItem(item)
                    break

    def _update_workspace(self) -> None:
        if self._tab_widget.count():
            self._workspace.setCurrentWidget(self._tab_widget)
            return
        has_plugins = bool(self._list.count())
        self._empty_title.setText(
            self.tr("未打开插件窗口") if has_plugins else self.tr("暂无插件"))
        self._empty_hint.setText(
            self.tr("双击左侧的就绪插件，或选中后按 Enter。") if has_plugins
            else self.tr("从插件市场查找并安装插件。"))
        self._empty_market_btn.setVisible(not has_plugins)
        self._workspace.setCurrentWidget(self._empty_workspace)

    def _refresh_plugin_list(self) -> None:
        """刷新插件列表和标签页"""
        t = self._tab_widget
        lst = self._list
        active_key = t.tab_key(t.currentIndex())
        docked_keys = {t.tab_key(index) for index in range(t.count())}
        tab_signals = QSignalBlocker(t)
        t.setUpdatesEnabled(False)
        lst.setUpdatesEnabled(False)

        # 保存当前选中项
        current_item = lst.currentItem()
        current_role = Qt.ItemDataRole.UserRole
        current_key = current_item.data(current_role) if current_item else None
        if current_item and current_key is None:
            current_role += 1
            current_key = current_item.data(current_role)

        lst.clear()
        while t.count() > 0:
            t.removeTab(0)

        # 需要弹出的 detached 插件（延迟到 updatesEnabled 之后）
        _pending_detach: list[str] = []

        for name, p in self._manager.plugins.items():
            if name in getattr(self, "_uninstalled_plugin_names", ()):
                continue
            display_name = self._plugin_display_name(p)
            li = QListWidgetItem(display_name)
            li.setData(Qt.ItemDataRole.UserRole, name)
            li.setIcon(p.plugin_icon)

            lc = p.lifecycle
            info = getattr(p, "info", None)
            version = getattr(info, "version", "")
            description = (getattr(info, "description", "") or "").strip()
            row_status = self.tr("未启动")
            tone = "neutral"
            if lc == PluginLifecycle.INITIALIZING:
                row_status, tone = self.tr("初始化中"), "warning"
                li.setForeground(QColor("#f57c00"))
                li.setText(self.tr("{name}（初始化中...）").format(
                    name=display_name))
            elif lc == PluginLifecycle.SHUTTING_DOWN:
                row_status, tone = self.tr("停止中"), "warning"
                li.setForeground(QColor("#c62828"))
                li.setText(self.tr("{name}（关闭中...）").format(
                    name=display_name))
            elif not p.is_enabled:
                row_status = self.tr("已禁用")
                li.setForeground(Qt.GlobalColor.gray)
            elif lc == PluginLifecycle.READY:
                row_status, tone = self.tr("已就绪"), "ready"
            elif lc == PluginLifecycle.STOPPED:
                row_status = self.tr("已停止")

            get_status = getattr(self._manager, "get_plugin_dependency_status", None)
            dependency = get_status(name) if callable(get_status) else None
            tooltip_hint = ""
            if dependency is not None:
                li.setData(Qt.ItemDataRole.UserRole + 1, dependency.module_name)
                issues = {
                    "missing": (self.tr("缺少依赖"), self.tr("（缺少依赖）")),
                    "conflict": (self.tr("依赖版本冲突"), self.tr("（依赖版本冲突）")),
                    "unknown": (self.tr("依赖待检查"), self.tr("（依赖待检查）")),
                }
                if dependency.status in issues:
                    detail, suffix = issues[dependency.status]
                    li.setText(li.text() + suffix)
                    li.setForeground(QColor("#c62828"))
                    li.setData(_DIAGNOSTIC_ROLE, "dependency")
                    tooltip_hint = self.tr("查看依赖详情")
                    if lc not in (PluginLifecycle.INITIALIZING, PluginLifecycle.SHUTTING_DOWN):
                        row_status, tone = detail, "warning"
            init_error = getattr(p, "initialization_error", None)
            if isinstance(init_error, str) and init_error:
                row_status, tone = self.tr("初始化失败"), "error"
                li.setText(self.tr("{name}（初始化失败）").format(name=display_name))
                li.setData(_DIAGNOSTIC_ROLE, "initialization")
                tooltip_hint = self.tr("查看详情")
                li.setForeground(QColor("#c62828"))

            li.setToolTip("\n".join(filter(None, (description, tooltip_hint))))
            version_label = str(version) if version else ""
            if version_label and version_label[0].isdigit():
                version_label = f"v{version_label}"
            set_plugin_row(li, display_name, row_status, tone, version_label)
            lst.addItem(li)

            # 只有就绪状态才创建窗口（INITIALIZING/STOPPED 不创建）
            if p.lifecycle == PluginLifecycle.READY and p.widget and name not in t._detached_windows and name not in self._closed_plugins:
                st = self._effective_state(name)
                if (st.window_mode == WindowMode.DETACHED
                        and name not in docked_keys and name != self._pending_restart_tab):
                    t.add_detachable_tab(p.widget, display_name, icon=p.plugin_icon,
                                         key=name)
                    _pending_detach.append(name)
                else:
                    t.add_detachable_tab(p.widget, display_name, icon=p.plugin_icon,
                                         key=name)

        # 导入失败的插件没有实例，仍保留条目以展示依赖诊断。
        statuses = getattr(self._manager, "module_dependency_statuses", {})
        for module_name, dependency in statuses.items():
            if module_name in getattr(self, "_uninstalled_plugin_modules", ()):
                continue
            if dependency.import_status != "failed":
                continue
            li = QListWidgetItem(self.tr("{name}（加载失败）").format(name=module_name))
            li.setData(Qt.ItemDataRole.UserRole + 1, module_name)
            li.setData(_DIAGNOSTIC_ROLE, "dependency")
            li.setIcon(action_icon("dependency"))
            set_plugin_row(li, module_name, self.tr("加载失败"), "error")
            li.setToolTip(self.tr("查看依赖详情"))
            li.setForeground(QColor("#c62828"))
            lst.addItem(li)

        # 恢复选中项
        if current_key is not None:
            for i in range(lst.count()):
                if lst.item(i).data(current_role) == current_key:  # type: ignore
                    lst.setCurrentRow(i)
                    break

        t.setUpdatesEnabled(True)
        lst.setUpdatesEnabled(True)

        # 延迟弹出到独立窗口（已有视图，不触发重建）
        for name in _pending_detach:
            index = t.index_of_key(name)
            if index >= 0:
                t._detach_tab(index, name)

        active_index = t.index_of_key(active_key) if active_key is not None else -1
        if active_index >= 0:
            t.setCurrentIndex(active_index)
        tab_signals.unblock()
        self._sync_active_plugin_row()


    def _show_dependency_details(self, module_name: str) -> None:
        dependency = self._manager.get_module_dependency_status(module_name)
        if dependency is None:
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(
            self.tr("插件依赖") + f" — {self._module_display_name(module_name)}")
        dialog.resize(620, 380)
        layout = QVBoxLayout(dialog)

        if dependency.requirements_path is not None:
            path_label = QLabel(str(dependency.requirements_path))
            path_label.setWordWrap(True)
            layout.addWidget(path_label)

        if dependency.diagnostics:
            table = QTableWidget(len(dependency.diagnostics), 3, dialog)
            table.setHorizontalHeaderLabels([
                self.tr("依赖"), self.tr("已安装版本"), self.tr("状态")])
            table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            table.setAlternatingRowColors(True)
            table.verticalHeader().setVisible(False)
            table.horizontalHeader().setSectionResizeMode(
                0, QHeaderView.ResizeMode.Stretch)
            table.horizontalHeader().setSectionResizeMode(
                1, QHeaderView.ResizeMode.ResizeToContents)
            table.horizontalHeader().setSectionResizeMode(
                2, QHeaderView.ResizeMode.ResizeToContents)

            status_labels = {
                "satisfied": self.tr("已安装"),
                "missing": self.tr("未安装"),
                "conflict": self.tr("版本不符"),
                "unknown": self.tr("无法确认"),
                "skipped": self.tr("不适用"),
            }
            for row, item in enumerate(dependency.diagnostics):
                requirement_cell = QTableWidgetItem(item.requirement)
                if item.detail:
                    requirement_cell.setToolTip(item.detail)
                table.setItem(row, 0, requirement_cell)
                table.setItem(row, 1, QTableWidgetItem(
                    item.installed_version or self.tr("—")))
                status_cell = QTableWidgetItem(
                    status_labels.get(item.status, item.status))
                table.setItem(row, 2, status_cell)
            layout.addWidget(table, 1)
        else:
            empty = QLabel(self.tr("此插件没有额外依赖。"))
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setMinimumHeight(120)
            layout.addWidget(empty, 1)

        if dependency.import_error:
            error = QLabel(self.tr("插件加载失败：{error}").format(
                error=dependency.import_error))
            error.setWordWrap(True)
            layout.addWidget(error)

        requirements_path = dependency.requirements_path
        has_installable_dependencies = (
            requirements_path is not None
            and requirements_path.is_file()
            and dependency.status in {"missing", "conflict", "unknown"}
        )
        if has_installable_dependencies:
            install_button = QPushButton(self.tr("手动安装此插件依赖"))
            install_button.clicked.connect(
                lambda: self._install_plugin_requirements(
                    module_name, requirements_path, dialog, install_button))
            layout.addWidget(install_button)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.accept)
        layout.addWidget(buttons)
        dialog.exec()

    def _install_plugin_requirements(
            self, module_name: str, requirements_path: Path,
            dialog: QDialog, button: QPushButton) -> None:
        progress = self._start_installation(
            self.tr("安装插件依赖"), install_plugin_requirements,
            (get_data_dir(), requirements_path))
        if progress is None:
            return
        progress.installation_finished.connect(
            lambda error: progress.set_result(
                self.tr("{name} 的依赖已安装。重启插件管理器后重新加载插件。")
                .format(name=self._module_display_name(module_name))) if not error else None)
        dialog.accept()
        progress.start()

    def _on_list_context_menu(self, pos) -> None:
        """右键菜单"""
        item = self._list.itemAt(pos)
        if not item:
            return

        name = item.data(Qt.ItemDataRole.UserRole)
        module_name = item.data(Qt.ItemDataRole.UserRole + 1)
        plugin = self._manager.plugins.get(name)
        if not plugin and not module_name:
            return

        menu = QMenu(self)
        get_status = getattr(self._manager, "get_module_dependency_status", None)
        dependency = get_status(module_name) if module_name and callable(get_status) else None
        package = dependency.module_path.parent if (
            dependency is not None and dependency.module_path.name == "__init__.py") else None
        if plugin:
            self._add_plugin_context_actions(menu, name, plugin, module_name)
        else:
            action = menu.addAction(self.tr("查看依赖详情"))
            set_action_icon(action, "dependency")
            action.triggered.connect(lambda: self._show_dependency_details(module_name))
        if package is not None and is_managed_plugin(package):
            menu.addSeparator()
            uninstall = menu.addAction(self.tr("卸载插件…"))
            set_action_icon(uninstall, "clear")
            uninstall.triggered.connect(
                lambda: self.uninstall_market_plugin(package, self._module_display_name(module_name)))
        menu.exec(self._list.viewport().mapToGlobal(pos))

    def _add_plugin_context_actions(
        self, menu: QMenu, name: str, plugin: BasePlugin, module_name: str | None,
    ) -> None:
        t = self._tab_widget
        lc = plugin.lifecycle

        # 插件窗口
        has_tab = t.index_of_key(name) >= 0
        has_detached = name in t._detached_windows
        has_closed = name in self._closed_plugins

        act_open = menu.addAction(self.tr("打开窗口"))
        act_close = menu.addAction(self.tr("关闭窗口"))
        set_action_icon(act_open, "window")
        set_action_icon(act_close, "window-close")
        can_open = lc == PluginLifecycle.READY and (
            has_closed or (not has_tab and plugin.widget is not None))
        act_open.setEnabled(can_open)
        act_close.setEnabled(
            lc == PluginLifecycle.READY and (has_tab or has_detached))
        act_open.triggered.connect(lambda: self._open_plugin_window(name))
        act_close.triggered.connect(lambda: self._close_plugin_window(name))

        act_settings = menu.addAction(self.tr("设置..."))
        set_action_icon(act_settings, "settings")
        act_settings.triggered.connect(lambda: self._open_plugin_settings(name))

        menu.addSeparator()

        can_control = lc in (PluginLifecycle.NEW, PluginLifecycle.READY, PluginLifecycle.STOPPED)
        act_enable = menu.addAction(self.tr("启用"))
        act_disable = menu.addAction(self.tr("禁用"))
        set_action_icon(act_enable, "enable")
        set_action_icon(act_disable, "disable")
        act_enable.setEnabled(can_control and not plugin.is_enabled)
        act_disable.setEnabled(lc == PluginLifecycle.READY and plugin.is_enabled)
        act_enable.triggered.connect(lambda: self._toggle_plugin(name, True))
        act_disable.triggered.connect(lambda: self._toggle_plugin(name, False))

        menu.addSeparator()

        # 插件信息与诊断
        act_detail = menu.addAction(self.tr("插件详情"))
        act_readme = menu.addAction(self.tr("查看 README"))
        set_action_icon(act_detail, "info")
        set_action_icon(act_readme, "guide")
        act_detail.triggered.connect(lambda: self._open_plugin_info(name))
        act_readme.triggered.connect(lambda: self._open_plugin_readme(name))

        if module_name:
            act_dependency = menu.addAction(self.tr("查看依赖详情"))
            set_action_icon(act_dependency, "dependency")
            act_dependency.triggered.connect(
                lambda: self._show_dependency_details(module_name))

        act_log = menu.addAction(self.tr("打开日志"))
        set_action_icon(act_log, "log")
        act_log.triggered.connect(lambda: self._open_plugin_log(name))

        required_controls = plugin.info.required_controls or []
        if lc == PluginLifecycle.READY and required_controls:
            menu.addSeparator()
            act_control_auth = menu.addAction(self.tr("一键授权控制权限"))
            set_action_icon(act_control_auth, "authorize")
            act_control_auth.triggered.connect(
                lambda: self._authorize_plugin_controls(name))

        menu.addSeparator()
        act_export_data = menu.addAction(self.tr("导出插件数据…"))
        act_import_data = menu.addAction(self.tr("导入插件数据…"))
        set_action_icon(act_export_data, "upload")
        set_action_icon(act_import_data, "import")
        act_export_data.triggered.connect(
            lambda: self._export_single_plugin_data(name))
        act_import_data.triggered.connect(
            lambda: self._import_single_plugin_data(name))

    def uninstall_market_plugin(self, package: Path, display_name: str,
                                dialog: QDialog | None = None) -> bool:
        parent = dialog if dialog is not None else self
        if self._installation_in_progress():
            return False
        if self._defer_for_auto_update(
                lambda: self.uninstall_market_plugin(package, display_name, dialog)):
            return False
        data_dir = get_data_dir()
        try:
            plan = plan_removal(package, data_dir)
            extended = (plan_removal(package, data_dir, include_unrecorded=True)
                        if plan.kept else plan)
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(parent, self.tr("无法卸载插件"), str(exc))
            return False

        names = []
        for name, plugin in self._manager.plugins.items():
            status = self._manager.get_plugin_dependency_status(name)
            if (status is not None and status.module_path.name == "__init__.py"
                    and status.module_path.parent.resolve() == plan.package):
                names.append((name, plugin))
        message = [self.tr("卸载 {name}？").format(name=display_name), str(plan.package)]
        if names:
            message.append(self.tr("此安装目录包含：{names}").format(
                names="、".join(self._plugin_display_name(plugin) for _, plugin in names)))
        if plan.packages:
            message.append(self.tr("同时清理独享依赖：{packages}").format(
                packages="、".join(f"{name} {version}" for name, version in plan.packages)))
        extra = sorted(set(extended.packages) - set(plan.packages))
        if extra:
            message.append(self.tr("勾选后也会清理这组独享依赖，其中有包缺少安装归属记录：{packages}")
                           .format(packages="、".join(f"{name} {version}" for name, version in extra)))
        kept = extended.kept if extra else plan.kept
        if kept:
            message.append(self.tr("共享或无法确认归属的依赖将保留：{packages}").format(
                packages="、".join(kept)))
        if plan.note:
            message.append(self.tr(plan.note))
        message.append(self.tr("保留插件配置、历史记录和存档。"))
        confirm = QMessageBox(parent)
        confirm.setWindowTitle(self.tr("卸载插件"))
        confirm.setIcon(QMessageBox.Icon.Question)
        confirm.setTextFormat(Qt.TextFormat.PlainText)
        confirm.setText("\n\n".join(message))
        cleanup_legacy = None
        if extra:
            cleanup_legacy = QCheckBox(self.tr("同时清理这组独享依赖"), confirm)
            confirm.setCheckBox(cleanup_legacy)
        proceed = confirm.addButton(self.tr("卸载"), QMessageBox.ButtonRole.DestructiveRole)
        cancel = confirm.addButton(QMessageBox.StandardButton.Cancel)
        confirm.setDefaultButton(cancel)
        confirm.exec()
        if confirm.clickedButton() is not proceed:
            return False
        if cleanup_legacy is not None and cleanup_legacy.isChecked():
            plan = extended

        stopped = []
        try:
            for name, plugin in names:
                was_enabled = plugin.is_enabled
                stopped.append((name, plugin, was_enabled))
                self._remove_plugin_window(name)
                self._manager.disable_plugin(name)
                if plugin.lifecycle != PluginLifecycle.STOPPED:
                    raise RuntimeError(self.tr("插件仍在停止，请稍后重试。"))
            progress = TaskProgressDialog(
                self.tr("卸载插件"), self.tr("正在卸载…"), parent)
            progress.setMinimumSize(460, 280)
            progress.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            progress.append_output(str(plan.package) + "\n")
            if plan.packages:
                progress.append_output(self.tr("同时清理独享依赖：{packages}").format(
                    packages="、".join(f"{name} {version}" for name, version in plan.packages)) + "\n")
            progress.set_task_running(True)
            self._uninstall_progress = progress
            progress.task_finished.connect(self._on_uninstall_progress_finished)
            progress.show()
            progress.raise_()
            progress_callback = lambda completed, total: progress.task_progress.emit(completed, total)
            thread, _future, _report = run_removal_in_thread(
                plan, data_dir,
                progress_callback=progress_callback,
                finished_callback=lambda error: progress.task_finished.emit(
                    ("error", error) if error else ("success", None)),
            )
            self._removed_plugin_names = names
            self._removed_plugins_for_rollback = stopped
            self._removed_plugin_package_name = plan.package.name
            thread.start()
            return False
        except (OSError, ValueError, RuntimeError) as exc:
            for name, plugin, was_enabled in stopped:
                if was_enabled and plugin.lifecycle == PluginLifecycle.STOPPED:
                    self._manager.enable_plugin(name)
            self._refresh_plugin_list()
            if isinstance(exc, PermissionError):
                answer = QMessageBox.question(
                    parent, self.tr("重启后卸载"),
                    self.tr("文件可能正在使用，已恢复原有文件。"
                            "要现在重启插件管理器并在加载插件前执行同一卸载计划吗？"),
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No)
                if answer == QMessageBox.StandardButton.Yes:
                    try:
                        queue_removal(plan, data_dir)
                    except (OSError, ValueError, RuntimeError) as queue_error:
                        QMessageBox.warning(parent, self.tr("无法安排卸载"), str(queue_error))
                    else:
                        self.restart_plugin_manager()
                    return False
            QMessageBox.warning(parent, self.tr("卸载失败"), str(exc))
            return False

    @Slot(object)
    def _on_uninstall_progress_finished(self, result: tuple[str, BaseException | None]) -> None:
        progress = self._uninstall_progress
        error = result[1] if isinstance(result, tuple) else None
        self._uninstall_progress = None
        if error is None:
            self._uninstalled_plugin_names = getattr(self, "_uninstalled_plugin_names", set())
            self._uninstalled_plugin_names.update(name for name, _ in self._removed_plugin_names)
            self._uninstalled_plugin_modules = getattr(self, "_uninstalled_plugin_modules", set())
            self._uninstalled_plugin_modules.add(self._removed_plugin_package_name)
            self._refresh_plugin_list()
            if progress is not None:
                message = self.tr("插件已卸载。请重启插件管理器以刷新运行环境。")
                progress.append_output(message + "\n")
                progress.set_completed(message)
                if isinstance(progress.parent(), PluginMarketDialog):
                    progress.parent().show_uninstall_complete()
            else:
                QMessageBox.information(
                    self, self.tr("卸载完成"),
                    self.tr("插件已卸载。请重启插件管理器以刷新运行环境。"))
            return
        for name, plugin, was_enabled in getattr(self, "_removed_plugins_for_rollback", ()):
            if was_enabled and plugin.lifecycle == PluginLifecycle.STOPPED:
                self._manager.enable_plugin(name)
        self._refresh_plugin_list()
        if progress is not None:
            progress.append_output(str(error) + "\n")
            progress.set_completed(
                self.tr("卸载失败：{error}").format(error=error), success=False)
        else:
            QMessageBox.warning(self, self.tr("卸载失败"), str(error))

    def _authorize_plugin_controls(self, name: str) -> None:
        """一键授权：将插件声明的所有控制权限授权给它"""
        plugin = self._manager.plugins.get(name)
        if not plugin or plugin.lifecycle != PluginLifecycle.READY:
            return

        required = plugin.info.required_controls or []
        if not required:
            return

        auth_manager = ControlAuthorizationManager.instance()
        for cmd_type in required:
            auth_manager.authorize(cmd_type, name)
        auth_manager.save()

        self._show_notice(
            self.tr("已授权 {n} 个控制命令给插件 {name}").format(
                n=len(required), name=self._plugin_display_name(plugin)
            ),
            3000,
        )

    def _toggle_plugin(self, name: str, enable: bool) -> None:
        """切换插件启用状态"""
        if enable:
            self._manager.enable_plugin(name)
        else:
            # 禁用时先移除窗口显示，再由 shutdown 销毁视图并停止后台。
            self._remove_plugin_window(name)
            self._manager.disable_plugin(name)
        self._sync_state(name, enabled=enable)
        self._state_mgr.save()
        self._refresh_plugin_list()

    def _open_plugin_window(self, name: str) -> None:
        """打开/恢复插件窗口；关闭后由插件重建视图，后台继续运行。"""
        plugin = self._manager.plugins.get(name)
        if not plugin or plugin.lifecycle != PluginLifecycle.READY:
            return
        widget = plugin.ensure_widget()
        if widget is None:
            return

        t = self._tab_widget

        # 如果已弹出为独立窗口，激活它
        if name in t._detached_windows:
            w = t._detached_windows[name]
            w.show()
            w.activateWindow()
            return

        # 如果已有标签页，切换过去
        index = t.index_of_key(name)
        if index >= 0:
            t.setCurrentIndex(index)
            return

        # 从关闭列表中移除并重新打开；show_window 只影响启动，不在此回写。
        # 手动打开窗口属于当前会话的视图状态，绝不更改启动开关或启动配置。
        self._closed_plugins.discard(name)
        st = self._effective_state(name)
        if st.window_mode == WindowMode.DETACHED:
            self._open_detached_window(name)
        else:
            index = t.add_detachable_tab(
                widget, self._plugin_display_name(plugin),
                icon=plugin.plugin_icon, key=name)
            t.setCurrentIndex(index)

    def _remove_plugin_window(self, name: str) -> None:
        """从 Tab / 独立窗口容器移除视图，并真正析构 widget 实例。

        关闭 Tab、关闭独立窗口、禁用插件等运行期关闭路径都走到这里；
        ``plugin.close_widget()`` 会置空实例缓存并 deleteLater，之后再次打开
        由 ``ensure_widget()`` 重新 ``_create_widget()``，不会复用已析构的
        C++ 对象。启动期隐藏路径由 ``_apply_saved_states`` 直接 close_widget
        （那时视图尚未挂入容器）。本函数只负责实例生命周期，绝不回写配置。
        """
        t = self._tab_widget
        plugin = self._manager.plugins.get(name)
        t._cleanup_detached(name)
        for i in range(t.count()):
            if t.tab_key(i) == name:
                t.removeTab(i)
                break
        if plugin is not None and plugin.widget is not None:
            # 先把 widget 从任何容器摘下，再由插件统一析构，避免野指针/重复析构。
            widget = plugin.widget
            widget.hide()
            widget.setParent(None)
            plugin.close_widget()
        self._closed_plugins.add(name)

    def _close_plugin_window(self, name: str) -> None:
        """关闭独立窗口并析构视图；插件后台继续运行，不回写启动开关。"""
        self._remove_plugin_window(name)

    def _open_plugin_log(self, name: str) -> None:
        """打开插件日志查看对话框"""
        self._open_log_viewer(initial_log=name)

    def _open_plugin_readme(self, name: str) -> None:
        """打开插件 README 查看对话框。

        调用插件的 ``get_readme_text()``（默认读取插件目录下 README.md，
        子类可重写 ``load_READMD`` 自定义来源），并以 Markdown 渲染展示。
        README 内的本地链接按文件类型分流：.md/.txt 用对话框展示，
        其他类型用系统默认应用打开。
        """
        plugin = self._manager.plugins.get(name)
        if not plugin:
            return

        try:
            text = plugin.get_readme_text()
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(
                self, self.tr("README"),
                self.tr("读取 README 失败: {err}").format(err=e))
            return

        # 以插件目录为相对路径基准，供 README 内相对链接解析
        base_dir = plugin.plugin_dir
        dlg = _PluginReadmeDialog(
            self._plugin_display_name(plugin), text, parent=self,
            base_dir=base_dir)
        dlg.exec()

    def _open_plugin_info(self, name: str) -> None:
        """打开插件详情对话框（只读展示订阅/权限信息）"""
        plugin = self._manager.plugins.get(name)
        if not plugin:
            return

        dlg = PluginInfoDialog(plugin, parent=self)
        dlg.exec()

    def _open_plugin_settings(self, name: str) -> None:
        """打开插件设置对话框（``name`` 为稳定标识，标题展示显示名）"""
        current = self._effective_state(name)
        # 获取插件的 other_info
        plugin = self._manager.plugins.get(name)
        other_info = plugin.other_info if plugin else None

        dlg = PluginSettingsDialog(
            name, current, other_info, parent=self, plugin=plugin,
            display_name=self._plugin_display_name(plugin) if plugin else name)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            new_state = dlg.result_state
            try:
                # 先应用/保存插件自定义配置；失败时不写状态，避免
                # 「状态已落盘但配置未生效」的不一致。
                if other_info:
                    dlg.apply_config()
                    plugin.save_config()  # type: ignore

                # 立即应用启用/禁用
                if current.enabled != new_state.enabled:
                    if new_state.enabled:
                        self._manager.enable_plugin(name)
                    else:
                        self._remove_plugin_window(name)
                        self._manager.disable_plugin(name)

                # show_window 仅决定下次启动是否自动显示窗口。
                # 在此勾选/取消勾选都不隐藏、关闭或重建任何当前窗口实例；
                # 窗口模式变化同样只作为启动偏好保存，不驱动当前窗口生命周期。

                # 立即应用日志级别
                if plugin and current.log_level != new_state.log_level:
                    plugin.set_log_level(new_state.log_level)

                self._state_mgr.set(name, new_state)
                self._state_mgr.save()
            except Exception as e:  # noqa: BLE001
                logger.exception(
                    f"保存插件设置失败: {name}, error={e}")
                QMessageBox.warning(
                    self, self.tr("插件设置"),
                    self.tr("保存插件设置失败：\n{err}").format(err=e))
                return

            self._refresh_plugin_list()

    # ── 状态持久化辅助 ────────────────────────────────

    def _get_plugin_default_state(self, name: str) -> PluginState | None:
        """从插件的 PluginInfo 读取声明的默认状态"""
        p = self._manager.plugins.get(name)
        if p:
            return PluginState(
                enabled=p.info.enabled,
                show_window=p.info.show_window,
                window_mode=p.info.window_mode,
                log_level=p.info.log_level,
            )
        return None

    def _effective_state(self, name: str) -> PluginState:
        """获取插件的有效状态（JSON 覆盖 > 插件声明 > 系统默认）"""
        return self._state_mgr.get_effective(name, self._get_plugin_default_state(name))

    def _apply_saved_states(self) -> None:
        """
        启动时根据已保存的状态（或插件声明）设置：
        - 启用/禁用
        - 窗口是否显示 + 加载方式
        - 日志级别
        """
        for name, p in self._manager.plugins.items():
            st = self._effective_state(name)

            # 启用/禁用
            if not st.enabled and p.is_enabled:
                self._manager.disable_plugin(name)

            # 启动状态已由管理器在初始化前应用；show_window=False / CLOSED 时
            # 不自动显示窗口，并释放已创建的 widget 实例（不长期持有隐藏实例）。
            # 此处只读配置，不回写；之后手动打开窗口会重建新实例。
            mode = st.window_mode
            if p.is_enabled and (not st.show_window or mode == WindowMode.CLOSED):
                self._closed_plugins.add(name)
                p.close_widget()

            # 日志级别
            try:
                p.set_log_level(st.log_level)
            except Exception:
                pass

    def _sync_state(self, name: str, *, enabled: bool | None = None,
                    window_mode: WindowMode | None = None) -> None:
        """将运行时变化同步到状态管理器（不立即写盘）"""
        st = self._effective_state(name)
        changes = {}
        if enabled is not None:
            changes["enabled"] = enabled
        if window_mode is not None:
            changes["window_mode"] = window_mode
        if changes:
            ns = PluginState(**{**st.__dict__, **changes})
            self._state_mgr.set(name, ns)

    def _open_tab_window(self, name: str) -> None:
        """确保插件视图存在，并以标签页显示。"""
        plugin = self._manager.plugins.get(name)
        if plugin is None or plugin.lifecycle != PluginLifecycle.READY:
            return
        widget = plugin.ensure_widget()
        if widget is None:
            return
        t = self._tab_widget
        if name in t._detached_windows:
            t._attach_tab(name)
            return
        index = t.index_of_key(name)
        if index >= 0:
            t.setCurrentIndex(index)
            return
        t.add_detachable_tab(
            widget, self._plugin_display_name(plugin),
            icon=plugin.plugin_icon, key=name)

    def _open_detached_window(self, name: str) -> None:
        """确保插件视图存在，并以独立窗口显示。"""
        plugin = self._manager.plugins.get(name)
        if plugin is None or plugin.lifecycle != PluginLifecycle.READY:
            return
        widget = plugin.ensure_widget()
        if widget is None:
            return
        t = self._tab_widget
        if name in t._detached_windows:
            t._detached_windows[name].show()
            return
        index = t.index_of_key(name)
        if index >= 0:
            t._detach_tab(index, name)
            return
        idx = t.add_detachable_tab(
            widget, self._plugin_display_name(plugin),
            icon=plugin.plugin_icon, key=name)
        t._detach_tab(idx, name)

    def _on_list_clicked(self, item: QListWidgetItem) -> None:
        name = item.data(Qt.ItemDataRole.UserRole)
        if name is not None:
            index = self._tab_widget.index_of_key(name)
            if index >= 0:
                self._tab_widget.setCurrentIndex(index)

    def _update_plugin_details_action(self, item: QListWidgetItem | None) -> None:
        self._plugin_details_btn.setVisible(bool(item and item.data(_DIAGNOSTIC_ROLE)))

    def _show_current_plugin_diagnostics(self) -> None:
        item = self._list.currentItem()
        if item is None:
            return
        diagnostic = item.data(_DIAGNOSTIC_ROLE)
        if diagnostic == "initialization":
            plugin = self._manager.plugins.get(item.data(Qt.ItemDataRole.UserRole))
            error = getattr(plugin, "initialization_error", None)
            if error:
                QMessageBox.warning(self, self.tr("初始化失败"), error)
        elif diagnostic == "dependency":
            self._show_dependency_details(item.data(Qt.ItemDataRole.UserRole + 1))

    def _on_list_double_clicked(self, item) -> None:
        """双击列表项：打开对应插件窗口"""
        if not item:
            return
        name = item.data(Qt.ItemDataRole.UserRole)
        self._open_plugin_window(name)

    # ── 标签页弹出/嵌回 ─────────────────────────────────

    def _on_tab_detached(self, name: str) -> None:
        logger.debug(f"Tab detached: {name}")

    def _on_tab_attached(self, name: str) -> None:
        logger.debug(f"Tab attached back: {name}")

    def _on_tab_closed(self, name: str) -> None:
        logger.debug(f"Tab closed: {name}")
        # 关闭标签页只影响本次会话的视图，不回写启动偏好。
        self._remove_plugin_window(name)

    @Slot(str)
    def _on_detached_window_closed(self, name: str) -> None:
        """用户点独立窗口 X：与关闭 Tab 同样析构实例，不回写配置、不嵌回。"""
        logger.debug(f"Detached window closed: {name}")
        self._remove_plugin_window(name)

    # ── 窗口事件 ────────────────────────────────────────

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if (hasattr(self, "_window_size_timer") and self.isVisible()
                and not (self.isMaximized() or self.isMinimized() or self.isFullScreen())):
            self._window_size_timer.start()

    @Slot()
    def _save_window_size(self) -> None:
        if not self.isVisible() or not hasattr(self, "_settings_mgr"):
            return
        if self.isMaximized() or self.isMinimized() or self.isFullScreen():
            size = self.normalGeometry().size()
        else:
            size = self.size()
        if size.isEmpty():
            return
        try:
            self._settings_mgr.set_window_size(size.width(), size.height())
        except OSError as exc:
            logger.warning(f"保存插件管理器窗口大小失败: {exc}")

    def closeEvent(self, event) -> None:
        """关闭主窗口 → 最小化到系统托盘，不退出"""
        if self._installation_in_progress():
            event.ignore()
            return
        if hasattr(self, "_tray_icon") and self._tray_icon is not None and self._tray_icon.isVisible():
            self._save_window_size()
            event.ignore()
            self.hide()
            if self._tray_icon.supportsMessages():
                self._tray_icon.showMessage(
                    self.tr("插件管理器"),
                    self.tr("程序已在系统托盘中运行"),
                    QSystemTrayIcon.MessageIcon.Information,
                    2000,
                )
            return

        # 无托盘支持时走原来的确认流程
        reply = QMessageBox.question(
            self,
            self.tr("确认关闭"),
            self.tr("关闭窗口将停止插件管理器，确定吗？"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._save_window_size()
            self._state_mgr.save()
            self._manager.stop()
            event.accept()
        else:
            event.ignore()
