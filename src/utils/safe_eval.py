# Apache 2.0 licensed

"""解释式安全求值器：AST 白名单 + 显式分派 + 访问预算。

与旧实现的根本区别
==================
旧实现是「compile + 按 opcode 白名单做静态检查 + 真的调用 eval()」：安全性依赖
CPython 每个版本的操作码表（3.13/3.14 会直接 `RuntimeError: Python version not
support!`），且 FORM/`BUILD_*` 之类的操作码一旦放行，就会去回调求值对象的
`__format__` / `__repr__`，还能靠 `10**10**7`、`'x' * 10**9` 把主线程打死。

新实现不生成字节码、不调用 eval()，而是把 AST 编译成闭包树逐节点解释：

    compile_expression(src) -> CompiledExpression   # 解析 + 白名单校验，按源码缓存
    evaluate(expr, resolver)                        # resolver: name -> value，惰性取名字
    referenced_names(src)                           # 静态给出引用到的变量名（不含函数表）

`referenced_names` 让调用方能「只取被引用到的数」：把一屏公式的自由变量求并集，
按名字构造命名空间，没被引用的重指标（如 pluck、optimal_clicks）一次都不取。

安全边界由三件事共同保证：

1. **节点白名单**（`_BUILDERS`）：不在表里的 `ast.*` 节点一律 `UnsupportedExpression`。
   属性访问、下标、字典/集合字面量、推导式、lambda、海象、关键字实参、`!r/!a`
   转换符全部拒绝。
2. **显式分派表**：可调用名字只查 `FUNCTION_TABLE`；方法调用只查
   `METHOD_TABLE[(type(value), name)]`，不做任何通用 `getattr`。
3. **访问预算**（`_Budget`）：节点访问次数、字符串长度、整数位宽、序列长度，
   超限抛 `BudgetExceeded`，不会先分配再检查（乘方/重复在计算前预估）。

值域约束
========
resolver 只允许返回 `int / float / str / bool / None`，以及由它们组成的
`list / tuple`（长度 ≤ MAX_SEQUENCE_LENGTH，元素只允许原始类型，不嵌套）。
越界抛 `ResolverTypeError`。这条约束是 f-string 与 `int()/float()` 安全的
前提：只有原始类型才会进 `format()` / `int()`，不可能回调用户对象的
`__format__` / `__int__` / `__float__`。

函数表（`FUNCTION_TABLE`）
==========================
`abs all any bool divmod float int len max min pow round sum` 直接取 CPython 内建，
`sin cos tan log` 直接取 `math` 里的**函数对象**。命名空间里从不出现 `math`
模块对象（模块带 `__dict__` / `__spec__` / `__loader__`，是逃逸口）。新增函数
必须单独评审：`math.factorial`、`math.prod` 这类能吞任意大整数/序列的函数属于
DoS 面，默认不进表。

节点覆盖表（`_BUILDERS`）
========================
| ast 节点 | 语义 | 备注 |
| --- | --- | --- |
| Expression | 表达式容器 | 只允许单表达式 |
| Constant | int/float/str/bool/None | bytes/complex/Ellipsis 拒绝 |
| Name(Load) | 惰性取值 | 未就绪抛 `VariableNotReady` |
| BinOp Add/Sub/Mult/Div/FloorDiv/Mod/Pow | 同 Python | Pow、str×int 先估算再算 |
| UnaryOp USub/UAdd/Not | 同 Python | `~`、`+` |
| BoolOp And/Or | 返回**操作数**（非 bool） | 短路，与 Python 一致 |
| Compare | 支持比较链；Eq/NotEq/Lt/LtE/Gt/GtE/In/NotIn | `is`/`is not` 拒绝 |
| IfExp | 条件表达式 | 只求值命中的分支 |
| Call(Name) | 查 `FUNCTION_TABLE` | 关键字实参、`*args` 拒绝 |
| Call(Attribute) | 查 `METHOD_TABLE` | 仅白名单方法，属性名不得以 `_` 开头 |
| JoinedStr / FormattedValue | f-string | spec 只允许字面量，见下 |
| List / Tuple | 字面量，长度受限 | 供 `len/all/any/sum/min/max` 使用 |

format spec 规则（`_normalize_format_spec`）：只接受 `''`、`s`、`d`、`.N`、
`.Nf`（N ≤ 12）五种，且必须是**字面量**——出现嵌套 `{...}`（AST 里是
`FormattedValue`）直接拒绝，宽度/填充/对齐（`>10`、`08`、`,`）也拒绝，避免
`f'{1:>1000000000}'` 这类放大。类型不符（例如字符串配数值 spec）按 Python
语义抛 TypeError/ValueError，调用方统一显示 error。

异常约定
========
`SafeEvalError`（`RuntimeError` 子类）之下分四类，调用方按需区分：

* `UnsupportedExpression` —— 语法/节点/名字不在白名单，编译期抛出。
* `BudgetExceeded` —— 预算超限。**建议**调用方把它当作不可恢复（重试只会再撞一次）。
* `VariableNotReady` —— resolver 返回 `MISSING`：变量已声明但此刻还没值。这类失败
  是暂时的，调用方应显示 `--` 且不要把它固化成永久错误。
* `ResolverTypeError` —— resolver 返回了越界类型。

`ZeroDivisionError` / `ValueError`（如 `log(0)`）/ `OverflowError` 原样向上抛，
由调用方统一转成计数器既有的 `error` 文案，不在这里改写类型。
`nan` / `inf` 不做特殊处理：显示为 `nan` / `inf` / `-inf`，比较遵循 IEEE
（`nan == nan` 为 False、`nan < 1` 为 False）。
"""

