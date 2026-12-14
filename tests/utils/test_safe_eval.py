"""
safe_eval 模块单元测试

新实现是 AST 解释器（节点白名单 + 显式分派 + 访问预算），不再是
「opcode 白名单 + eval()」。文件末尾的验证集覆盖用户指定的四条样例
与计数器 17 行默认公式，期望值以 CPython 语义为准。
"""
from __future__ import annotations

import math

import pytest

# safe_eval 无需 Qt，可以独立测试
from utils.safe_eval import (
    BudgetExceeded,
    CompiledExpression,
    FUNCTION_TABLE,
    MISSING,
    ResolverTypeError,
    SafeEvalError,
    UnsupportedExpression,
    VariableNotReady,
    compile_expression,
    evaluate,
    referenced_names,
    safe_eval,
)


# 计数器在一局结束时的典型取值（str 化的最终文案就是计数器显示的内容）
VALIDATION_VARIABLES = {
    "mode": "标准",
    "time": 4.25,
    "etime": 5.0,
    "bbbv": 16,
    "bbbv_solved": 12,
    "bbbv_s": 0.5,
    "zini": 20,
    "op": 3,
    "isl": 2,
    "left": 12,
    "left_s": 3.4567,
    "right": 3,
    "right_s": 0.5,
    "double": 2,
    "double_s": 0.5,
    "stnb": 0.5,
    "ioe": 0.5,
    "thrp": 0.5,
    "corr": 0.5,
    "path": 109.28,
    "pluck": 0.5,
    "ce": 1.5,
    "checksum_ok": True,
    "is_fair": True,
}

# 17 行默认公式（src/scoreBoardSetting.ini）
DEFAULT_COUNTER_FORMULAS = [
    "mode",
    "f'{time:.3f}'",
    "f'{etime:.3f}'",
    "f'{bbbv_solved}/{bbbv}'",
    "f'{bbbv_s:.3f}'",
    "f'{zini}@{zini/max(etime,1e-6):.3f}'",
    "op",
    "isl",
    "f'{left}@{left_s:.3f}'",
    "f'{right}@{right_s:.3f}'",
    "f'{double}@{double_s:.3f}'",
    "f'{stnb:.3f}'",
    "f'{ioe:.3f}'",
    "f'{thrp:.3f}'",
    "f'{corr:.3f}'",
    "f'{path:.1f}'",
    "f'{pluck:.3f}'",
]

VALIDATION_CASES = [
    # 用户指定必须支持的四条样例
    ("f'{bbbv_solved}/{bbbv}'", "12/16"),
    ('f"ce/s的值为：{ce/time:.3}"', "ce/s的值为：0.353"),
    ("checksum_ok and is_fair", "True"),
    ("'加法做字符串拼接' + f\"{isl}\"", "加法做字符串拼接2"),
    # 边界与语义细节
    ("f'{{literal}}'", "{literal}"),
    ("1 if time > 0 else 2", "1"),
    ("1 if time < 0 else 2", "2"),
    ("-2**2", "-4"),
    ("2**3**2", "512"),
    ("7 // -3", "-3"),
    ("7 % -3", "-2"),
    ("round(-1.25, 1)", "-1.2"),
    ("abs(-5)", "5"),
    ("min(left, right, double)", "2"),
    ("max(left, right, double)", "12"),
    ("int(3.99)", "3"),
    ("float(left)", "12.0"),
    ("bool(0)", "False"),
    ("f'{left}'", "12"),
    ("f'{left:.0f}'", "12"),
    ("f'{checksum_ok}'", "True"),
    ("f'{time:.1f}'", "4.2"),
    ("f'{zini/etime:.2f}'", "4.00"),
    ("f'{left/etime:.3}'", "2.4"),
    ("f'{0.5236:.3}'", "0.524"),
    ("f'{1234.5:.3}'", "1.23e+03"),
    ("checksum_ok and 'x'", "x"),
    ("0 or 'y'", "y"),
    ("not checksum_ok", "False"),
    ("f'{mode}'", "标准"),
]


