import copy

import pytest
from conftest import load_test_model

from pickset.errors import ValidationError
from pickset.semantic_model.parser import parse_semantic_model


def _sm(m): return m["semantic_model"][0]
def _ds(m, i): return next(d for d in _sm(m)["datasets"] if d["id"] == i)
def _rel(m, n): return next(r for r in _sm(m)["relationships"] if r["name"] == n)
def _met(m, n): return next(x for x in _sm(m)["metrics"] if x["name"] == n)
def _add_rel(m, **r): _sm(m)["relationships"].append(r)

CASES = [
    ("N16a", lambda m: m.update(semantic_model=[]), 1),
    ("N16b", lambda m: m["semantic_model"].append(copy.deepcopy(_sm(m))), 1),
    ("N17a", lambda m: _sm(m)["datasets"].append(copy.deepcopy(_ds(m, "dim_titles"))), 2),
    ("N17b", lambda m: _ds(m, "dim_titles")["fields"].append(
        {"name": "NAME", "expression": "NAME2", "datatype": "String"}), 2),
    ("N18", lambda m: _ds(m, "dim_titles")["fields"][1].update(datatype="Str"), 3),
    ("N18m", lambda m: _met(m, "rental_count").update(datatype="integer"), 3),
    ("N19", lambda m: _rel(m, "lines_to_title").update(cardinality="one_to_thousand"), 3),
    ("N20", lambda m: _ds(m, "dim_members").update(population_key="NO_SUCH"), 4),
    ("N21", lambda m: _ds(m, "dim_members").pop("population_key"), 5),
    ("N22a", lambda m: _rel(m, "lines_to_title").update(to="no_such"), 6),
    ("N22b", lambda m: _rel(m, "lines_to_title")["on"][0].update({"from": "NO_SUCH"}), 6),
    ("N23", lambda m: _add_rel(m, name="members_to_rental", **{"from": "dim_members", "to": "fact_rental_progress"},
        cardinality="one_to_many", on=[{"from": "MEMBER_ID", "op": "eq", "to": "MEMBER_ID"}]), 7),
    ("N24", lambda m: _sm(m)["relationships"].remove(_rel(m, "events_to_line")), 8),
    ("N25", lambda m: (_ds(m, "fact_rental_line_events")["fields"].append(
        {"name": "RENTAL_ID", "expression": "RENTAL_ID", "datatype": "String"}),
        _add_rel(m, name="events_to_progress", **{"from": "fact_rental_line_events", "to": "fact_rental_progress"},
        cardinality="many_to_one", on=[{"from": "RENTAL_ID", "op": "eq", "to": "RENTAL_ID"}])), 8),
    ("N26", lambda m: _rel(m, "payments_to_member").update(cardinality="one_to_many"), 9),
    ("N27", lambda m: (_ds(m, "fact_payments").update(id="fact.payments"),
        _rel(m, "payments_to_member").update({"from": "fact.payments"})), 10),
    ("N28", lambda m: _ds(m, "dim_prefecture")["fields"].append(
        {"name": "a.b", "expression": "AB", "datatype": "String"}), 11),
    ("N29", lambda m: _sm(m)["metrics"].append({"name": "bad", "dataset": "fact_rental_progress",
        "datatype": "Integer", "expression": "COUNT(fact_rental_lines.LINE_ID)"}), 12),
    ("N29p", lambda m: _met(m, "rental_count").update(expression="COUNT("), 12),
    ("N29t", lambda m: _met(m, "rental_count").update(expression="COUNT('abc"), 12),
    ("N29a", lambda m: _met(m, "rental_count").update(expression="fact_rental_progress.RENTAL_ID"), 12),
    ("N29d", lambda m: _met(m, "rental_count").update(dataset="no_such"), 12),
    ("N29f", lambda m: _met(m, "rental_count").update(expression="COUNT(fact_rental_progress.NO_SUCH)"), 12),
    ("N29s", lambda m: _met(m, "rental_count").update(
        expression="SELECT COUNT(fact_rental_progress.RENTAL_ID) FROM fact_rental_progress"), 12),
    ("N29m", lambda m: _met(m, "rental_count").update(
        expression="COUNT(fact_rental_progress.RENTAL_ID); DROP TABLE fact_rental_progress"), 12),
    ("N30", lambda m: _met(m, "last_rental_date").update(default_value="abc"), 13),
    # 以下は spec 未記載の検査。op は検査 3 に、形のエラーは仮の番号 14 に載せる（T53）。
    ("N31op", lambda m: _rel(m, "lines_to_title")["on"][0].update(op="ne"), 3),
    ("N32key", lambda m: _ds(m, "dim_titles").pop("id"), 14),
    ("N32type", lambda m: _ds(m, "dim_titles").update(fields="NAME"), 14),
    ("N32on", lambda m: _rel(m, "lines_to_title").update(on=[]), 14),
    ("N32root", lambda m: m.pop("semantic_model"), 1),
]

