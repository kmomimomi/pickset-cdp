from conftest import load_test_model

from pickset.semantic_model.parser import parse_semantic_model
from pickset.semantic_model.reach_graph import Direction, ReachGraph, is_valid_shape, leading_to_many_hops


def _graph(doc=None):
    return ReachGraph.from_model(parse_semantic_model(doc or load_test_model())[0])


def _names(path):
    return [(h.relationship.name, h.direction) for h in path]


TO_ONE, TO_MANY = Direction.TO_ONE, Direction.TO_MANY


def test_to_one_only_path():
    assert _names(_graph().path("fact_rental_lines", "dim_members")) == [
        ("lines_to_progress", TO_ONE), ("rental_to_member", TO_ONE)]


def test_to_many_then_to_one_path():
    p = _graph().path("fact_rental_progress", "dim_titles")
    assert _names(p) == [("lines_to_progress", TO_MANY), ("lines_to_title", TO_ONE)]
    assert is_valid_shape(p) and len(leading_to_many_hops(p)) == 1


def test_to_one_then_to_many_is_invalid_shape():
    assert not is_valid_shape(_graph().path("fact_rental_lines", "fact_rental_shipments"))


def test_same_dataset_is_empty_path():
    assert _graph().path("dim_members", "dim_members") == ()


def test_one_to_one_is_to_one_both_ways():
    doc = load_test_model()
    for r in doc["semantic_model"][0]["relationships"]:
        if r["name"] == "members_to_prefecture":
            r["cardinality"] = "one_to_one"
    assert _names(_graph(doc).path("dim_prefecture", "dim_members")) == [("members_to_prefecture", TO_ONE)]


def test_physical_table_is_last_part_of_source():
    assert parse_semantic_model(load_test_model())[0].require_dataset("fact_payments").physical_table == "fact_payments"


def test_simple_path_count():
    g = _graph()
    assert g.simple_path_count("fact_rental_line_events", "dim_members") == 1
    assert g.simple_path_count("dim_members", "dim_members") == 1