from __future__ import annotations

import ast
import math
import operator
from functools import lru_cache
from types import MappingProxyType
from typing import Any, Callable, Mapping

__all__ = (
    "compile_expression",
    "evaluate",
    "referenced_names",
    "safe_eval",
    "CompiledExpression",
    "SafeEvalError",
    "UnsupportedExpression",
    "BudgetExceeded",
    "VariableNotReady",
    "ResolverTypeError",
    "MISSING",
    "FUNCTION_TABLE",
    "METHOD_TABLE",
    "MAX_SOURCE_BYTES",
    "MAX_NODES",
    "MAX_STRING_LENGTH",
    "MAX_INT_BITS",
    "MAX_SEQUENCE_LENGTH",
)


# ---------------------------------------------------------------- 上限
MAX_SOURCE_BYTES = 512
MAX_NODES = 256
MAX_STRING_LENGTH = 1024
MAX_INT_BITS = 1024
MAX_SEQUENCE_LENGTH = 64
MAX_FORMAT_PRECISION = 12


# ---------------------------------------------------------------- 异常
class SafeEvalError(RuntimeError):
    """求值失败基类。继承 RuntimeError 以兼容旧调用点的捕获习惯。"""


class UnsupportedExpression(SafeEvalError):
    """表达式用到了白名单之外的语法。"""


class BudgetExceeded(SafeEvalError):
    """求值预算超限（节点数 / 字符串长度 / 整数位宽 / 序列长度）。"""


class VariableNotReady(SafeEvalError):
    """变量已声明但当前取不到值（惰性求值语义下的正常状态）。"""


class ResolverTypeError(SafeEvalError):
    """resolver 返回了非原始类型。"""


class _Missing:
    """resolver 的「暂时没有」哨兵；与 None 区分。"""

    __slots__ = ()

    def __repr__(self) -> str:  # pragma: no cover - 仅调试用
        return "<MISSING>"


MISSING = _Missing()


# ---------------------------------------------------------------- 函数表
# 只放函数对象。绝不把 math 模块本身放进命名空间。
FUNCTION_TABLE: Mapping[str, Callable[..., Any]] = MappingProxyType(
    {
        # CPython 内建
        "abs": abs,
        "all": all,
        "any": any,
        "bool": bool,
        "divmod": divmod,
        "float": float,
        "int": int,
        "len": len,
        "max": max,
        "min": min,
        "pow": pow,
        "round": round,
        "sum": sum,
        # math 里的纯计算函数，逐个显式绑定
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "log": math.log,
    }
)

