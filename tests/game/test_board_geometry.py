"""棋盘几何回归：滚轮缩放 / 拖拽后窗口与棋盘必须始终贴合。

背景：绘制按 cell_pitch = round(pixSize×DPR)/DPR 排布，格位图逻辑宽度
也是 cell_pitch；棋盘控件尺寸取 ceil(cell_pitch×n)。滚轮缩放先改棋盘、
再向窗口要尺寸，若窗口 hint 取到滞后值，就会出现"放大时右/下边缘被裁、
缩小时右/下边缘留白"。拖拽路径窗口先被用户改大、再反推棋盘，天然没有
这个次序问题，本文件同时打印两条路径的差值作对照。
"""
from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QSize
from PySide6.QtWidgets import QApplication

from ui import ui_main_board
from ui.mineLabel import mineLabel
from superGUI import Ui_MainWindow
from mainWindowGUI import MainWindow

ROW, COL = 16, 30
DPRS = (1.0, 1.25, 1.5)
PIX_SIZES = (9, 20, 21, 22, 23)


def make_label(qtbot, pix, dpr, row=ROW, column=COL):
    label = mineLabel(None)
    label.setPath()
    label.devicePixelRatioF = lambda: dpr
    label.set_rcp(row, column, pix)
    qtbot.addWidget(label)
    return label


