import datetime

from conftest import load_test_model, normalize, segment

from pickset import tasks


def _attr_sql(where):
    return tasks.compile(load_test_model(), segment({"kind": "attribute_subsegment", "where": where}))


def _p(f, op, v):
    return {"kind": "predicate", "field": f, "op": op, "value": v}


def test_single_quote_is_escaped():
    assert "= 'O''Neil'" in _attr_sql(_p("AGE_GROUP", "eq", "O'Neil"))


def test_no_and_on_stay_strings():
    sql = _attr_sql({"kind": "or", "nodes": [_p("AGE_GROUP", "eq", "no"), _p("AGE_GROUP", "eq", "on")]})
    assert "'no'" in sql and "'on'" in sql


def test_or_inside_and_is_parenthesized():
    a, b, c = (_p("AGE_GROUP", "eq", v) for v in ("A", "B", "C"))
    sql = normalize(_attr_sql({"kind": "and", "nodes": [{"kind": "or", "nodes": [a, b]}, c]}))
    assert "(\n" in sql.split("WHERE")[1]


def test_and_inside_or_is_not_parenthesized():
    a, b, c = (_p("AGE_GROUP", "eq", v) for v in ("A", "B", "C"))
    sql = normalize(_attr_sql({"kind": "or", "nodes": [{"kind": "and", "nodes": [a, b]}, c]}))
    assert "(" not in sql.split("WHERE")[1].split(")\nSELECT")[0]


def test_iso_string_on_string_field_is_not_cast():
    assert "CAST" not in _attr_sql(_p("AGE_GROUP", "eq", "2026-08-13"))


def test_datetime_value_is_cast_to_timestamp():
    assert "CAST('2026-08-13T10:00:00' AS TIMESTAMP)" in _attr_sql(
        _p("LAST_LOGIN_AT", "gte", datetime.datetime(2026, 8, 13, 10)))


def test_output_keeps_physical_case_and_quotes():
    assert '"p"."AGE_GROUP"' in _attr_sql(_p("AGE_GROUP", "eq", "40代"))


def test_caller_dict_is_not_mutated():
    model = load_test_model()
    doc = segment({"kind": "attribute_subsegment", "where": _p("AGE_GROUP", "in", ["40代"])})
    before = repr((model, doc))
    tasks.compile(model, doc)
    assert repr((model, doc)) == before


def test_iso_datetime_string_is_cast_to_timestamp():
    assert "CAST('2026-08-13T10:00:00' AS TIMESTAMP)" in _attr_sql(_p("LAST_LOGIN_AT", "gte", "2026-08-13T10:00:00"))


def test_iso_datetime_string_with_offset_is_cast_to_timestamp():
    assert "CAST('2026-08-13T10:00:00+09:00' AS TIMESTAMP)" in _attr_sql(
        _p("ACCOUNT_CREATED_AT", "gte", "2026-08-13T10:00:00+09:00"))


def test_physical_column_names_are_used_everywhere():
    m = load_test_model()
    sm = m["semantic_model"][0]
    progress = next(d for d in sm["datasets"] if d["id"] == "fact_rental_progress")
    for f in progress["fields"]:
        if f["name"] in ("MEMBER_ID", "RENTAL_ID", "RENTAL_DATE"):
            f["expression"] = f["name"] + "_COL"
    sql = tasks.compile(m, segment({
        "kind": "aggregate_subsegment", "dataset": "fact_rental_progress",
        "where": _p("RENTAL_DATE", "gt", "2026-01-01"),
        "having": {"kind": "metric", "name": "rental_count", "op": "gte", "value": 1}}))
    for s in ('"key_MEMBER_ID_COL"', '"count_RENTAL_ID_COL"', '_main"."RENTAL_DATE_COL"', 'GROUP BY'):
        assert s in sql
    assert '"RENTAL_ID"' not in sql


def test_metric_without_default_has_no_coalesce():
    sql = tasks.compile(load_test_model(), segment({
        "kind": "aggregate_subsegment", "dataset": "fact_rental_progress",
        "having": {"kind": "metric", "name": "last_rental_date", "op": "lt",
                   "value": {"kind": "relative_date", "offset": -365, "unit": "day"}}}))
    assert "COALESCE" not in sql and "INTERVAL '365' DAY" in sql


