import pytest
from conftest import load_test_model, segment

from pickset.compile.resolved import ResolvedAggregateSubsegment
from pickset.compile.resolver import resolve_segment
from pickset.errors import ValidationError
from pickset.segment_spec.parser import parse_segment
from pickset.semantic_model.parser import parse_semantic_model
from pickset.yaml_loader import load_yaml_text


def _p(field, op, **kw): return {"kind": "predicate", "field": field, "op": op, **kw}
def _attr(where): return {"kind": "attribute_subsegment", "where": where}
def _agg(dataset, where=None, metric="rental_count"):
    n = {"kind": "aggregate_subsegment", "dataset": dataset,
         "having": {"kind": "metric", "name": metric, "op": "gte", "value": 1}}
    if where: n["where"] = where
    return n
def _f(name): return {"kind": "field", "name": name}

def _resolve(doc):
    model, graph = parse_semantic_model(load_test_model())
    return resolve_segment(parse_segment(doc), model, graph)

CASES = [
    ("N5a", segment(_attr(_p("AGE_GROUP", "eq", value="x")), population="no_such"), 5),
    ("N5b", segment(_attr(_p("REGION", "eq", value="x")), population="dim_prefecture"), 5),
    ("N6", segment(_attr(_p("NO_SUCH", "eq", value="x"))), 6),
    ("N7", segment(_agg("no_such")), 7),
    ("N7up", segment(_agg("dim_prefecture", metric="rental_count")), 7),
    ("N8", segment(_agg("fact_rental_progress", _p("NO_SUCH", "eq", value="x"))), 8),
    ("N9", segment(_agg("fact_rental_progress", _p("RETURN_DATE", "gt", value=_f("NO_SUCH")))), 9),
    ("N10", segment({**_agg("fact_rental_progress"), "having": {"kind": "metric", "name": "no_such", "op": "gte", "value": 1}}), 10),
    ("N10ds", segment(_agg("fact_rental_lines", metric="rental_count")), 10),
    ("N12hv", segment({**_agg("fact_rental_progress"), "having": {"kind": "metric", "name": "rental_count", "op": "gte", "value": "abc"}}), 12),
    ("N12hrd", segment({**_agg("fact_rental_progress"), "having": {"kind": "metric", "name": "rental_count", "op": "gte",
        "value": {"kind": "relative_date", "offset": -1, "unit": "day"}}}), 12),
    ("N9hv", segment({**_agg("fact_rental_progress"), "having": {"kind": "metric", "name": "rental_count", "op": "gte",
        "value": _f("DVD_BLURAY_ITEMS")}}), 9),
    ("N9hvr", segment({**_agg("fact_rental_progress"), "having": {"kind": "metric", "name": "rental_count", "op": "gte",
        "value": _f("dim_members.AGE_GROUP")}}), 9),
    ("N11", segment(_agg("fact_rental_progress", _p("DVD_BLURAY_ITEMS", "like", value="%1%"))), 11),
    ("N12", segment(_agg("fact_rental_progress", _p("DVD_BLURAY_ITEMS", "eq", value="abc"))), 12),
    ("N12rd", segment(_attr(_p("AGE_GROUP", "gt", value={"kind": "relative_date", "offset": -1, "unit": "day"}))), 12),
    ("N13", segment(_agg("fact_rental_progress", _p("RETURN_DATE", "gt", value=_f("MEMBER_ID")))), 13),
    ("N14", segment(_agg("fact_rental_progress", _p("fact_rental_lines.TITLE_ID", "eq", value=_f("fact_rental_shipments.STATUS")))), 14),
    ("N14t", segment(_agg("fact_rental_progress", {"kind": "sql", "expression":
        "{{ fact_rental_lines.TITLE_ID }} = {{ fact_rental_shipments.STATUS }}"})), 14),
    ("N15", segment(_agg("fact_rental_progress", _p("fact_payments.AMOUNT", "gt", value=50000))), 15),
    ("N33", segment(_agg("fact_rental_lines", _p("fact_rental_shipments.STATUS", "eq", value="delivered"), metric="rental_line_count")), 15),
]

@pytest.mark.parametrize("cid,doc,check", CASES, ids=[c[0] for c in CASES])
def test_negative(cid, doc, check):
    with pytest.raises(ValidationError) as e:
        _resolve(doc)
    assert (e.value.doc, e.value.check) == ("segment-spec", check)

def test_missing_field_has_path_and_suggestion():
    with pytest.raises(ValidationError) as e:
        _resolve(segment(_attr(_p("MEMBERSHP_TIER", "eq", value="GOLD"))))
    assert e.value.path == "set_expression.where.field"
    assert "候補: MEMBERSHIP_TIER" in e.value.message

def test_nested_error_path_follows_the_tree():
    bad = _p("NO_SUCH_FIELD", "eq", value="x")
    doc = segment({"kind": "union", "nodes": [
        _attr(_p("AGE_GROUP", "eq", value="40代")),
        _attr({"kind": "and", "nodes": [_p("AGE_GROUP", "eq", value="40代"), {"kind": "not", "node": bad}]}),
    ]})
    with pytest.raises(ValidationError) as e:
        _resolve(doc)
    assert e.value.path == "set_expression.nodes[1].where.nodes[1].node.field"

