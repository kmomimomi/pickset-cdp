"""集約の where から population へ一側に辿る形（A）と、intersect で分ける形（B）を突き合わせる。

segment-spec.md の Reachable Fields の Important Notes が書く条件を確かめる。
having が 0 行キーで真にならないとき、A と B は同じ集合を返す。
真になるとき、A は B に「移した部分が真にならない会員すべて」を足した集合を返す。
"""

import itertools
import random

import duckdb
import pytest
from conftest import FIXTURES, segment

from pickset import tasks
from pickset.yaml_loader import load_yaml_file

MODEL = load_yaml_file(FIXTURES / "same_set/semantic_model.yaml")
SEEDS = range(3)

# 名前: (A の where に入れる形, B の属性サブセグメントの where, 移した部分が真になる会員を選ぶ SQL)
MOVED = {
    "tier": (
        {"kind": "predicate", "field": "dim_members.MEMBERSHIP_TIER", "op": "eq", "value": "GOLD"},
        {"kind": "predicate", "field": "MEMBERSHIP_TIER", "op": "eq", "value": "GOLD"},
        "SELECT MEMBER_ID FROM warehouse.dim_members WHERE MEMBERSHIP_TIER = 'GOLD'",
    ),
    "or_region": (
        {"kind": "or", "nodes": [
            {"kind": "predicate", "field": "dim_members.MEMBERSHIP_TIER", "op": "eq", "value": "GOLD"},
            {"kind": "predicate", "field": "dim_prefecture.REGION", "op": "eq", "value": "KANTO"},
        ]},
        {"kind": "or", "nodes": [
            {"kind": "predicate", "field": "MEMBERSHIP_TIER", "op": "eq", "value": "GOLD"},
            {"kind": "predicate", "field": "dim_prefecture.REGION", "op": "eq", "value": "KANTO"},
        ]},
        "SELECT m.MEMBER_ID FROM warehouse.dim_members AS m"
        " LEFT JOIN warehouse.dim_prefecture AS p USING (PREFECTURE_ID)"
        " WHERE m.MEMBERSHIP_TIER = 'GOLD' OR p.REGION = 'KANTO'",
    ),
    "not_tier": (
        {"kind": "not", "node": {"kind": "predicate", "field": "dim_members.MEMBERSHIP_TIER", "op": "eq", "value": "GOLD"}},
        {"kind": "not", "node": {"kind": "predicate", "field": "MEMBERSHIP_TIER", "op": "eq", "value": "GOLD"}},
        "SELECT MEMBER_ID FROM warehouse.dim_members WHERE NOT (MEMBERSHIP_TIER = 'GOLD')",
    ),
}
REMAINING = {
    "fact_orders": {"kind": "predicate", "field": "AMOUNT", "op": "gt", "value": 10000},
    "fact_order_lines": {"kind": "predicate", "field": "QTY", "op": "gte", "value": 2},
}
COMPARE = {"eq": int.__eq__, "ne": int.__ne__, "lt": int.__lt__, "lte": int.__le__, "gt": int.__gt__, "gte": int.__ge__}


def _havings():
    """(dataset, having, 0 行キーで真になるか) を並べる。"""
    defaults = {"order_count": 0, "order_amount": 0, "item_count": 0,
                "order_count_no_default": None, "item_count_no_default": None, "order_count_default_5": 5}
    for name, default in defaults.items():
        dataset = "fact_order_lines" if name.startswith("item") else "fact_orders"
        for op, value in itertools.product(COMPARE, [0, 1, 3, 5, 15000]):
            true_on_zero_rows = default is not None and COMPARE[op](default, value)
            yield pytest.param(dataset, {"kind": "metric", "name": name, "op": op, "value": value}, true_on_zero_rows,
                               id=f"{name}-{op}-{value}")
    for expression in ["COUNT(*) >= 2", "COUNT(*) < 2", "SUM({{ AMOUNT }}) > 15000"]:
        for default in [None, True, False]:
            having = {"kind": "sql", "expression": expression}
            if default is not None:
                having["default_value"] = default
            yield pytest.param("fact_orders", having, default is True, id=f"sql-{expression}-{default}")