class TestSemantics:
    """表达式语义与 CPython 对齐"""

    def test_basic_arithmetic(self):
        assert safe_eval("1 + 2") == 3
        assert safe_eval("3 * 4") == 12
        assert safe_eval("10 / 2") == 5.0
        assert safe_eval("2 ** 10") == 1024
        assert safe_eval("17 % 5") == 2
        assert safe_eval("-2**2") == -4
        assert safe_eval("7 // -3") == -3

    def test_math_functions(self):
        assert safe_eval("sin(0)") == pytest.approx(0.0)
        assert safe_eval("cos(0)") == pytest.approx(1.0)
        assert safe_eval("log(1)") == pytest.approx(0.0)
        assert safe_eval("tan(0)") == pytest.approx(0.0)
        assert safe_eval("log(8, 2)") == pytest.approx(3.0)

    def test_builtin_table_is_complete(self):
        # 允许用户整活：清单里的函数一个都不能少
        assert set(FUNCTION_TABLE) == {
            "abs", "all", "any", "bool", "divmod", "float", "int", "len",
            "max", "min", "pow", "round", "sum", "sin", "cos", "tan", "log",
        }
        assert safe_eval("len([1,2,3])") == 3
        assert safe_eval("max(1,5,3)") == 5
        assert safe_eval("min(1,5,3)") == 1
        assert safe_eval("abs(-5)") == 5
        assert safe_eval("sum([1,2,3])") == 6
        assert safe_eval("pow(2,3)") == 8
        assert safe_eval("round(3.7)") == 4
        assert safe_eval("divmod(17, 5)") == (3, 2)
        assert safe_eval("bool(1)") is True
        assert safe_eval("int(3.14)") == 3
        assert safe_eval("float(3)") == 3.0
        assert safe_eval("all([True, True])") is True
        assert safe_eval("any([False, True])") is True
        assert safe_eval("all([any([min(bbbv+2, 6), 7]), 5, -4])",
                         {"bbbv": 67}) is True

    def test_comparison_and_logic(self):
        assert safe_eval("3 > 2") is True
        assert safe_eval("3 < 2") is False
        assert safe_eval("not True") is False
        assert safe_eval("3 > 2 and 4 > 1") is True
        assert safe_eval("0 if True else 1") == 0
        assert safe_eval("0 if False else 1") == 1
        assert safe_eval("3 > 2 or 4 < 1") is True
        assert safe_eval("2 in [1,2,3]") is True
        assert safe_eval("'a' not in ['b', 'c']") is True
        assert safe_eval("x in items", {"x": 3, "items": [1, 2, 3]}) is True

    def test_chained_comparison(self):
        assert safe_eval("0 < t < 10", {"t": 5}) is True
        assert safe_eval("0 < t < 10", {"t": 10}) is False
        assert safe_eval("1 < 2 < 3 < 4") is True

    def test_boolop_returns_operand(self):
        # 与 Python 一致：and/or 返回操作数本身，不是 bool
        assert safe_eval("checksum_ok and 'x'", {"checksum_ok": True}) == "x"
        assert safe_eval("0 or 'y'") == "y"
        assert safe_eval("'' or 0 or None") is None
        assert safe_eval("1 and 2") == 2

    def test_string_operations(self):
        assert safe_eval("'abc' + 'def'") == "abcdef"
        assert safe_eval("'x' * 3") == "xxx"
        assert safe_eval("s + t", {"s": "hello", "t": " world"}) == "hello world"
        assert safe_eval("'abc'.upper()") == "ABC"
        assert safe_eval("'  a '.strip()") == "a"
        assert safe_eval("'a,b'.split(',')") == ["a", "b"]
        assert safe_eval("'7'.zfill(3)") == "007"

    def test_f_string(self):
        assert safe_eval("f'{a}@{b:.3f}'", {"a": 88, "b": 11.9}) == "88@11.900"
        assert safe_eval("f'{a} {b}'", {"a": "hello", "b": "world"}) == "hello world"
        assert safe_eval("f'{{literal}}'") == "{literal}"
        # 用户要求的样例
        assert safe_eval("f'{bbbv_solved}/{bbbv}'",
                         {"bbbv_solved": 12, "bbbv": 16}) == "12/16"

    def test_f_string_general_precision(self):
        # `.N` 是通用精度（有效数字），`.Nf` 是定点小数，两者不能混
        assert safe_eval("f'{x:.3}'", {"x": 0.5236}) == "0.524"
        assert safe_eval("f'{x:.3f}'", {"x": 0.5236}) == "0.524"
        assert safe_eval("f'{x:.3}'", {"x": 1234.5}) == "1.23e+03"
        assert safe_eval("f'{x:.3}'", {"x": 1.0}) == "1.0"
        assert safe_eval("f'{x:.3f}'", {"x": 12}) == "12.000"
        assert safe_eval("f'{x:d}'", {"x": True}) == "1"
        assert safe_eval("f'{x:s}'", {"x": "abc"}) == "abc"

    def test_f_string_type_mismatch_is_rejected(self):
        # 类型和 spec 不匹配时必须失败，计数器据此显示 error
        with pytest.raises((TypeError, ValueError)):
            safe_eval("f'{x:.3}'", {"x": "abc"})
        with pytest.raises((TypeError, ValueError)):
            safe_eval("f'{x:d}'", {"x": 1.5})
        with pytest.raises((TypeError, ValueError)):
            safe_eval("f'{x:s}'", {"x": 1})
        with pytest.raises(ValueError):
            # CPython 本身也不允许整数用通用精度
            safe_eval("f'{x:.3}'", {"x": 12})

    def test_implicit_str_not_repr(self):
        assert safe_eval("f'{x}'", {"x": "abc"}) == "abc"
        with pytest.raises(UnsupportedExpression):
            safe_eval("f'{x!r}'", {"x": "abc"})

    def test_constant_none(self):
        assert safe_eval("1 if x else 2", {"x": None}) == 2
        assert safe_eval("x or 'z'", {"x": None}) == "z"