# 方法分派：只按 (类型, 方法名) 精确命中，不做 getattr。
METHOD_TABLE: Mapping[tuple[type, str], Callable[..., Any]] = MappingProxyType(
    {
        (str, "upper"): str.upper,
        (str, "lower"): str.lower,
        (str, "title"): str.title,
        (str, "capitalize"): str.capitalize,
        (str, "strip"): str.strip,
        (str, "lstrip"): str.lstrip,
        (str, "rstrip"): str.rstrip,
        (str, "replace"): str.replace,
        (str, "startswith"): str.startswith,
        (str, "endswith"): str.endswith,
        (str, "count"): str.count,
        (str, "find"): str.find,
        (str, "index"): str.index,
        (str, "zfill"): str.zfill,
        (str, "center"): str.center,
        (str, "ljust"): str.ljust,
        (str, "rjust"): str.rjust,
        (str, "split"): str.split,
        (list, "count"): list.count,
        (list, "index"): list.index,
    }
)

_METHOD_NAMES = frozenset(name for _, name in METHOD_TABLE)

# 会放大长度的 str 方法：(方法名, 宽度参数位置)
_WIDTH_METHODS = frozenset({"zfill", "center", "ljust", "rjust"})

_VALUE_TYPES = frozenset({int, float, str, bool})

_BINARY_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPS = {
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
    ast.Not: operator.not_,
}

_COMPARE_OPS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.In: lambda left, right: left in right,
    ast.NotIn: lambda left, right: left not in right,
}


# ---------------------------------------------------------------- 预算
class _Budget:
    """单次求值的访问预算。"""

    __slots__ = ("nodes",)

    def __init__(self) -> None:
        self.nodes = MAX_NODES

    def spend(self) -> None:
        self.nodes -= 1
        if self.nodes < 0:
            raise BudgetExceeded(
                "表达式超出求值预算：节点访问次数超过 %d" % MAX_NODES)

    def guard(self, value: Any) -> Any:
        """检查一次运算结果的大小，超限抛 BudgetExceeded。"""
        kind = type(value)
        if kind is str:
            if len(value) > MAX_STRING_LENGTH:
                raise BudgetExceeded(
                    "表达式超出求值预算：字符串长度超过 %d" % MAX_STRING_LENGTH)
        elif kind is int:
            if value.bit_length() > MAX_INT_BITS:
                raise BudgetExceeded(
                    "表达式超出求值预算：整数位宽超过 %d" % MAX_INT_BITS)
        elif kind is list or kind is tuple:
            if len(value) > MAX_SEQUENCE_LENGTH:
                raise BudgetExceeded(
                    "表达式超出求值预算：序列长度超过 %d" % MAX_SEQUENCE_LENGTH)
        return value


# ---------------------------------------------------------------- 值域校验
def _check_value(name: str, value: Any) -> Any:
    """resolver 返回值域校验。只有原始类型才能进 format()/int()/float()。"""
    kind = type(value)
    if kind in _VALUE_TYPES:
        return value
    if value is None:
        return None
    if kind is list or kind is tuple:
        if len(value) > MAX_SEQUENCE_LENGTH:
            raise ResolverTypeError(
                "变量 %r 的序列长度超过 %d" % (name, MAX_SEQUENCE_LENGTH))
        for item in value:
            if type(item) not in _VALUE_TYPES:
                raise ResolverTypeError(
                    "变量 %r 的序列元素必须是 int/float/str/bool" % name)
        return value
    raise ResolverTypeError(
        "变量 %r 的值类型 %s 不在允许范围（int/float/str/bool/None/list/tuple）"
        % (name, kind.__name__))


def _as_resolver(resolver: Any) -> Callable[[str], Any]:
    """把 Mapping 或回调统一成 name -> value 的回调（缺键返回 MISSING）。"""
    if isinstance(resolver, Mapping):
        def from_mapping(name: str) -> Any:
            return resolver.get(name, MISSING)

        return from_mapping
    if not callable(resolver):
        raise TypeError("resolver 必须是映射或 name -> value 的回调")

    def from_callback(name: str) -> Any:
        return resolver(name)

    return from_callback


