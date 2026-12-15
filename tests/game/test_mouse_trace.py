"""鼠标轨迹原始精度回归。

录像/状态机（ms_board.step）拿到的必须是鼠标原始像素坐标；一旦被量化成
格子索引或 pixSize 的整倍数，同一格内的斜线就会退化成几个点，path/pluck/
回放分析全部失真。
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
def label(qtbot):
    w = mineLabel(None)
    w.setPath()
    w.row, w.column = ROW, COL
    w.pixSize = PIX
    w.setFixedSize(PIX * COL, PIX * ROW)
    qtbot.addWidget(w)
    return w


def send_move(widget, x, y):
    pos = QPointF(x, y)
    QApplication.sendEvent(widget, QMouseEvent(
        QEvent.Type.MouseMove, pos, pos, pos,
        Qt.MouseButton.NoButton, Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier))


def send_button(widget, event_type, button, buttons, x, y):
    pos = QPointF(x, y)
    QApplication.sendEvent(widget, QMouseEvent(
        event_type, pos, pos, pos, button, buttons,
        Qt.KeyboardModifier.NoModifier))


def test_diagonal_inside_one_cell_keeps_detail(label):
    """同一格内 (2,2)→(18,18) 的斜线：17 个点必须原样记录。"""
    trace = []
    label.mouseMove.connect(lambda i, j: trace.append((i, j)))
    for k in range(2, 19):
        send_move(label, k, k)

    print("\n录像记录坐标序列:", trace)
    assert len(trace) == 17
    assert trace == [(k, k) for k in range(2, 19)]
    assert len(set(trace)) == 17


def test_press_and_release_report_raw_coords(label):
    """按下/抬起也要给原始像素坐标（录像里 lc/lr 的位置就是它）。"""
    pressed, released = [], []
    label.leftPressed.connect(lambda i, j: pressed.append((i, j)))
    label.leftRelease.connect(lambda i, j: released.append((i, j)))

    send_button(label, QEvent.Type.MouseButtonPress, Qt.MouseButton.LeftButton,
                Qt.MouseButton.LeftButton, 10, 30)
    send_button(label, QEvent.Type.MouseButtonRelease, Qt.MouseButton.LeftButton,
                Qt.MouseButton.NoButton, 10, 30)

    print("\n按下/抬起坐标:", pressed, released)
    assert pressed == [(30, 10)]
    assert released == [(30, 10)]


def test_out_of_board_still_uses_sentinel(label):
    """越界仍上报局面外哨兵坐标，保持既有语义。"""
    moved = []
    label.mouseMove.connect(lambda i, j: moved.append((i, j)))
    send_move(label, COL * PIX, 5)
    assert moved == [(ROW * PIX, COL * PIX)]
