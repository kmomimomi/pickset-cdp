import copy

import duckdb
import pytest
from conftest import FIXTURES, golden_ids, load_golden, load_test_model, segment

from pickset import tasks
from pickset.yaml_loader import load_yaml_file


@pytest.fixture(scope="module")
def connection():
    c = duckdb.connect(":memory:")
    c.execute((FIXTURES / "duckdb/schema.sql").read_text(encoding="utf-8"))
    c.execute((FIXTURES / "duckdb/data-common.sql").read_text(encoding="utf-8"))
    return c


@pytest.mark.parametrize("gid", golden_ids())
def test_generated_sql_runs(connection, gid):
    sql = tasks.compile(load_test_model(), load_golden(gid))
    rows = connection.execute(sql).fetchall()
    assert len(rows) == len(set(rows))  # population_key の重複なし集合


# segment-spec.md の Escape Hatches。field の name を QUANTITY、expression を QTY にしたモデルで、
# タグの外側の名前が書き換わらないことを確かめる。サブクエリの中は物理名でだけ実行が通る
_ESCAPE_HATCH_SUBQUERY_SQL = "(SELECT MIN(l.{column}) FROM warehouse.fact_order_lines AS l WHERE l.ORDER_ID = {{{{ ORDER_ID }}}})"
_ESCAPE_HATCH_NAMES = {
    "where_subquery": lambda column: {
        "kind": "aggregate_subsegment", "dataset": "fact_orders",
        "where": {"kind": "sql", "expression": _ESCAPE_HATCH_SUBQUERY_SQL.format(column=column) + " >= 3"},
        "having": {"kind": "metric", "name": "order_count", "op": "gte", "value": 1},
    },
    "having_subquery": lambda column: {
        "kind": "aggregate_subsegment", "dataset": "fact_orders",
        "having": {"kind": "sql", "expression":
                   f"COUNT({{{{ ORDER_ID }}}}) >= (SELECT MIN(l.{column}) FROM warehouse.fact_order_lines AS l)"},
    },
    "outer_column_without_tag": lambda column: {
        "kind": "aggregate_subsegment", "dataset": "fact_order_lines",
        "where": {"kind": "sql", "expression": f"{column} >= 2"},
        "having": {"kind": "metric", "name": "item_count", "op": "gte", "value": 3},
    },
}


def _model_with_quantity_name() -> dict:
    model = copy.deepcopy(load_yaml_file(FIXTURES / "same_set/semantic_model.yaml"))
    for dataset in model["semantic_model"][0]["datasets"]:
        for field in dataset["fields"]:
            if dataset["id"] == "fact_order_lines" and field["name"] == "QTY":
                field["name"] = "QUANTITY"
    for metric in model["semantic_model"][0]["metrics"]:
        metric["expression"] = metric["expression"].replace("fact_order_lines.QTY", "fact_order_lines.QUANTITY")
    return model


@pytest.fixture(scope="module")
def order_connection():
    c = duckdb.connect(":memory:")
    c.execute("CREATE SCHEMA warehouse")
    c.execute("CREATE TABLE warehouse.dim_members (MEMBER_ID VARCHAR, MEMBERSHIP_TIER VARCHAR, PREFECTURE_ID VARCHAR)")
    c.execute("CREATE TABLE warehouse.dim_prefecture (PREFECTURE_ID VARCHAR, REGION VARCHAR)")
    c.execute("CREATE TABLE warehouse.fact_orders (ORDER_ID VARCHAR, MEMBER_ID VARCHAR, ORDER_DATE DATE, CHANNEL VARCHAR, AMOUNT INTEGER)")
    c.execute("CREATE TABLE warehouse.fact_order_lines (LINE_ID VARCHAR, ORDER_ID VARCHAR, PRODUCT_ID VARCHAR, SALES_DATE DATE, QTY INTEGER, AMOUNT INTEGER)")
    c.execute("CREATE TABLE warehouse.dim_products (PRODUCT_ID VARCHAR, CATEGORY VARCHAR, PRICE INTEGER)")
    c.execute("CREATE TABLE warehouse.fact_shipments (SHIPMENT_ID VARCHAR, ORDER_ID VARCHAR, STATUS VARCHAR, SHIPPED_DATE DATE)")
    return c


@pytest.mark.parametrize("shape", _ESCAPE_HATCH_NAMES)
def test_escape_hatch_outside_tags_runs_with_physical_name(order_connection, shape):
    sql = tasks.compile(_model_with_quantity_name(), segment(_ESCAPE_HATCH_NAMES[shape]("QTY")))
    order_connection.execute(sql).fetchall()


@pytest.mark.parametrize("shape", _ESCAPE_HATCH_NAMES)
def test_escape_hatch_outside_tags_fails_at_run_time_with_field_name(order_connection, shape):
    sql = tasks.compile(_model_with_quantity_name(), segment(_ESCAPE_HATCH_NAMES[shape]("QUANTITY")))
    with pytest.raises(duckdb.BinderException):
        order_connection.execute(sql).fetchall()