# ---------------------------------------------------------------- format spec
_SPEC_TEXT = "text"      # :s，只用于 str
_SPEC_INTEGER = "int"    # :d，只用于整数
_SPEC_FIXED = "fixed"    # :.Nf，数值
_SPEC_GENERAL = "general"  # :.N，只有 float 能用（CPython 对 int 直接报错）


def _normalize_format_spec(spec: str) -> tuple[str, int]:
    """把 format spec 归一成 (种类, 精度)。只允许字面量形式的白名单 spec。"""
    if spec == "":
        return "", 0
    if spec == "s":
        return _SPEC_TEXT, 0
    if spec == "d":
        return _SPEC_INTEGER, 0
    if spec.startswith(".") and spec.endswith("f"):
        digits = spec[1:-1]
        if digits.isdigit() and len(digits) <= 2 and int(digits) <= MAX_FORMAT_PRECISION:
            return _SPEC_FIXED, int(digits)
        raise UnsupportedExpression("f-string 精度不合法：%r" % spec)
    if spec.startswith("."):
        digits = spec[1:]
        if digits.isdigit() and len(digits) <= 2 and int(digits) <= MAX_FORMAT_PRECISION:
            return _SPEC_GENERAL, int(digits)
        raise UnsupportedExpression("f-string 精度不合法：%r" % spec)
    raise UnsupportedExpression(
        "f-string 的格式说明符 %r 不在允许范围（'', 's', 'd', '.N', '.Nf'）" % spec)


def _format_value(value: Any, kind: str, precision: int, budget: _Budget) -> str:
    """按白名单 spec 格式化原始类型；类型不符时抛 TypeError/ValueError。"""
    if kind == _SPEC_TEXT:
        if type(value) is not str:
            raise TypeError("格式说明符 's' 只能用于字符串")
        return value
    if kind == _SPEC_INTEGER:
        if type(value) is str:
            raise TypeError("格式说明符 'd' 不能用于字符串")
        return format(value, "d")
    if kind == _SPEC_FIXED:
        if type(value) is str:
            raise TypeError("数值格式说明符不能用于字符串")
        if isinstance(value, float) and not math.isfinite(value):
            return repr(value)
        return format(value, ".%df" % precision)
    if kind == _SPEC_GENERAL:
        if type(value) is not float:
            # CPython: 整数的通用精度格式直接 ValueError，计数器侧即 error
            if type(value) is int or type(value) is bool:
                raise ValueError("Precision not allowed in integer format specifier")
            raise TypeError("数值格式说明符不能用于字符串")
        if not math.isfinite(value):
            return repr(value)
        return format(value, ".%d" % precision)
    return budget.guard(format(value, ""))


# ---------------------------------------------------------------- 编译
class CompiledExpression:
    """编译结果：源码 + 校验后的求值函数。可跨线程/重复使用。"""

    __slots__ = ("source", "_run", "_referenced_names")

    def __init__(self, source: str,
                 run: Callable[[Callable[[str], Any]], Any],
                 referenced_names: frozenset[str] = frozenset()) -> None:
        self.source = source
        self._run = run
        self._referenced_names = referenced_names

    @property
    def referenced_names(self) -> frozenset[str]:
        """表达式里引用到的变量名（已排除函数表里的名字）。"""
        return self._referenced_names

    def evaluate(self, resolver: Any) -> Any:
        lookup = _as_resolver(resolver)

        def resolve(name: str) -> Any:
            value = lookup(name)
            if value is MISSING:
                raise VariableNotReady("变量 %r 当前没有值" % name)
            return _check_value(name, value)

        return self._run(resolve, _Budget())

    __call__ = evaluate

    def __repr__(self) -> str:  # pragma: no cover - 仅调试用
        return "CompiledExpression(%r)" % self.source


