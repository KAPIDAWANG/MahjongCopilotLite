"""主线程防御性回归测试（FIXES §7 / §9）。

1) KyokuState 无 player_scores 时，_get_analysis_lines 不应刷 Analysis lines failed；
2) mjai_bot 无 .state 时，_refresh_state_snapshot 不应刷 state snapshot read failed。
"""
import logging
import threading

import pytest

from bot_manager import BotManager


class NoStateBot:
    """模拟 riichi/libriichi3p 的 C 扩展 Bot：没有 .state 属性。"""
    pass


class FakeBot:
    def __init__(self, inner):
        self.mjai_bot = inner


class FakeKyoku:
    my_tehai = ['1m'] * 13
    my_tsumohai = None
    kyoku = 0
    honba = 0
    turn = 0
    player_reach = [False] * 4
    discards_by_player = [[] for _ in range(4)]
    self_in_reach = False


class FakeGS:
    def __init__(self, with_scores=False):
        self.kyoku_state = FakeKyoku()
        self.seat = 0
        if with_scores:
            self.player_scores = [25000] * 4


def bare_manager(gs, bot=None):
    bm = object.__new__(BotManager)
    bm.game_state = gs
    bm.bot = bot
    bm._state_snapshot = {}
    bm._snapshot_lock = threading.Lock()
    return bm


def test_snapshot_state_without_state_attr(caplog):
    """mjai_bot 无 .state 时静默跳过，不刷日志。"""
    bm = bare_manager(FakeGS(), FakeBot(NoStateBot()))
    with caplog.at_level(logging.DEBUG):
        bm._refresh_state_snapshot()
    assert bm._get_state_snapshot() == {}
    assert 'state snapshot read failed' not in caplog.text


def test_analysis_lines_no_player_scores_error(caplog):
    """KyokuState 无 player_scores 时，签名使用 GameState 属性，不刷日志。"""
    bm = bare_manager(FakeGS(with_scores=False))
    bm.st = type('S', (), {'hud_data_mode': 'realtime',
                           'hud_show_winrate': False,
                           'hud_show_shanten_ukeire': False})()
    # 让 get_game_info / _build_board_view 可用（不触碰真实状态）
    bm.get_game_info = lambda: {}
    bm._build_board_view = lambda: {}
    with caplog.at_level(logging.DEBUG):
        lines = bm._get_analysis_lines()
    assert isinstance(lines, list)
    assert 'Analysis lines failed' not in caplog.text