def _make_db(seed: int) -> duckdb.DuckDBPyConnection:
    r = random.Random(seed)
    c = duckdb.connect(":memory:")
    c.execute("CREATE SCHEMA warehouse")
    c.execute("CREATE TABLE warehouse.dim_members (MEMBER_ID VARCHAR, MEMBERSHIP_TIER VARCHAR, PREFECTURE_ID VARCHAR)")
    c.execute("CREATE TABLE warehouse.dim_prefecture (PREFECTURE_ID VARCHAR, REGION VARCHAR)")
    c.execute("CREATE TABLE warehouse.fact_orders (ORDER_ID VARCHAR, MEMBER_ID VARCHAR, ORDER_DATE DATE, CHANNEL VARCHAR, AMOUNT INTEGER)")
    c.execute("CREATE TABLE warehouse.fact_order_lines (LINE_ID VARCHAR, ORDER_ID VARCHAR, PRODUCT_ID VARCHAR, SALES_DATE DATE, QTY INTEGER, AMOUNT INTEGER)")
    c.execute("CREATE TABLE warehouse.dim_products (PRODUCT_ID VARCHAR, CATEGORY VARCHAR, PRICE INTEGER)")
    c.execute("CREATE TABLE warehouse.fact_shipments (SHIPMENT_ID VARCHAR, ORDER_ID VARCHAR, STATUS VARCHAR, SHIPPED_DATE DATE)")
    c.execute("INSERT INTO warehouse.dim_prefecture VALUES ('13', 'KANTO'), ('27', 'KANSAI'), ('99', NULL)")
    c.execute("INSERT INTO warehouse.dim_products VALUES ('P1', 'DVD', 1000)")
    tiers = ["GOLD", "SILVER", None]
    for m in range(12):
        # 先頭 3 人で GOLD・SILVER・NULL をそろえる。PREFECTURE_ID の '00' は dim_prefecture に無い
        tier = tiers[m] if m < 3 else r.choice(tiers)
        c.execute("INSERT INTO warehouse.dim_members VALUES (?, ?, ?)", [f"M{m}", tier, r.choice(["13", "27", "99", "00", None])])
    order_id = line_id = 0
    for m in range(14):  # M12 と M13 は dim_members に無い会員の注文
        for _ in range(r.randint(0, 4)):
            order_id += 1
            c.execute("INSERT INTO warehouse.fact_orders VALUES (?, ?, DATE '2026-01-01', ?, ?)",
                      [f"O{order_id}", f"M{m}", r.choice(["web", "store"]), r.choice([None, 3000, 8000, 12000, 20000])])
            for _ in range(r.randint(0, 3)):
                line_id += 1
                c.execute("INSERT INTO warehouse.fact_order_lines VALUES (?, ?, 'P1', DATE '2026-01-01', ?, 1000)",
                          [f"L{line_id}", f"O{order_id}", r.choice([None, 1, 2, 3])])
    return c


@pytest.fixture(scope="module")
def connections():
    return [_make_db(seed) for seed in SEEDS]


def _pair(dataset, having, moved, with_remaining):
    a_part, b_part, _ = MOVED[moved]
    a_where = {"kind": "and", "nodes": [REMAINING[dataset], a_part]} if with_remaining else a_part
    a = {"kind": "aggregate_subsegment", "dataset": dataset, "where": a_where, "having": having}
    b_aggregate = {"kind": "aggregate_subsegment", "dataset": dataset, "having": having}
    if with_remaining:
        b_aggregate["where"] = REMAINING[dataset]
    b = {"kind": "intersect", "nodes": [{"kind": "attribute_subsegment", "where": b_part}, b_aggregate]}
    return tasks.compile(MODEL, segment(a)), tasks.compile(MODEL, segment(b))


def _members(c, sql):
    return {row[0] for row in c.execute(sql).fetchall()}


@pytest.mark.parametrize(("dataset", "having", "true_on_zero_rows"), list(_havings()))
def test_same_set_iff_having_is_not_true_on_zero_rows(connections, dataset, having, true_on_zero_rows):
    for moved, with_remaining in itertools.product(MOVED, [True, False]):
        sql_a, sql_b = _pair(dataset, having, moved, with_remaining)
        for c in connections:
            a, b = _members(c, sql_a), _members(c, sql_b)
            if true_on_zero_rows:
                moved_not_true = _members(c, "SELECT MEMBER_ID FROM warehouse.dim_members") - _members(c, MOVED[moved][2])
                assert b <= a and a - b == moved_not_true, (moved, with_remaining)
            else:
                assert a == b, (moved, with_remaining)