class TestLaziness:
    """惰性取名字"""

    def test_only_referenced_names_are_resolved(self):
        resolved = []

        def resolver(name):
            resolved.append(name)
            return 7

        assert evaluate("1 + 2", resolver) == 3
        assert resolved == []
        assert evaluate("a * 2", resolver) == 14
        assert resolved == ["a"]

    def test_unused_unsupported_value_is_not_validated(self):
        class Evil:
            def __format__(self, spec):  # pragma: no cover - 不应被调用
                raise AssertionError("不应格式化用户对象")

        # Evil 没有被引用，就不该触发值域校验
        assert safe_eval("1", {"evil": Evil()}) == 1

    def test_missing_name_is_not_ready(self):
        with pytest.raises(VariableNotReady):
            safe_eval("not_yet <= 1")
        with pytest.raises(VariableNotReady):
            evaluate("not_yet", lambda name: MISSING)

    def test_short_circuit_skips_missing_name(self):
        assert safe_eval("1 if True else not_yet") == 1
        assert safe_eval("False and not_yet") is False


class TestSafety:
    """逃逸用例集：全部必须在编译期被拒"""

    @pytest.mark.parametrize("source", [
        "__import__('os')",
        "().__class__",
        "'abc'.__class__",
        "'abc'.__class__.__mro__",
        "x.__dict__",
        "x._secret",
        "x.bit_length()",
        "lambda x: x + 1",
        "[i for i in [1,2,3]]",
        "{i for i in [1,2,3]}",
        "{k: 1 for k in [1,2]}",
        "(i for i in [1,2])",
        "{'a': 1}",
        "{1, 2}",
        "x[0]",
        "x[0:1]",
        "f'{x!r}'",
        "f'{x!a}'",
        "f'{x:{w}}'",
        "f'{x:>100}'",
        "f'{x:08.2f}'",
        "f'{x:,}'",
        "min([1,2], key=len)",
        "max([1,2], default=0)",
        "print(1)",
        "open('x')",
        "globals()",
        "__builtins__",
        "math.sin(0)",
        "math",
        "sin.__globals__",
        "sin(0).__class__",
        "True and __import__",
        "compile('1', 'x', 'eval')",
        "eval('1')",
    ])
    def test_forbidden_syntax_is_rejected(self, source):
        with pytest.raises((UnsupportedExpression, SafeEvalError)):
            safe_eval(source, {"x": 1, "w": 3})

    def test_unbound_math_names(self):
        # 只绑函数，不绑模块
        for source in ("math", "math.pi", "math.factorial(3)", "math.prod([1,2])"):
            with pytest.raises(SafeEvalError):
                safe_eval(source)

    def test_all_errors_are_runtime_error(self):
        # 旧调用点习惯捕获 RuntimeError
        with pytest.raises(RuntimeError):
            safe_eval("lambda x: x")
        with pytest.raises(RuntimeError):
            safe_eval("missing")


