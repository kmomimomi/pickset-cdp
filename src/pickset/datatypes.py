"""datatype・cardinality・op の定数と、値や datatype の互換判定。

semantic model の datatype・cardinality・join 演算子と、セグメント仕様の op（`PREDICATE_OPS`・`HAVING_OPS`）を持つ。
"""

import math
from datetime import date, datetime
from typing import Any

DATATYPES = frozenset(
    {"String", "Integer", "Decimal", "Float", "Boolean", "Date", "Time", "DateTime", "DateTimeTz", "Opaque"}
)
CARDINALITIES = frozenset({"many_to_one", "one_to_many", "one_to_one"})
# to 側の行が、from 側の1行に対して高々1行になる cardinality。from から to へ辿るホップは、一側へのホップ（N:1）になる
TO_ONE_CARDINALITIES = frozenset({"many_to_one", "one_to_one"})
# from 側の行が、to 側の1行に対して高々1行になる cardinality。to から from へ辿るホップは、一側へのホップになる
FROM_ONE_CARDINALITIES = frozenset({"one_to_many", "one_to_one"})
JOIN_OPS = frozenset({"eq", "gt", "gte", "lt", "lte"})
# 日付系の datatype。relative_date を受け、ISO 8601 の文字列を日付・日時として扱う
DATE_DATATYPES = frozenset({"Date", "DateTime", "DateTimeTz"})


def is_iso_date(value: str) -> bool:
    """`YYYY-MM-DD` の日付文字列か。"""
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return len(value) == 10


def is_iso_datetime(value: str) -> bool:
    """ISO 8601 の日時文字列か。"""
    try:
        datetime.fromisoformat(value)
    except ValueError:
        return False
    return True


def scalar_compatible(value: Any, datatype: str) -> bool:
    """スカラー値が datatype と互換か。bool は int の、datetime は date のサブクラスなので先に判定する。"""
    if isinstance(value, bool):
        return datatype in ("Boolean", "Opaque")
    match datatype:
        case "String" | "Time":
            return isinstance(value, str)
        case "Integer":
            return isinstance(value, int)
        case "Decimal" | "Float":
            # NaN と無限大（YAML の `.nan` `.inf`）は SQL の数値リテラルにできない
            return isinstance(value, int) or (isinstance(value, float) and math.isfinite(value))
        case "Boolean":
            return False
        case "Date":
            if isinstance(value, datetime):
                return False
            return isinstance(value, date) or (isinstance(value, str) and is_iso_date(value))
        case "DateTime" | "DateTimeTz":
            return isinstance(value, date) or (
                isinstance(value, str) and (is_iso_date(value) or is_iso_datetime(value))
            )
        case "Opaque":
            return isinstance(value, str | int | float | date)
        case _:
            return False


_ORDERED_DATATYPES = frozenset({"Integer", "Decimal", "Float", "Date", "Time", "DateTime", "DateTimeTz", "String"})

# `segment-spec.md`「Predicate operators」。None は全型を許す。
PREDICATE_OPS: dict[str, frozenset[str] | None] = {
    "eq": None,
    "ne": None,
    "in": None,
    "not_in": None,
    "is_null": None,
    "is_not_null": None,
    "is_empty": frozenset({"String"}),
    "is_not_empty": frozenset({"String"}),
    "lt": _ORDERED_DATATYPES,
    "lte": _ORDERED_DATATYPES,
    "gt": _ORDERED_DATATYPES,
    "gte": _ORDERED_DATATYPES,
    "like": frozenset({"String"}),
    "ilike": frozenset({"String"}),
}

HAVING_OPS = frozenset({"eq", "ne", "lt", "lte", "gt", "gte"})

# `fields_compatible` の互換群。同じ群に入る datatype どうしを互換とみなす。
_COMPATIBLE_GROUPS = (
    frozenset({"Integer", "Decimal", "Float"}),
    frozenset({"Date", "DateTime", "DateTimeTz"}),
    frozenset({"String"}),
    frozenset({"Boolean"}),
    frozenset({"Time"}),
)


def fields_compatible(a: str, b: str) -> bool:
    """2つの field の datatype が比較できるか（`segment-spec.md` 検査13）。`Opaque` はどれとも互換。"""
    if "Opaque" in (a, b):
        return True
    return any(a in group and b in group for group in _COMPATIBLE_GROUPS)
