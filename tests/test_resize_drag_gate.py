"""窗口 resize 的拖拽判定测试（Windows 回归）。

原生 resize 在 Windows 上也会触发 resizeEvent；最大化、Aero Snap 贴边、
跨屏 DPI 变化如果被当成用户拖拽，会把格子尺寸按窗口大小重算并写进配置，
窗口随后被撑大且无法缩回。这里验证这些情况都不再触发拖拽缩放。
"""
import sys

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from mainWindowGUI import MainWindow

pytestmark = pytest.mark.skipif(
    sys.platform == "darwin", reason="macOS 分支按设计不按键判定，行为不同")


@pytest.fixture
def window(qtbot, monkeypatch):
    w = MainWindow()
    qtbot.addWidget(w)
    w.resize(400, 300)
    w.show()
    # 模拟“鼠标不在左键按下状态”的原生 resize
    monkeypatch.setattr(QApplication, "mouseButtons",
                        staticmethod(lambda: Qt.MouseButton.NoButton))
    emitted = []
    w.dragResize.connect(lambda: emitted.append(1))
    return w, emitted


def test_small_continuous_resize_is_treated_as_drag(window):
    w, emitted = window
    w.resize(404, 303)
    w.resize(408, 306)
    assert emitted          # 连续小步变化：用户拖拽


def test_maximized_resize_is_ignored(window, monkeypatch):
    w, emitted = window
    monkeypatch.setattr(MainWindow, "isMaximized", lambda self: True)
    w.resize(410, 307)
    assert emitted == []


def test_single_large_jump_is_ignored(window):
    w, emitted = window
    emitted.clear()
    w.resize(1200, 300)     # 一次跳变：最大化/贴边/换屏，不是拖拽
    assert emitted == []