class TestResolverDomain:
    """resolver 值域约束：原始类型以外一律拒绝，避免回调用户魔法方法"""

    class Evil:
        def __format__(self, spec):  # pragma: no cover - 不应被调用
            raise AssertionError("不应调用 __format__")

        def __int__(self):  # pragma: no cover - 不应被调用
            raise AssertionError("不应调用 __int__")

        def __float__(self):  # pragma: no cover - 不应被调用
            raise AssertionError("不应调用 __float__")

        def __index__(self):  # pragma: no cover - 不应被调用
            raise AssertionError("不应调用 __index__")

        def __iter__(self):  # pragma: no cover - 不应被调用
            raise AssertionError("不应调用 __iter__")

    @pytest.mark.parametrize("source", ["f'{x}'", "int(x)", "float(x)", "x + 1"])
    def test_object_value_is_rejected(self, source):
        with pytest.raises(ResolverTypeError):
            safe_eval(source, {"x": self.Evil()})

    def test_sequence_element_is_checked(self):
        with pytest.raises(ResolverTypeError):
            safe_eval("len(xs)", {"xs": [1, self.Evil()]})
        with pytest.raises(ResolverTypeError):
            safe_eval("len(xs)", {"xs": {1, 2}})

    def test_primitive_sequences_are_allowed(self):
        assert safe_eval("len(xs)", {"xs": [1, 2, 3]}) == 3
        assert safe_eval("sum(xs)", {"xs": (1, 2, 3)}) == 6


class TestBudget:
    """预算：节点数 / 字符串长度 / 整数位宽"""

    def test_int_bit_width(self):
        with pytest.raises(BudgetExceeded):
            safe_eval("2**100000")
        with pytest.raises(BudgetExceeded):
            safe_eval("10**10**7")
        # 预算内的乘方仍然可用
        assert safe_eval("2**64") == 2 ** 64

    def test_string_repeat_is_checked_before_allocation(self):
        with pytest.raises(BudgetExceeded):
            safe_eval("'x' * 10**9")
        with pytest.raises(BudgetExceeded):
            safe_eval("'x' * 100000")

    def test_string_concatenation(self):
        with pytest.raises(BudgetExceeded):
            safe_eval("s + s", {"s": "x" * 700})

    def test_sequence_repeat(self):
        with pytest.raises(BudgetExceeded):
            safe_eval("[1,2,3] * 1000")

    def test_node_budget(self):
        source = "1" + "+1" * 150
        with pytest.raises(BudgetExceeded):
            safe_eval(source)

    def test_source_size_limit(self):
        with pytest.raises(UnsupportedExpression):
            safe_eval("1" * 600)

    def test_wide_format_spec_is_rejected_at_compile(self):
        with pytest.raises(UnsupportedExpression):
            safe_eval("f'{1:>1000000000}'")