class Host:
    """真实 UI 结构（frame/frame_1/菜单栏）+ 与 setter 相同的调用链。"""

    def __init__(self, qtbot, dpr, pix):
        self.dpr = dpr
        self.mw = MainWindow()
        self.mainWindow = self.mw
        ui = ui_main_board.Ui_MainWindow()
        ui.setupUi(self.mw)
        self.label, self.frame = ui.label, ui.frame
        self.label.setPath()
        self.label.devicePixelRatioF = lambda: dpr
        self.label.setLineWidth(0)          # 与 ui_main_board.py 一致
        self.row, self.column = ROW, COL
        self._pix = 0
        qtbot.addWidget(self.mw)
        self.mw.show()
        self.pixSize = pix

    @property
    def pixSize(self):
        return self._pix

    @pixSize.setter
    def pixSize(self, value):
        value = max(1, min(32767 // self.row, int(value)))
        if value == self._pix:
            return
        self.label.set_rcp(self.row, self.column, value)
        self.label.reloadCellPic(value)
        self._pix = value
        self.apply_board_geometry()

    def board_pixel_size(self, pixSize=None):
        return self.label.board_pixel_size(pixSize)

    def apply_board_geometry(self):
        Ui_MainWindow.apply_board_geometry(self)

    def _sync_layout(self):
        Ui_MainWindow._sync_layout(self)

    def _pix_size_for(self, width, height, hint):
        return Ui_MainWindow._pix_size_for(self, width, height, hint)

    def _apply_clamped_pix_size(self, pix, reason):
        return Ui_MainWindow._apply_clamped_pix_size(self, pix, reason)

    def drag_target(self):
        return Ui_MainWindow._Ui_MainWindow__drag_scale_target(self)

    # ── 观测 ──
    def edges(self):
        label, frame = self.label, self.frame
        pitch = label._cell_pitch()
        drawn_w, drawn_h = pitch * self.column, pitch * self.row
        fit = frame.contentsRect()     # QFrame 已扣掉线宽
        pos = label.mapTo(frame, label.rect().topLeft())
        right = fit.x() + fit.width()
        bottom = fit.y() + fit.height()
        clip_r = max(0.0, pos.x() + drawn_w - right)
        clip_b = max(0.0, pos.y() + drawn_h - bottom)
        gap_r = max(0.0, right - (pos.x() + drawn_w))
        gap_b = max(0.0, bottom - (pos.y() + drawn_h))
        return dict(pitch=pitch, drawn=(drawn_w, drawn_h),
                    label=(label.width(), label.height()),
                    fit=(fit.width(), fit.height()),
                    win=(self.mw.width(), self.mw.height()),
                    clip=(clip_r, clip_b), gap=(gap_r, gap_b))

    def describe(self, tag):
        e = self.edges()
        print(f"  {tag:22s} dpr={self.dpr:.2f} pix={self.pixSize:3d} "
              f"pitch={e['pitch']:6.3f} 足迹={e['drawn'][0]:6.2f}x{e['drawn'][1]:6.2f} "
              f"label={e['label'][0]:4d}x{e['label'][1]:3d} "
              f"框内={e['fit'][0]:4d}x{e['fit'][1]:3d} 窗口={e['win'][0]:4d}x{e['win'][1]:3d} "
              f"右/下裁={e['clip'][0]:5.1f}/{e['clip'][1]:5.1f} "
              f"右/下空={e['gap'][0]:5.1f}/{e['gap'][1]:5.1f}")


@pytest.mark.parametrize("dpr", DPRS)
@pytest.mark.parametrize("pix", PIX_SIZES)
def test_label_size_covers_paint_footprint(qtbot, dpr, pix):
    label = make_label(qtbot, pix, dpr)
    pitch = label._cell_pitch()
    expected = QSize(math.ceil(pitch * COL), math.ceil(pitch * ROW))
    assert label.board_pixel_size() == expected
    assert label.minimumSize() == expected
    assert label.maximumSize() == expected
    assert label.width() >= pitch * COL - 1e-9
    assert label.width() <= pitch * COL + 1


@pytest.mark.parametrize("dpr", DPRS)
def test_wheel_zoom_keeps_board_inside_frame(qtbot, dpr, capsys):
    print(f"\n[滚轮路径] dpr={dpr}")
    host = Host(qtbot, dpr, 20)
    failures = []
    for step in (1, 1, 3, -1, -3):
        host.pixSize = host.pixSize + step
        host.describe(f"滚轮{step:+d}")
        assert host.label.size() == host.label.board_pixel_size()
        clip, gap = host.edges()["clip"], host.edges()["gap"]
        if max(clip) > 1.0 or max(gap) > 1.0:
            failures.append((host.pixSize, clip, gap))
    assert not failures, f"滚轮缩放后棋盘与窗口脱离: {failures}"


@pytest.mark.parametrize("dpr", DPRS)
def test_level_switch_keeps_board_inside_frame(qtbot, dpr, capsys):
    print(f"\n[切级别] dpr={dpr}")
    host = Host(qtbot, dpr, 21)
    host.label.set_rcp(9, 9, host.pixSize)
    host.row, host.column = 9, 9
    host.apply_board_geometry()
    host.describe("切到 9x9")
    assert host.label.size() == host.label.board_pixel_size()
    clip, gap = host.edges()["clip"], host.edges()["gap"]
    assert max(clip) <= 1.0 and max(gap) <= 1.0, (clip, gap)


@pytest.mark.parametrize("dpr", (1.25, 1.5))
def test_dpr_change_keeps_board_inside_frame(qtbot, dpr, capsys):
    print(f"\n[DPR 变化] 1.0 -> {dpr}")
    host = Host(qtbot, 1.0, 21)
    host.dpr = dpr
    host.label.devicePixelRatioF = lambda: dpr
    host.label.reloadCellPic(host.pixSize)   # 等价 refresh_dpr_pixmaps
    host.apply_board_geometry()
    host.describe(f"dpr->{dpr}")
    assert host.label.size() == host.label.board_pixel_size()
    clip, gap = host.edges()["clip"], host.edges()["gap"]
    assert max(clip) <= 1.0 and max(gap) <= 1.0, (clip, gap)


@pytest.mark.parametrize("dpr", DPRS)
def test_drag_zoom_keeps_board_inside_frame(qtbot, dpr, capsys):
    print(f"\n[拖拽路径] dpr={dpr}")
    host = Host(qtbot, dpr, 20)
    failures = []
    # 拖拽是"窗口先变、棋盘后反推"：先 resizeEvent 改窗口，再按框内可用空间
    # 反推 pixSize（与 dragResize → apply_drag_scale 的次序一致）
    for delta in (60, 60, 60, -60, -120):
        host.mw.resize(host.mw.width() + delta,
                       host.mw.height() + delta * ROW // COL)
        QApplication.processEvents()
        target = host.drag_target()
        if target and target != host.pixSize:
            host.pixSize = target
        host.describe(f"拖拽{delta:+d}")
        assert host.label.size() == host.label.board_pixel_size()
        clip, gap = host.edges()["clip"], host.edges()["gap"]
        if max(clip) > 1.0 or max(gap) > 1.0:
            failures.append((host.pixSize, clip, gap))
    assert not failures, f"拖拽后棋盘与窗口脱离: {failures}"

