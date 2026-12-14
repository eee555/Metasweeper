"""跨屏 DPR 变化时重出界面图元的信号测试。

Windows 多显示器不同缩放比例之间拖动窗口后，图元仍带旧 DPR 标记，
必须重出图；这里只验证信号的去抖条件（比例确实变了才发）。
"""
from mainWindowGUI import MainWindow


def test_dpr_changed_signal_fires_only_when_ratio_changes(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    emitted = []
    window.dprChanged.connect(lambda: emitted.append(window.devicePixelRatioF()))

    window.devicePixelRatioF = lambda: 2.0
    window._emit_dpr_changed()
    window._emit_dpr_changed()          # 比例没变，不应重复重出图
    assert emitted == [2.0]

    window.devicePixelRatioF = lambda: 1.0
    window._emit_dpr_changed()
    assert emitted == [2.0, 1.0]


def test_show_event_hooks_screen_change_once(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    window.show()
    assert window._screen_hooked is True