class TestExceptionPropagation:
    """除零 / 定义域 / 溢出原样上抛，由调用方统一转成 error 文案"""

    def test_zero_division(self):
        with pytest.raises(ZeroDivisionError):
            safe_eval("a / b", {"a": 1, "b": 0})
        with pytest.raises(ZeroDivisionError):
            safe_eval("a // b", {"a": 1, "b": 0})
        with pytest.raises(ZeroDivisionError):
            safe_eval("a % b", {"a": 1, "b": 0})

    def test_math_domain_error(self):
        with pytest.raises(ValueError):
            safe_eval("log(0)")
        with pytest.raises(ValueError):
            safe_eval("log(-1)")

    def test_overflow(self):
        with pytest.raises(OverflowError):
            safe_eval("float(x)", {"x": 10 ** 400})

    def test_nan_and_inf(self):
        assert safe_eval("float('inf')") == math.inf
        assert str(safe_eval("float('inf')")) == "inf"
        assert str(safe_eval("float('-inf')")) == "-inf"
        assert str(safe_eval("float('nan')")) == "nan"
        # IEEE 语义：nan 不等于自己，也不参与大小比较
        assert safe_eval("x == x", {"x": math.nan}) is False
        assert safe_eval("x > 1", {"x": math.nan}) is False
        assert safe_eval("f'{x:.3f}'", {"x": math.inf}) == "inf"


class TestCompileCache:
    def test_cache_reuses_object(self):
        first = compile_expression("a + 1")
        second = compile_expression("a + 1")
        assert first is second
        assert isinstance(first, CompiledExpression)
        assert first.source == "a + 1"

    def test_compiled_expression_is_reusable(self):
        compiled = compile_expression("a * 2")
        assert compiled.evaluate({"a": 2}) == 4
        assert compiled.evaluate({"a": 5}) == 10
        assert compiled({"a": 3}) == 6

    def test_syntax_error_is_reported(self):
        with pytest.raises(UnsupportedExpression):
            compile_expression("1 +")


class TestReferencedNames:
    """静态收集表达式引用到的变量名（供选择性构造命名空间）"""

    def test_plain_names(self):
        assert referenced_names("left + right") == frozenset({"left", "right"})
        assert referenced_names("1 + 2") == frozenset()

    def test_f_string_fields_are_collected(self):
        assert referenced_names("f'{left}@{left_s:.3f}'") == frozenset(
            {"left", "left_s"})
        assert referenced_names('f"ce/s的值为：{ce/time:.3}"') == frozenset(
            {"ce", "time"})

    def test_function_names_are_excluded(self):
        assert referenced_names("max(time, 1)") == frozenset({"time"})
        assert referenced_names("f'{round(path/bbbv, 2):.2f}'") == frozenset(
            {"path", "bbbv"})

    def test_conditional_and_compare_names(self):
        assert referenced_names(
            "'--' if row>16 or mine_num>99 else optimal_clicks"
        ) == frozenset({"row", "mine_num", "optimal_clicks"})

    def test_cached_on_compiled_expression(self):
        compiled = compile_expression("f'{time:.3f}'")
        assert compiled.referenced_names == frozenset({"time"})
        assert compiled.referenced_names is compiled.referenced_names


class TestValidationSet:
    """验证集：四条例样 + 17 行默认公式 + 边界用例"""

    def test_validation_cases_match_cpython(self):
        failures = []
        for source, expected in VALIDATION_CASES:
            try:
                actual = str(safe_eval(source, VALIDATION_VARIABLES))
            except Exception as error:  # noqa: BLE001 - 失败也要逐条列出
                actual = "%s: %s" % (type(error).__name__, error)
            if actual != expected:
                failures.append((source, actual, expected))
        assert not failures, failures

    def test_default_counter_formulas_all_evaluate(self):
        assert len(DEFAULT_COUNTER_FORMULAS) == 17
        for source in DEFAULT_COUNTER_FORMULAS:
            # 默认公式必须全部落在白名单内，且没有任何一行落到预算/异常
            value = safe_eval(source, VALIDATION_VARIABLES)
            assert value is not None, source

    def test_optional_clicks_style_formula(self):
        # 代码内置默认表里的 OC 行：依赖只有结算后才有的变量
        source = ("'--' if row>16 or column>30 or mine_num>99 "
                  "else optimal_clicks")
        variables = {"row": 8, "column": 8, "mine_num": 10,
                     "optimal_clicks": 33}
        assert str(safe_eval(source, variables)) == "33"
        assert str(safe_eval(source, dict(variables, row=24))) == "--"
        # 变量还没就绪时是「暂时没有值」，而不是语法错误
        with pytest.raises(VariableNotReady):
            safe_eval(source, {"row": 8, "column": 8})
