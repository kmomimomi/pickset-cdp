from conftest import load_test_model, segment

from pickset.compile.exists_boundaries import BooleanNode, ExistsNode, PredicateAtom, place_exists_boundaries
from pickset.compile.resolved import ResolvedAggregateSubsegment, ResolvedAttributeSubsegment
from pickset.compile.resolver import resolve_segment
from pickset.segment_spec.parser import parse_segment
from pickset.semantic_model.parser import parse_semantic_model


def _p(f, op="eq", v="x"): return {"kind": "predicate", "field": f, "op": op, "value": v}

def _place(where, origin):
    model, graph = parse_semantic_model(load_test_model())
    if origin == "dim_members":
        node = {"kind": "attribute_subsegment", "where": where}
    else:
        node = {"kind": "aggregate_subsegment", "dataset": origin, "where": where,
                "having": {"kind": "metric", "name": "rental_count", "op": "gte", "value": 1}}
    resolved = resolve_segment(parse_segment(segment(node)), model, graph)
    root = resolved.root
    assert isinstance(root, ResolvedAttributeSubsegment | ResolvedAggregateSubsegment)
    assert root.where is not None
    return place_exists_boundaries(root.where, origin)

def test_mixed_tree_splits_into_exists_and_base():
    # sql-generation.md「EXISTS境界」の例を本 model の名前に置き換えたもの
    t, _ = _place({"kind": "not", "node": {"kind": "and", "nodes": [
        _p("fact_rental_lines.TITLE_ID"), _p("TITLE")]}}, "fact_rental_progress")
    assert isinstance(t, BooleanNode) and t.op == "or"
    assert isinstance(t.children[0], ExistsNode) and t.children[0].hop.target == "fact_rental_lines"
    assert isinstance(t.children[0].body, PredicateAtom) and t.children[0].body.negated
    assert isinstance(t.children[1], PredicateAtom) and t.children[1].negated

def test_same_target_atoms_share_one_exists():
    t, _ = _place({"kind": "and", "nodes": [_p("fact_rental_lines.TITLE_ID"), _p("fact_rental_lines.LINE_ID")]},
                  "fact_rental_progress")
    assert isinstance(t, ExistsNode) and isinstance(t.body, BooleanNode)

def test_two_to_many_hops_nest_exists():
    t, _ = _place(_p("fact_rental_line_events.EVENT_TYPE"), "fact_rental_progress")
    assert isinstance(t, ExistsNode) and isinstance(t.body, ExistsNode)
    assert t.body.scope.root == "fact_rental_line_events"

def test_to_one_inside_exists_goes_to_inner_scope():
    t, outer = _place(_p("dim_titles.CATEGORY", v="DVD"), "fact_rental_progress")
    assert isinstance(t, ExistsNode) and outer.to_one_hops == ()
    assert [h.relationship.name for h in t.scope.to_one_hops] == ["lines_to_title"]

def test_to_one_only_is_not_wrapped():
    t, outer = _place(_p("dim_prefecture.REGION"), "dim_members")
    assert isinstance(t, PredicateAtom)
    assert [h.relationship.name for h in outer.to_one_hops] == ["members_to_prefecture"]

def _null_check(f): return {"kind": "predicate", "field": f, "op": "is_not_null"}
def _and(*nodes): return {"kind": "and", "nodes": list(nodes)}
def _or(*nodes): return {"kind": "or", "nodes": list(nodes)}
_RETURNED = _null_check("fact_rental_progress.RETURN_DATE")
_DVD_3 = _p("fact_rental_progress.DVD_BLURAY_ITEMS", "gte", 3)
_PAID = _p("fact_payments.AMOUNT", "gte", 1)

def test_same_target_atoms_share_one_exists_beside_another_target():
    # 同じレンタルで満たす2条件は、別の多側への到達先（支払い）が並んでも1つの EXISTS に入る
    t, _ = _place(_and(_RETURNED, _DVD_3, _PAID), "dim_members")
    assert isinstance(t, BooleanNode) and t.op == "and" and len(t.children) == 2
    rental, payment = t.children
    assert isinstance(rental, ExistsNode) and rental.hop.target == "fact_rental_progress"
    assert isinstance(rental.body, BooleanNode) and len(rental.body.children) == 2
    assert isinstance(payment, ExistsNode) and payment.hop.target == "fact_payments"

def test_base_side_sibling_in_an_or_goes_inside_the_required_exists():
    # 兄弟の `_RETURNED` がレンタルの行を必須にするので、`or` の中の会員の列も EXISTS の中に入る
    t, _ = _place(_and(_RETURNED, _or(_DVD_3, _p("AGE_GROUP"))), "dim_members")
    assert isinstance(t, ExistsNode) and t.hop.target == "fact_rental_progress"
    assert isinstance(t.body, BooleanNode) and t.body.op == "and"

def test_same_target_atoms_are_grouped_at_the_second_to_many_hop():
    lines_title = _p("fact_rental_lines.TITLE_ID", "eq", "T1")
    lines_date = _null_check("fact_rental_lines.RENTAL_DATE")
    t, _ = _place(_and(_RETURNED, lines_title, lines_date), "dim_members")
    assert isinstance(t, ExistsNode) and t.hop.target == "fact_rental_progress"
    inner = t.body.children[1]
    assert isinstance(inner, ExistsNode) and inner.hop.target == "fact_rental_lines"
    assert isinstance(inner.body, BooleanNode) and len(inner.body.children) == 2

def test_or_children_stay_separate():
    t, _ = _place(_or(_RETURNED, _DVD_3), "dim_members")
    assert isinstance(t, ExistsNode) and isinstance(t.body, BooleanNode) and t.body.op == "or"