def test_aggregate_error_paths():
    doc = segment(_agg("fact_rental_progress", _p("NO_SUCH_FIELD", "eq", value="x")))
    with pytest.raises(ValidationError) as e:
        _resolve(doc)
    assert e.value.path == "set_expression.where.field"
    doc = segment(_agg("fact_rental_progress", metric="no_such_metric"))
    with pytest.raises(ValidationError) as e:
        _resolve(doc)
    assert e.value.path == "set_expression.having.name"

def test_type_mismatch_has_no_suggestion():
    with pytest.raises(ValidationError) as e:
        _resolve(segment(_agg("fact_rental_progress", _p("DVD_BLURAY_ITEMS", "eq", value="abc"))))
    assert "候補" not in e.value.message

def test_key_path_is_resolved():
    resolved = _resolve(segment(_agg("fact_rental_lines", metric="rental_line_count")))
    assert isinstance(resolved.root, ResolvedAggregateSubsegment)
    assert [h.relationship.name for h in resolved.root.key.path] == ["lines_to_progress", "rental_to_member"]

def test_golden_inputs_pass(golden_docs):
    for doc in golden_docs:
        _resolve(doc)


def test_having_value_paths():
    with pytest.raises(ValidationError) as e:
        _resolve(segment({**_agg("fact_rental_progress"),
                          "having": {"kind": "metric", "name": "rental_count", "op": "gte", "value": "abc"}}))
    assert e.value.path == "set_expression.having.value"
    with pytest.raises(ValidationError) as e:
        _resolve(segment({**_agg("fact_rental_progress"),
                          "having": {"kind": "metric", "name": "rental_count", "op": "gte", "value": _f("TITLE")}}))
    assert e.value.path == "set_expression.having.value"


def _resolve_with(model_doc, doc):
    model, graph = parse_semantic_model(model_doc)
    return resolve_segment(parse_segment(doc), model, graph)


def _add_field(model_doc, dataset_id, name, datatype):
    datasets = model_doc["semantic_model"][0]["datasets"]
    dataset = next(d for d in datasets if d["id"] == dataset_id)
    dataset["fields"].append({"name": name, "expression": name, "datatype": datatype})


def test_key_path_without_population_key_condition_fails_check_7():
    model_doc = load_test_model()
    _add_field(model_doc, "fact_payments", "EMAIL", "String")
    _add_field(model_doc, "dim_members", "EMAIL", "String")
    relationships = model_doc["semantic_model"][0]["relationships"]
    payments_to_member = next(r for r in relationships if r["name"] == "payments_to_member")
    payments_to_member["on"] = [{"from": "EMAIL", "op": "eq", "to": "EMAIL"}]
    with pytest.raises(ValidationError) as e:
        _resolve_with(model_doc, segment(_agg("fact_payments", metric="payment_count")))
    assert (e.value.doc, e.value.check) == ("segment-spec", 7)
    assert e.value.path == "set_expression.dataset"
    assert "payments_to_member" in e.value.message


def test_aggregate_over_population_itself_fails_check_7():
    with pytest.raises(ValidationError) as e:
        _resolve(segment(_agg("dim_members")))
    assert (e.value.doc, e.value.check, e.value.path) == ("segment-spec", 7, "set_expression.dataset")


@pytest.mark.parametrize("left,right", [("NOTE", "LAST_LOGIN_AT"), ("AGE_GROUP", "NOTE")])
def test_opaque_field_is_compatible_with_any_field(left, right):
    model_doc = load_test_model()
    _add_field(model_doc, "dim_members", "NOTE", "Opaque")
    _resolve_with(model_doc, segment(_attr(_p(left, "eq", value=_f(right)))))


@pytest.mark.parametrize("datatype", ["Float", "Decimal"])
@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")], ids=["nan", "inf", "-inf"])
def test_nan_and_infinity_fail_check_12(datatype, value):
    model_doc = load_test_model()
    _add_field(model_doc, "dim_members", "SCORE", datatype)
    with pytest.raises(ValidationError) as e:
        _resolve_with(model_doc, segment(_attr(_p("SCORE", "eq", value=value))))
    assert (e.value.doc, e.value.check, e.value.path) == ("segment-spec", 12, "set_expression.where.value")


@pytest.mark.parametrize("text", [".nan", ".inf", "-.inf"])
def test_yaml_nan_and_infinity_fail_check_12(text):
    model_doc = load_test_model()
    _add_field(model_doc, "dim_members", "SCORE", "Float")
    doc = load_yaml_text(
        'version: "0.0.1"\n'
        "segment:\n  name: s\n  population: dim_members\n"
        "  set_expression:\n    kind: attribute_subsegment\n"
        f"    where: {{kind: predicate, field: SCORE, op: eq, value: {text}}}\n"
    )
    with pytest.raises(ValidationError) as e:
        _resolve_with(model_doc, doc)
    assert (e.value.doc, e.value.check) == ("segment-spec", 12)
