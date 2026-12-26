import pytest
from conftest import segment

from pickset.errors import EscapeHatchSyntaxError, ValidationError
from pickset.segment_spec.parser import parse_segment
from pickset.segment_spec.spec import AttributeSubsegment, Predicate, RelativeDate


def _attr(where): return {"kind": "attribute_subsegment", "where": where}
def _p(field, op, **kw): return {"kind": "predicate", "field": field, "op": op, **kw}
def _agg_sql_having(**having):
    return {"kind": "aggregate_subsegment", "dataset": "fact_rental_progress",
            "having": {"kind": "sql", **having}}

G1 = _attr(_p("AGE_GROUP", "eq", value="40代"))

def _with_version(v):
    d = segment(G1); d["version"] = v; return d

def _without_version():
    d = segment(G1); del d["version"]; return d

CASES = [
    ("N1a", _with_version("0.0.2"), 1),
    ("N1b", _without_version(), 1),
    ("N2a", segment({"kind": "xor", "nodes": [G1, G1]}), 2),
    ("N2b", segment({"kind": "intersect"}), 2),
    ("N2c", segment({"kind": "union", "nodes": [G1]}), 2),
    ("N3a", segment(_attr(_p("AGE_GROUP", "in", value="40代"))), 3),
    ("N3b", segment(_attr(_p("LAST_LOGIN_AT", "is_null", value=None))), 3),
    ("N3c", segment(_attr(_p("AGE_GROUP", "in", value=[]))), 3),
    ("N3d", segment(_attr(_p("AGE_GROUP", "between", value=1))), 3),
    ("N4", segment(_attr(_p("this.is.id.column", "eq", value=1))), 4),
    ("N4t", segment(_attr({"kind": "sql", "expression": "{{ a.b.c }} = 1"})), 4),
    ("N31", segment(_agg_sql_having(expression="COUNT(*) > 0", default_value="abc")), 16),
    ("N32", segment(_agg_sql_having(expression="COUNT({{ dim_titles.CATEGORY }}) > 0")), 17),
    ("C18", segment(_attr(_p("AGE_GROUP", "in", value=["40代", None]))), 18),
    ("N3e", segment(_attr(_p("AGE_GROUP", "eq", value=None))), 3),
    ("N3f", segment(_attr(_p("AGE_GROUP", "eq"))), 3),
    ("N2d", segment(_attr(_p("AGE_GROUP", "eq", value={"kind": "relative_date", "offset": -1}))), 2),
    ("N2e", segment({"kind": "aggregate_subsegment", "dataset": "fact_rental_progress", "where": None,
                     "having": {"kind": "metric", "name": "rental_count", "op": "gte", "value": 1}}), 2),
    ("N2f", segment(_attr(_p("AGE_GROUP", "eq", value={"kind": "zzz"}))), 2),
    # ハッシュ入力の JSON にできない宣言。pydantic は bytes を str に変え、余分なキーを読み捨てるので、検証だけでは通ってしまう
    ("N2g", segment(_attr(_p("AGE_GROUP", "eq", value=b"hello"))), 2),
    ("N2h", segment(_attr({**_p("AGE_GROUP", "eq", value=1), 1: "x"})), 2),
    ("N2i", segment({"kind": "aggregate_subsegment", "dataset": "fact_rental_progress", "where": _p("AGE_GROUP", "eq", value=b"x"),
                     "having": {"kind": "metric", "name": "rental_count", "op": "gte", "value": 1}}), 2),
    # 検査18の方が先に報告される
    ("C18b", segment(_attr(_p("AGE_GROUP", "in", value=[b"x"]))), 18),
]

@pytest.mark.parametrize("cid,doc,check", CASES, ids=[c[0] for c in CASES])
def test_negative(cid, doc, check):
    with pytest.raises(ValidationError) as e:
        parse_segment(doc)
    assert (e.value.doc, e.value.check) == ("segment-spec", check)

def test_error_path_points_into_nested_node():
    doc = segment({"kind": "union", "nodes": [G1, _attr(_p("AGE_GROUP", "in", value="x"))]})
    with pytest.raises(ValidationError) as e:
        parse_segment(doc)
    assert e.value.path == "set_expression.nodes[1].where.value"

def test_unhashable_declaration_points_at_subsegment():
    doc = segment({"kind": "union", "nodes": [G1, _attr(_p("AGE_GROUP", "eq", value=b"hello"))]})
    with pytest.raises(ValidationError) as e:
        parse_segment(doc)
    assert (e.value.check, e.value.path) == (2, "set_expression.nodes[1]")

@pytest.mark.parametrize("expr", ["{{ AGE_GROUP }} = 1; DROP TABLE x", "SELECT 1", "{{ AGE_GROUP }} =",
                                  "\"{{AGE_GROUP}}\" = 'x'"])
def test_escape_hatch_syntax_error(expr):
    with pytest.raises(EscapeHatchSyntaxError) as e:
        parse_segment(segment(_attr({"kind": "sql", "expression": expr})))
    assert e.value.path == "set_expression.where"

def test_returns_typed_spec_with_tuple_values():
    spec = parse_segment(segment(_attr(_p("AGE_GROUP", "in", value=["40代", "50代"]))))
    assert isinstance(spec.set_expression, AttributeSubsegment)
    assert isinstance(spec.set_expression.where, Predicate)
    assert spec.set_expression.where.value == ("40代", "50代")
    hash(spec)  # dict もリストも残っていない

def test_golden_inputs_pass(golden_docs):
    for doc in golden_docs:
        parse_segment(doc)


def test_relative_date_defaults():
    spec = parse_segment(segment(_attr(_p("AGE_GROUP", "gt", value={"kind": "relative_date"}))))
    assert isinstance(spec.set_expression, AttributeSubsegment)
    assert isinstance(spec.set_expression.where, Predicate)
    assert spec.set_expression.where.value == RelativeDate(kind="relative_date", offset=0, unit="day")

def test_missing_required_field_has_path():
    doc = segment(_attr(_p("AGE_GROUP", "eq", value=1)))
    del doc["segment"]["set_expression"]["where"]["field"]
    with pytest.raises(ValidationError) as e:
        parse_segment(doc)
    assert (e.value.check, e.value.path) == (2, "set_expression.where.field")

def test_error_paths_through_boolean_and_not():
    inner = {"kind": "not", "node": _p("a.b.c", "eq", value=1)}
    with pytest.raises(ValidationError) as e:
        parse_segment(segment(_attr({"kind": "and", "nodes": [_p("AGE_GROUP", "eq", value=1), inner]})))
    assert (e.value.check, e.value.path) == (4, "set_expression.where.nodes[1].node.field")

def test_value_node_error_path():
    with pytest.raises(ValidationError) as e:
        parse_segment(segment(_attr(_p("AGE_GROUP", "eq", value={"kind": "field", "name": "a.b.c"}))))
    assert (e.value.check, e.value.path) == (4, "set_expression.where.value.name")

def test_numbered_check_is_reported_before_escape_hatch_syntax():
    doc = segment({"kind": "union", "nodes": [
        _attr({"kind": "sql", "expression": "{{ AGE_GROUP }} ="}),
        _attr(_p("AGE_GROUP", "in", value="x")),
    ]})
    with pytest.raises(ValidationError) as e:
        parse_segment(doc)
    assert e.value.check == 3
