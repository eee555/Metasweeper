"""
计数器「选择性命名空间」单元测试

覆盖：
- 只引用两个名字时只构造两个键
- 未被引用的名字，它的 getter 一次都没被调用
- 未知名字 → VariableNotReady（显示 '--'），该行不会被永久污染
- f-string 里引用的名字能被收集到
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from dialogs.gameScoreBoard import (
    DEFERRED_NAMES,
    ScoreBoardNamespace,
    evaluate_row,
)


def _board(**values):
    return SimpleNamespace(**values)


def _recording_providers(calls, values):
    """构造「名字 -> getter」表，并记录每个 getter 被调用的次序。"""
    def provider(name):
        def read(board):
            calls.append(name)
            return values[name]
        return read

    return {name: provider(name) for name in values}


class TestSelectiveRefresh:
    def test_only_referenced_names_are_built(self):
        calls = []
        namespace = ScoreBoardNamespace()
        namespace.set_providers(_recording_providers(
            calls, {"time": 1.5, "path": 10.0, "bbbv": 30, "pluck": 0.5}))
        namespace.set_expressions(["f'{time:.3f}'", "path"])

        values = namespace.refresh(_board(), index_type=1)

        assert set(values) == {"time", "path"}
        assert namespace.required_names == frozenset({"time", "path"})

    def test_unreferenced_getter_is_never_called(self):
        calls = []
        namespace = ScoreBoardNamespace()
        namespace.set_providers(_recording_providers(
            calls, {"time": 1.5, "path": 10.0, "bbbv": 30, "pluck": 0.5}))
        namespace.set_expressions(["f'{time:.3f}'", "path"])
        namespace.refresh(_board(), index_type=1)

        assert set(calls) == {"time", "path"}
        assert "pluck" not in calls
        assert "bbbv" not in calls

    def test_f_string_names_are_collected_and_bound(self):
        namespace = ScoreBoardNamespace()
        namespace.set_providers(_recording_providers(
            [], {"left": 12, "left_s": 3.4567}))
        namespace.set_expressions(["f'{left}@{left_s:.3f}'"])
        values = namespace.refresh(_board(), index_type=1)

        assert set(values) == {"left", "left_s"}
        assert evaluate_row("f'{left}@{left_s:.3f}'", values)[0] == "12@3.457"

    def test_deferred_names_skip_single_index(self):
        calls = []
        namespace = ScoreBoardNamespace()
        namespace.set_providers(_recording_providers(
            calls, {"pluck": 0.5, "time": 1.5}))
        namespace.set_expressions(["f'{pluck:.3f}'", "time"])

        namespace.refresh(_board(), index_type=1)
        assert "pluck" not in calls
        # pluck 这类重指标只在结算后（index_type>=2）才取
        assert "pluck" in DEFERRED_NAMES
        namespace.refresh(_board(), index_type=2)
        assert calls == ["pluck", "time"] or set(calls) == {"pluck", "time"}

    def test_unknown_name_keeps_namespace_clean(self):
        namespace = ScoreBoardNamespace()
        namespace.set_providers(_recording_providers([], {"time": 1.5}))
        namespace.set_expressions(["not_yet + time"])
        values = namespace.refresh(_board(), index_type=1)

        assert set(values) == {"time"}
        assert namespace.unknown_names(["not_yet + time"]) == ["not_yet"]

    def test_provider_failure_is_treated_as_missing(self):
        def broken(board):
            raise RuntimeError("取不到")

        namespace = ScoreBoardNamespace()
        namespace.set_providers({"pluck": broken})
        namespace.set_expressions(["pluck"])
        values = namespace.refresh(_board(), index_type=2)

        assert values == {}
        assert evaluate_row("pluck", values) == ("--", False)


class TestRowEvaluation:
    def test_unknown_name_is_temporary_not_permanent(self):
        assert evaluate_row("not_yet + 1", {}) == ("--", False)
        # 名字有了值之后立刻恢复，不需要重启
        assert evaluate_row("not_yet + 1", {"not_yet": 2}) == ("3", False)

    def test_syntax_error_is_permanent(self):
        assert evaluate_row("1 +", {}) == ("error", True)

    def test_runtime_error_is_permanent(self):
        assert evaluate_row("1 / 0", {}) == ("error", True)

    def test_unsupported_syntax_is_permanent(self):
        assert evaluate_row("x.__class__", {"x": 1}) == ("error", True)

    def test_normal_value_is_stringified(self):
        assert evaluate_row("f'{time:.3f}'", {"time": 4.25}) == ("4.250", False)


class TestUnknownNames:
    def test_warning_list_is_sorted_and_deduplicated(self):
        namespace = ScoreBoardNamespace()
        namespace.set_providers(_recording_providers([], {"time": 1.5}))
        unknown = namespace.unknown_names(
            ["zzz + aaa + time", "zzz", "f'{aaa}'"])
        assert unknown == ["aaa", "zzz"]

    def test_all_known_names_report_nothing(self):
        namespace = ScoreBoardNamespace()
        namespace.set_providers(_recording_providers([], {"time": 1.5}))
        assert namespace.unknown_names(["f'{time:.3f}'"]) == []

    def test_broken_formula_is_skipped(self):
        namespace = ScoreBoardNamespace()
        namespace.set_providers(_recording_providers([], {"time": 1.5}))
        # 语法错误的行不该让整屏收集失败
        assert namespace.unknown_names(["1 +", "time"]) == []


class TestDefaultProviders:
    def test_default_formulas_only_need_known_names(self):
        namespace = ScoreBoardNamespace()
        providers = {
            name: (lambda board, name=name: 1.0)
            for name in ("mode", "time", "etime", "bbbv", "bbbv_solved",
                         "bbbv_s", "zini", "op", "isl", "left", "left_s",
                         "right", "right_s", "double", "double_s", "stnb",
                         "ioe", "thrp", "corr", "path", "pluck",
                         "row", "column", "mine_num", "optimal_clicks")
        }
        namespace.set_providers(providers)
        defaults = [
            "mode", "f'{time:.3f}'", "f'{etime:.3f}'",
            "f'{bbbv_solved}/{bbbv}'", "f'{bbbv_s:.3f}'",
            "f'{zini}@{zini/max(etime,1e-6):.3f}'", "op", "isl",
            "f'{left}@{left_s:.3f}'", "f'{right}@{right_s:.3f}'",
            "f'{double}@{double_s:.3f}'", "f'{stnb:.3f}'", "f'{ioe:.3f}'",
            "f'{thrp:.3f}'", "f'{corr:.3f}'", "f'{path:.1f}'",
            "f'{pluck:.3f}'",
        ]
        assert namespace.unknown_names(defaults) == []

    def test_unknown_name_detected_for_default_table_typo(self):
        namespace = ScoreBoardNamespace()
        namespace.set_providers({"time": lambda board: 1.0})
        assert namespace.unknown_names(["f'{tiem:.3f}'"]) == ["tiem"]