# 每个 builder 接收 (node, budget)，返回一个 resolve -> value 的闭包；
# 校验在编译期完成一次，求值期只剩纯计算。
_Builder = Callable[[ast.AST], Callable[[Callable[[str], Any], _Budget], Any]]


def _build_constant(node: ast.Constant) -> Callable[..., Any]:
    value = node.value
    if isinstance(value, bool) or value is None:
        pass
    elif isinstance(value, (int, float, str)):
        pass
    else:
        raise UnsupportedExpression(
            "常量 %r 不在允许范围（int/float/str/bool/None）" % (value,))
    def run(resolve: Callable[[str], Any], budget: _Budget) -> Any:
        budget.spend()
        return value

    return run


def _build_name(node: ast.Name) -> Callable[..., Any]:
    name = node.id

    def run(resolve: Callable[[str], Any], budget: _Budget) -> Any:
        budget.spend()
        return resolve(name)

    return run


def _build_binop(node: ast.BinOp) -> Callable[..., Any]:
    op = _BINARY_OPS[type(node.op)]
    left_fn = _build(node.left)
    right_fn = _build(node.right)
    is_pow = isinstance(node.op, ast.Pow)
    is_mult = isinstance(node.op, ast.Mult)

    def run(resolve: Callable[[str], Any], budget: _Budget) -> Any:
        budget.spend()
        left = left_fn(resolve, budget)
        right = right_fn(resolve, budget)
        if is_pow:
            _check_pow(left, right)
        elif is_mult:
            _check_repeat(left, right)
        return budget.guard(op(left, right))

    return run


def _check_pow(base: Any, exponent: Any) -> None:
    if type(base) is int and type(exponent) is int and exponent > 0:
        if base.bit_length() * exponent > MAX_INT_BITS:
            raise BudgetExceeded(
                "表达式超出求值预算：乘方结果位宽超过 %d" % MAX_INT_BITS)


def _check_repeat(left: Any, right: Any) -> None:
    if type(left) is str and type(right) is int and right > 0:
        if len(left) * right > MAX_STRING_LENGTH:
            raise BudgetExceeded(
                "表达式超出求值预算：字符串长度超过 %d" % MAX_STRING_LENGTH)
    elif type(right) is str and type(left) is int and left > 0:
        if len(right) * left > MAX_STRING_LENGTH:
            raise BudgetExceeded(
                "表达式超出求值预算：字符串长度超过 %d" % MAX_STRING_LENGTH)
    elif (type(left) in (list, tuple) and type(right) is int and right > 0) or (
            type(right) in (list, tuple) and type(left) is int and left > 0):
        count = right if type(left) in (list, tuple) else left
        seq = left if type(left) in (list, tuple) else right
        if len(seq) * count > MAX_SEQUENCE_LENGTH:
            raise BudgetExceeded(
                "表达式超出求值预算：序列长度超过 %d" % MAX_SEQUENCE_LENGTH)


def _build_boolop(node: ast.BoolOp) -> Callable[..., Any]:
    parts = [_build(value) for value in node.values]
    is_and = isinstance(node.op, ast.And)

    def run(resolve: Callable[[str], Any], budget: _Budget) -> Any:
        budget.spend()
        value = parts[0](resolve, budget)
        for part in parts[1:]:
            if (not value) if is_and else value:
                # 与 Python 一致：and/or 返回操作数本身，而非 bool
                return value
            value = part(resolve, budget)
        return value

    return run


def _build_compare(node: ast.Compare) -> Callable[..., Any]:
    first_fn = _build(node.left)
    pairs = [(_COMPARE_OPS[type(op)], _build(comp))
             for op, comp in zip(node.ops, node.comparators)]

    def run(resolve: Callable[[str], Any], budget: _Budget) -> Any:
        budget.spend()
        left = first_fn(resolve, budget)
        for compare, right_fn in pairs:
            right = right_fn(resolve, budget)
            if not compare(left, right):
                return False
            left = right
        return True

    return run