def test_duplicate_subsegment_is_defined_once():
    g1 = {"kind": "attribute_subsegment", "where": _p("AGE_GROUP", "eq", "40代")}
    gold = {"kind": "attribute_subsegment", "where": _p("MEMBERSHIP_TIER", "eq", "GOLD")}
    sql = tasks.compile(load_test_model(), segment({"kind": "union", "nodes": [
        {"kind": "intersect", "nodes": [g1, gold]}, {"kind": "except", "nodes": [g1, gold]}]}))
    assert sql.count('"s_attr_39abe67f" AS (') == 1
    assert sql.count('FROM "s_attr_39abe67f"') == 2


def test_join_order_is_key_path_then_where_then_metric():
    sql = tasks.compile(load_test_model(), segment({
        "kind": "aggregate_subsegment", "dataset": "fact_rental_lines",
        "where": _p("dim_titles.CATEGORY", "eq", "DVD"),
        "having": {"kind": "metric", "name": "rental_line_price_total", "op": "gte", "value": 1}}))
    i_key = sql.index('"warehouse"."fact_rental_progress" AS')
    i_where = sql.index('"warehouse"."dim_titles" AS')
    i_metric = sql.index('"warehouse"."dim_titles_history" AS')
    assert i_key < i_where < i_metric


def test_atom_mixing_base_and_to_many_goes_inside_exists():
    sql = normalize(tasks.compile(load_test_model(), segment({
        "kind": "aggregate_subsegment", "dataset": "fact_rental_progress",
        "where": {"kind": "predicate", "field": "RENTAL_DATE", "op": "lt",
                  "value": {"kind": "field", "name": "dim_titles_history.VALID_TO"}},
        "having": {"kind": "metric", "name": "rental_count", "op": "gte", "value": 1}})))
    inner = sql.split("EXISTS(")[1]
    assert '_main"."rental_date" < "dim_titles_history_' in inner
    assert 'LEFT JOIN "warehouse"."dim_titles_history"' in inner


def test_or_body_inside_exists_is_parenthesized():
    sql = normalize(tasks.compile(load_test_model(), segment({
        "kind": "aggregate_subsegment", "dataset": "fact_rental_progress",
        "where": {"kind": "or", "nodes": [
            {"kind": "predicate", "field": "RENTAL_DATE", "op": "lt",
             "value": {"kind": "field", "name": "dim_titles_history.VALID_TO"}},
            {"kind": "predicate", "field": "dim_titles.CATEGORY", "op": "eq", "value": "DVD"}]},
        "having": {"kind": "metric", "name": "rental_count", "op": "gte", "value": 1}})))
    inner_where = sql.split("EXISTS(")[1].split("WHERE")[1]
    assert '"rental_id"\n          AND (\n' in inner_where


def test_escape_hatch_text_outside_tags_is_kept():
    assert "CURRENT_DATE - 90" in _attr_sql({"kind": "sql", "expression": "{{ LAST_LOGIN_AT }} >= CURRENT_DATE - 90"})


def test_negated_escape_hatch_is_wrapped_in_not():
    sql = _attr_sql({"kind": "not", "node": {"kind": "sql", "expression": "{{ LAST_LOGIN_AT }} >= CURRENT_DATE - 90"}})
    assert "NOT (" in sql


def test_having_sql_without_tags_uses_flag():
    sql = tasks.compile(load_test_model(), segment({
        "kind": "aggregate_subsegment", "dataset": "fact_rental_progress",
        "having": {"kind": "sql", "expression": "COUNT(*) >= 3"}}))
    assert 'AS "flag"' in sql


def test_metric_column_name_comes_from_first_aggregate_and_its_first_column():
    model = load_test_model()
    metric = next(x for x in model["semantic_model"][0]["metrics"] if x["name"] == "rental_count")
    metric["expression"] = (
        "MAX(fact_rental_progress.RETURN_DATE - fact_rental_progress.RENTAL_DATE)"
        " + COUNT(fact_rental_progress.RENTAL_ID)"
    )
    sql = tasks.compile(model, segment({
        "kind": "aggregate_subsegment", "dataset": "fact_rental_progress",
        "having": {"kind": "metric", "name": "rental_count", "op": "gte", "value": 1}}))
    assert 'AS "max_RETURN_DATE"' in sql
    assert '"count_RENTAL_ID"' not in sql
