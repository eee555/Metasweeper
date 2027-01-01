"""游戏结束时先保存录像，计数器指标卡死或报错不影响录像（issue #102）。"""
import threading
from types import SimpleNamespace

import pytest

from mineSweeperGUI import MineSweeperGUI


class Board:
    board = [[0]]
    raw_data = b'replay'
    software = player_identifier = race_identifier = unique_identifier = ''

    def __init__(self, poll):
        self._poll = poll

    def live_pluck_snapshot(self):
        return SimpleNamespace(poll=self._poll)

    def __getattr__(self, name):
        return 0


def make_gui(poll, calls, save_evf=None, autosave=True):
    return SimpleNamespace(
        label=SimpleNamespace(ms_board=Board(poll)),
        autosave_video=autosave,
        checksum_module_ok=lambda: True,
        dump_evf_file_data=lambda: calls.append('dump'),
        save_evf_file=save_evf or (lambda: calls.append('evf')),
        try_append_evfs=lambda state: calls.append('evfs'),
        _save_finished_record=lambda event, record: calls.append('record'))


def test_replay_is_saved_when_counter_value_fails():
    calls = []

    def poll():
        raise RuntimeError('worker failed')

    with pytest.raises(RuntimeError, match='计算 pluck 失败'):
        MineSweeperGUI.onGameFinished(make_gui(poll, calls), 'win')
    assert calls == ['dump', 'evf', 'evfs']


def test_replay_is_saved_while_counter_value_hangs():
    calls = []
    entered, release = threading.Event(), threading.Event()

    def poll():
        entered.set()
        return 0.5 if release.is_set() else None

    thread = threading.Thread(
        target=MineSweeperGUI.onGameFinished, args=(make_gui(poll, calls), 'win'))
    thread.start()
    try:
        assert entered.wait(2)
        assert calls == ['dump', 'evf', 'evfs']
    finally:
        release.set()
        thread.join(5)
    assert calls == ['dump', 'evf', 'evfs', 'record']


def test_record_is_saved_when_replay_cannot_be_written():
    calls = []

    def save_evf():
        raise PermissionError('read-only')

    with pytest.raises(PermissionError, match='read-only'):
        MineSweeperGUI.onGameFinished(
            make_gui(lambda: 0.5, calls, save_evf), 'win')
    assert calls == ['dump', 'record']


@pytest.mark.parametrize('state, autosave', [('fail', True), ('win', False)])
def test_evf_is_only_saved_for_wins_with_autosave(state, autosave):
    calls = []
    MineSweeperGUI.onGameFinished(
        make_gui(lambda: 0.5, calls, autosave=autosave), state)
    assert calls == ['dump', 'evfs', 'record']