def _build_ifexp(node: ast.IfExp) -> Callable[..., Any]:
    test_fn = _build(node.test)
    body_fn = _build(node.body)
    else_fn = _build(node.orelse)

    def run(resolve: Callable[[str], Any], budget: _Budget) -> Any:
        budget.spend()
        if test_fn(resolve, budget):
            return body_fn(resolve, budget)
        return else_fn(resolve, budget)

    return run


def _build_unaryop(node: ast.UnaryOp) -> Callable[..., Any]:
    op = _UNARY_OPS[type(node.op)]
    operand_fn = _build(node.operand)

    def run(resolve: Callable[[str], Any], budget: _Budget) -> Any:
        budget.spend()
        return budget.guard(op(operand_fn(resolve, budget)))

    return run


def _build_call(node: ast.Call) -> Callable[..., Any]:
    if node.keywords:
        raise UnsupportedExpression("函数调用不允许关键字实参")
    for arg in node.args:
        if isinstance(arg, ast.Starred):
            raise UnsupportedExpression("函数调用不允许 *args 展开")
    args_fns = [_build(arg) for arg in node.args]

    if isinstance(node.func, ast.Name):
        name = node.func.id
        function = FUNCTION_TABLE.get(name)
        if function is None:
            raise UnsupportedExpression(
                "函数 %r 不在白名单（可用：%s）"
                % (name, ", ".join(sorted(FUNCTION_TABLE))))

        def run(resolve: Callable[[str], Any], budget: _Budget) -> Any:
            budget.spend()
            args = [arg(resolve, budget) for arg in args_fns]
            return budget.guard(function(*args))

        return run

    if isinstance(node.func, ast.Attribute):
        method = node.func.attr
        if method.startswith("_"):
            raise UnsupportedExpression("方法名 %r 不允许以下划线开头" % method)
        if method not in _METHOD_NAMES:
            raise UnsupportedExpression(
                "方法 %r 不在白名单（可用：%s）"
                % (method, ", ".join(sorted(_METHOD_NAMES))))
        receiver_fn = _build(node.func.value)

        def run_method(resolve: Callable[[str], Any], budget: _Budget) -> Any:
            budget.spend()
            receiver = receiver_fn(resolve, budget)
            function = METHOD_TABLE.get((type(receiver), method))
            if function is None:
                raise UnsupportedExpression(
                    "类型 %s 不支持方法 %r" % (type(receiver).__name__, method))
            args = [arg(resolve, budget) for arg in args_fns]
            if method in _WIDTH_METHODS and args:
                width = args[0]
                if type(width) is int and width > MAX_STRING_LENGTH:
                    raise BudgetExceeded(
                        "表达式超出求值预算：字符串长度超过 %d" % MAX_STRING_LENGTH)
            return budget.guard(function(receiver, *args))

        return run_method

    raise UnsupportedExpression("只允许调用白名单函数或白名单方法")


def _spec_from_ast(spec: ast.JoinedStr | None) -> tuple[str, int]:
    if spec is None:
        return "", 0
    if not isinstance(spec, ast.JoinedStr):
        raise UnsupportedExpression("f-string 格式说明符结构非法")
    chunks = []
    for part in spec.values:
        if isinstance(part, ast.Constant) and type(part.value) is str:
            chunks.append(part.value)
        else:
            raise UnsupportedExpression(
                "f-string 格式说明符只允许字面量，不允许嵌套替换域")
    return _normalize_format_spec("".join(chunks))


def _build_joinedstr(node: ast.JoinedStr) -> Callable[..., Any]:
    parts: list[tuple[Callable[..., Any] | None, Any]] = []
    for part in node.values:
        if isinstance(part, ast.Constant) and type(part.value) is str:
            parts.append((None, part.value))
            continue
        if not isinstance(part, ast.FormattedValue):
            raise UnsupportedExpression("f-string 结构非法")
        if part.conversion != -1:
            raise UnsupportedExpression(
                "f-string 不允许 !r/!s/!a 转换符（隐式 str() 不得换成 repr）")
        kind, precision = _spec_from_ast(part.format_spec)
        parts.append((_build(part.value), (kind, precision)))

    def run(resolve: Callable[[str], Any], budget: _Budget) -> Any:
        budget.spend()
        chunks = []
        for function, spec in parts:
            if function is None:
                chunks.append(spec)
            else:
                value = function(resolve, budget)
                chunks.append(_format_value(value, spec[0], spec[1], budget))
        return budget.guard("".join(chunks))

    return run