@pytest.mark.parametrize("cid,mutate,check", CASES, ids=[c[0] for c in CASES])
def test_negative(cid, mutate, check):
    m = load_test_model()
    mutate(m)
    with pytest.raises(ValidationError) as e:
        parse_semantic_model(m)
    assert (e.value.doc, e.value.check) == ("semantic-model", check)

def test_error_has_path():
    m = load_test_model()
    _ds(m, "dim_titles")["fields"][1].update(datatype="Str")
    with pytest.raises(ValidationError) as e:
        parse_semantic_model(m)
    i = next(n for n, d in enumerate(_sm(m)["datasets"]) if d["id"] == "dim_titles")
    assert e.value.path == f"semantic_model[0].datasets[{i}].fields[1].datatype"

def test_test_model_passes():
    model, graph = parse_semantic_model(load_test_model())
    assert model.require_dataset("dim_members").population_key == "MEMBER_ID"
    assert graph is model.reach_graph

def test_same_input_gives_equal_models():
    # モデルは到達グラフを持つ。グラフも比較に入るので、同じ入力から作れば等しい
    a, _ = parse_semantic_model(load_test_model())
    b, _ = parse_semantic_model(load_test_model())
    assert a == b and hash(a) == hash(b)

def test_ossie_fields_are_ignored():
    m = load_test_model()
    extra = {"description": "説明", "label": "ラベル", "ai_context": "x", "custom_extensions": []}
    for d in _sm(m)["datasets"]:
        d.update(extra, primary_key=["X"], unique_keys=[])
        for f in d["fields"]:
            f.update(extra, dimension={"is_time": False})
    for r in _sm(m)["relationships"]:
        r.update(extra)
    for x in _sm(m)["metrics"]:
        x.update(extra)
    parse_semantic_model(m)


def test_metric_reference_errors_have_paths():
    model = load_test_model()
    _met(model, "rental_count").update(dataset="no_such")
    with pytest.raises(ValidationError) as e:
        parse_semantic_model(model)
    assert e.value.path == "semantic_model[0].metrics[0].dataset"
    model = load_test_model()
    _met(model, "rental_count").update(expression="COUNT(fact_rental_progress.NO_SUCH)")
    with pytest.raises(ValidationError) as e:
        parse_semantic_model(model)
    assert e.value.path == "semantic_model[0].metrics[0].expression"


def test_shape_error_has_path():
    m = load_test_model()
    _ds(m, "dim_titles").pop("source")
    with pytest.raises(ValidationError) as e:
        parse_semantic_model(m)
    i = next(n for n, d in enumerate(_sm(m)["datasets"]) if d["id"] == "dim_titles")
    assert e.value.path == f"semantic_model[0].datasets[{i}].source"


def test_has_default_follows_whether_default_value_is_written():
    m = load_test_model()
    _met(m, "rental_count").pop("default_value", None)
    _met(m, "last_rental_date").pop("default_value", None)
    _met(m, "last_rental_date")["default_value"] = "2020-01-01"
    model, _ = parse_semantic_model(m)
    assert next(x for x in model.metrics if x.name == "last_rental_date").has_default
    assert not next(x for x in model.metrics if x.name == "rental_count").has_default
