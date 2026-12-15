"""鼠标坐标链路：只做绘制格距对齐，绝不对上报坐标做量化。

历史：为了让命中判定与 cell_pitch 对齐，曾把鼠标坐标定格成格索引再合成
pixSize 的整数倍后上报，导致录像里的鼠标轨迹退化成格点直线（path/pluck/
回放分析失真）。现已回滚：上报一律用原始像素坐标，绘制仍按 cell_pitch。
"""
from __future__ import annotations

import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from ui.mineLabel import mineLabel

PIX = 21
ROW, COL = 16, 30


@pytest.fixture
def board(qtbot):
    label = mineLabel(None)
    label.setPath()
    label.row, label.column = ROW, COL
    label.pixSize = PIX
    label.setFixedSize(PIX * COL, PIX * ROW)
    qtbot.addWidget(label)
    return label


def fake_dpr(label, dpr):
    # 覆盖实例方法，模拟指定屏幕缩放比例（Qt 的 DPR 来自屏幕，测试无法真改）
    label.devicePixelRatioF = lambda: dpr
    return label


def send_move(label, x, y):
    pos = QPointF(x, y)
    QApplication.sendEvent(label, QMouseEvent(
        QEvent.Type.MouseMove, pos, pos, pos,
        Qt.MouseButton.NoButton, Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier))


@pytest.mark.parametrize("dpr", (1.0, 1.25, 1.5, 2.0))
def test_mouse_coords_are_never_quantized(board, dpr):
    """非整数 DPR 下上报的仍是原始像素，不是格心/整倍数。"""
    fake_dpr(board, dpr)
    trace = []
    board.mouseMove.connect(lambda i, j: trace.append((i, j)))
    for k in (2, 5, 9, 13, 17):
        send_move(board, k, k)
    assert trace == [(k, k) for k in (2, 5, 9, 13, 17)]
    for i, j in trace:
        assert i % PIX != 0 or j % PIX != 0, "上报坐标被量化成了格点"


@pytest.mark.parametrize("dpr", (1.0, 1.25, 1.5, 2.0))
def test_cell_pitch_is_dpr_aware(board, dpr):
    """绘制格距按物理像素取整，非整数 DPR 下与 pixSize 不同。"""
    fake_dpr(board, dpr)
    pitch = board._cell_pitch()
    assert pitch == round(PIX * dpr) / dpr
    if dpr in (1.0, 2.0):
        assert pitch == PIX