def _build_sequence(node: ast.List | ast.Tuple) -> Callable[..., Any]:
    if any(isinstance(item, ast.Starred) for item in node.elts):
        raise UnsupportedExpression("序列字面量不允许 * 展开")
    items = [_build(item) for item in node.elts]
    factory = list if isinstance(node, ast.List) else tuple
    limit = MAX_SEQUENCE_LENGTH

    def run(resolve: Callable[[str], Any], budget: _Budget) -> Any:
        budget.spend()
        if len(items) > limit:
            raise BudgetExceeded(
                "表达式超出求值预算：序列长度超过 %d" % limit)
        return factory(item(resolve, budget) for item in items)

    return run


# 节点白名单：不在表里的 ast 节点一律拒绝。
_BUILDERS: dict[type, _Builder] = {
    ast.Constant: _build_constant,
    ast.Name: _build_name,
    ast.BinOp: _build_binop,
    ast.BoolOp: _build_boolop,
    ast.Compare: _build_compare,
    ast.IfExp: _build_ifexp,
    ast.UnaryOp: _build_unaryop,
    ast.Call: _build_call,
    ast.JoinedStr: _build_joinedstr,
    ast.List: _build_sequence,
    ast.Tuple: _build_sequence,
}


def _build(node: ast.AST) -> Callable[[Callable[[str], Any], _Budget], Any]:
    builder = _BUILDERS.get(type(node))
    if builder is None:
        raise UnsupportedExpression(
            "语法 %s 不在白名单" % type(node).__name__)
    return builder(node)


def _collect_names(tree: ast.AST) -> frozenset[str]:
    """静态收集表达式引用到的变量名，排除函数表里的名字。

    f-string 里的 `FormattedValue.value` 会被 `ast.walk` 一并扫到，
    所以 `f'{left}@{left_s:.3f}'` 能收集出 `left` 与 `left_s`。
    """
    names = set()
    for node in ast.walk(tree):
        if type(node) is ast.Name and node.id not in FUNCTION_TABLE:
            names.add(node.id)
    return frozenset(names)


def _compile(source: str) -> CompiledExpression:
    if not isinstance(source, str):
        raise TypeError("表达式必须是字符串")
    if len(source.encode("utf-8")) > MAX_SOURCE_BYTES:
        raise UnsupportedExpression(
            "表达式超过 %d 字节" % MAX_SOURCE_BYTES)
    try:
        tree = ast.parse(source, "<safe_eval>", mode="eval")
    except SyntaxError as error:
        raise UnsupportedExpression("语法错误：%s" % error.msg) from error
    run = _build(tree.body)
    return CompiledExpression(source, run, _collect_names(tree))


@lru_cache(maxsize=256)
def compile_expression(source: str) -> CompiledExpression:
    """解析并校验表达式，结果按源码字符串缓存（AST 不可变，可安全复用）。"""
    return _compile(source)


def referenced_names(source: str) -> frozenset[str]:
    """表达式引用到的变量名集合（结果随编译缓存一起复用）。"""
    return compile_expression(source).referenced_names


def evaluate(expression: str | CompiledExpression, resolver: Any) -> Any:
    """求值入口。resolver 是 name -> value 的回调（也接受映射）。"""
    compiled = (expression if isinstance(expression, CompiledExpression)
                else compile_expression(expression))
    return compiled.evaluate(resolver)


def safe_eval(source: str, extra_globals: Mapping[str, Any] | None = None) -> Any:
    """兼容旧签名：safe_eval(表达式, 命名空间字典)。

    旧实现的参数名是 extra_globals，这里保留以避免位置/关键字调用失效。
    """
    return evaluate(source, {} if extra_globals is None else extra_globals)
