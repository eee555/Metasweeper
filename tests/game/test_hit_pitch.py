"""格子命中与绘制格距一致性测试。

Windows 上 125%/150%/175% 这类非整数缩放会让 pixSize × DPR 带小数，
绘制侧把格距取整到整数物理像素（cell_pitch），命中侧若仍按 pixSize
整除，绘制格与点击区域会随列号累积偏移，点格边缘会落到相邻格。
"""
from __future__ import annotations

import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from ui.mineLabel import mineLabel


@pytest.fixture
def board(qtbot):
    label = mineLabel(None)
    label.row = label.column = 8
    label.pixSize = 21
    label.setFixedSize(168, 168)
    qtbot.addWidget(label)
    return label


def fake_dpr(label, dpr):
    # 覆盖实例方法，模拟指定屏幕缩放比例（Qt 的 DPR 来自屏幕，测试无法真改）
    label.devicePixelRatioF = lambda: dpr
    return label


def send_mouse(label, event_type, button, buttons, pos):
    position = QPointF(*pos)
    event = QMouseEvent(event_type, position, position, position,
                        button, buttons, Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(label, event)


def test_integer_dpr_matches_pixsize_division(board):
    # DPR=1 时格距就是 pixSize，映射必须与旧的 xx // pixSize 完全一致
    fake_dpr(board, 1.0)
    assert board._cell_pitch() == 21
    for x in range(0, 168):
        assert board._pos_to_board_pixels(x, 0) == (0, (x // 21) * 21)


def test_half_pixel_pitch_maps_to_drawn_cell(board):
    # DPR=1.5、pixSize=21 → cell_pitch=21.333（大于 pixSize）
    # x=127 落在绘制出的第 5 列（5*21.333=106.7~128），旧实现按 127//21 会算成第 6 列
    fake_dpr(board, 1.5)
    assert abs(board._cell_pitch() - 21.3333333) < 1e-6
    assert board._pos_to_board_pixels(127, 0) == (0, 5 * 21)


def test_pitch_smaller_than_pixsize_maps_to_drawn_cell(board):
    # DPR=1.25、pixSize=21 → cell_pitch=20.8（小于 pixSize）
    # x=125 落在绘制出的第 6 列（6*20.8=124.8），旧实现按 125//21 会算成第 5 列
    fake_dpr(board, 1.25)
    assert abs(board._cell_pitch() - 20.8) < 1e-6
    assert board._pos_to_board_pixels(125, 0) == (0, 6 * 21)


@pytest.mark.parametrize("pos", [(-1, 10), (10, -1), (168, 10), (10, 168)])
def test_out_of_board_still_uses_sentinel(board, pos):
    fake_dpr(board, 1.5)
    assert board._pos_to_board_pixels(*pos) == (168, 168)


def test_press_emits_pixel_coords_of_drawn_cell(board):
    fake_dpr(board, 1.5)
    pressed = []
    board.leftPressed.connect(lambda i, j: pressed.append((i, j)))

    send_mouse(board, QEvent.Type.MouseButtonPress,
               Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, (127, 5))

    # 下游按 i // pixSize、j // pixSize 取格，坐标必须是 pixSize 的整数倍
    assert pressed == [(0, 105)]
    assert pressed[0][0] % board.pixSize == 0
    assert pressed[0][1] % board.pixSize == 0
