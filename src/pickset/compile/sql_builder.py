"""sqlglot の式を組み立てる。値の式、op の条件式、`AND` / `OR` の連結を作る。renderer が使う。"""

import datetime
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import assert_never

import sqlglot
from sqlglot import exp

from pickset.datatypes import DATE_DATATYPES, is_iso_date, is_iso_datetime
from pickset.dialect import DIALECT
from pickset.segment_spec.spec import FieldValue, RelativeDate, Value


@dataclass(frozen=True)
class MetricAggregate:
    """列を置き換えたメトリック式と、メトリック列の名前を決める材料。

    `function`・`distinct`・`physical_column` は `identifiers.metric_column_name` に渡す。
    「最初」は前順で辿った順である。
    """

    # 列を置き換えたメトリック式
    expression: exp.Expr
    # 最初の集約関数の名前（小文字）
    function: str
    # その集約関数に `DISTINCT` があるか
    distinct: bool
    # その集約関数の中の最初の列の物理名。`COUNT(*)` は列を持たないので `None` になる
    physical_column: str | None


def metric_aggregate(expression: str, column_for: Callable[[str | None, str], exp.Column]) -> MetricAggregate:
    """メトリック式の列を `column_for(テーブル修飾, 列名)` で置き換え、名前を決める材料と一緒に返す。

    `sql-generation.md`「5. 集約サブセグメント」の「メトリック式」に従う。
    """
    tree = sqlglot.parse_one(expression, dialect=DIALECT)
    replaced = tree.transform(
        lambda node: column_for(node.table or None, node.name) if isinstance(node, exp.Column) else node
    )
    aggregate = next(replaced.find_all(exp.AggFunc, bfs=False), None)
    # semantic model の検査12が、メトリック式に集約関数があることを保証する
    assert aggregate is not None, f"メトリック式 {expression} に集約関数がありません"
    first_column = next(aggregate.find_all(exp.Column, bfs=False), None)
    physical_column = first_column.name if first_column is not None else None
    return MetricAggregate(
        expression=replaced,
        function=aggregate.sql_name().lower(),
        distinct=isinstance(aggregate.this, exp.Distinct),
        physical_column=physical_column,
    )


def parse_condition(expression: str) -> exp.Expr:
    """条件式をパースする。構文はセグメント仕様の検査（Stage 1）で確かめ済みである。"""
    return sqlglot.parse_one(expression, into=exp.Condition, dialect=DIALECT)


def column(alias: str, physical_column: str) -> exp.Column:
    return exp.column(physical_column, table=alias)


def value_expression(value: Value, left_datatype: str) -> exp.Expr:
    """右辺の値を SQL の式にする（`sql-generation.md`「7. 述語とopの対応表」「8. 時点式と絶対日付」）。

    値の型で描き分ける。多くはリテラルだが、`RelativeDate` は `CURRENT_DATE ± INTERVAL` の式になる。
    日付系の左辺に対する文字列は、`YYYY-MM-DD` なら日付、時刻を含む ISO 8601 なら日時にする。
    `FieldValue` と `None` とタプルは扱わない。呼び出し側で列やリストにする。
    """
    match value:
        case bool():
            return exp.Boolean(this=value)
        case int() | float():
            return exp.Literal.number(value)
        case str():
            if left_datatype in DATE_DATATYPES and is_iso_date(value):
                return exp.cast(exp.Literal.string(value), "DATE")
            if left_datatype in DATE_DATATYPES and is_iso_datetime(value):
                return exp.cast(exp.Literal.string(value), "TIMESTAMP")
            return exp.Literal.string(value)
        case datetime.datetime():
            return exp.cast(exp.Literal.string(value.isoformat()), "TIMESTAMP")
        case datetime.date():
            return exp.cast(exp.Literal.string(value.isoformat()), "DATE")
        case RelativeDate(offset=offset):
            today = exp.CurrentDate()
            if offset == 0:
                return today
            interval = exp.Interval(this=exp.Literal.string(str(abs(offset))), unit=exp.var("DAY"))
            if offset < 0:
                return exp.Sub(this=today, expression=interval)
            return exp.Add(this=today, expression=interval)
        case FieldValue() | tuple() | None:
            # 呼び出し側が列やリストにしてから渡す
            raise AssertionError(f"value_expression では描画しない値です: {value!r}")
        case _:
            assert_never(value)


_COMPARISONS: dict[str, type[exp.Binary]] = {
    "eq": exp.EQ,
    "ne": exp.NEQ,
    "lt": exp.LT,
    "lte": exp.LTE,
    "gt": exp.GT,
    "gte": exp.GTE,
    "like": exp.Like,
    "ilike": exp.ILike,
}


def predicate_condition(
    op: str, left: exp.Expr, right: exp.Expr | tuple[exp.Expr, ...] | None
) -> exp.Expr:
    """op と左辺・右辺から条件式を作る（`sql-generation.md`「7. 述語とopの対応表」）。"""
    if op in _COMPARISONS:
        assert isinstance(right, exp.Expr), f"op {op} の右辺は1つの式です"
        return _COMPARISONS[op](this=left, expression=right)
    match op:
        case "in" | "not_in":
            assert isinstance(right, tuple), f"op {op} の右辺は式のタプルです"
            membership = exp.In(this=left, expressions=list(right))
            return membership if op == "in" else exp.Not(this=membership)
        case "is_null":
            return exp.Is(this=left, expression=exp.Null())
        case "is_not_null":
            return exp.Not(this=exp.Is(this=left, expression=exp.Null()))
        case "is_empty":
            return exp.EQ(this=left, expression=exp.Literal.string(""))
        case "is_not_empty":
            return exp.NEQ(this=left, expression=exp.Literal.string(""))
        case _:
            # 述語と having の op はセグメント仕様の検査3、on の op は semantic model の検査3で確かめ済み
            raise AssertionError(f"未知の op です: {op}")


def and_all(conditions: Sequence[exp.Expr]) -> exp.Expr:
    """条件を `AND` で左から組む。`OR` の子だけを括弧で包む。"""
    wrapped = [exp.Paren(this=condition) if isinstance(condition, exp.Or) else condition for condition in conditions]
    return _fold(exp.And, wrapped)


def or_all(conditions: Sequence[exp.Expr]) -> exp.Expr:
    """条件を `OR` で左から組む。`AND` は `OR` より強く結びつくので、子は包まない。"""
    return _fold(exp.Or, list(conditions))


def _fold(connective: type[exp.Connector], conditions: list[exp.Expr]) -> exp.Expr:
    if not conditions:
        raise ValueError("条件が1つもありません")
    result = conditions[0]
    for condition in conditions[1:]:
        result = connective(this=result, expression=condition)
    return result
