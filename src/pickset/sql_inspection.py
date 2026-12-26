"""利用者が書いた SQL 式を sqlglot で調べる。入力の検査が使う。pickset の中で import するのは `dialect` だけである。"""

from dataclasses import dataclass

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from pickset.dialect import DIALECT


class ExpressionParseError(Exception):
    """SQL 式をパースできなかった。"""


@dataclass(frozen=True)
class MetricExpressionInfo:
    columns: tuple[tuple[str | None, str], ...]
    has_aggregate: bool


def reference_token(table: str | None, column: str) -> str:
    """`inspect_metric_expression` が返す列を、参照トークンの形（`<テーブル>.<列>` か `<列>`）に戻す。"""
    return f"{table}.{column}" if table is not None else column


def inspect_metric_expression(expression: str) -> MetricExpressionInfo:
    """メトリック式が参照する列（テーブル修飾, 列名）と、集約関数を含むかを返す。

    式は1つの文で、`SELECT` などの問い合わせを含まないものに限る。それ以外は ExpressionParseError にする。
    """
    try:
        # 末尾の `;` が作る空の文は数えない
        statements = [statement for statement in sqlglot.parse(expression, dialect=DIALECT) if statement is not None]
    except SqlglotError as error:
        raise ExpressionParseError(str(error)) from error
    if len(statements) != 1:
        raise ExpressionParseError(f"メトリック式は1つの文にします（{len(statements)} 個あります）")
    tree = statements[0]
    if tree.find(exp.Query) is not None:
        raise ExpressionParseError("メトリック式に問い合わせ（SELECT など）は書けません")
    columns = tuple((column.table or None, column.name) for column in tree.find_all(exp.Column))
    return MetricExpressionInfo(columns, tree.find(exp.AggFunc) is not None)


def check_condition_syntax(expression: str) -> None:
    """条件式として構文が正しいかを確かめる。意味と型は検査しない。"""
    try:
        sqlglot.parse_one(expression, into=exp.Condition, dialect=DIALECT)
    except SqlglotError as error:
        raise ExpressionParseError(str(error)) from error
