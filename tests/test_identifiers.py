from conftest import load_golden, load_test_model

from pickset.compile import identifiers
from pickset.segment_spec import spec as segment_spec
from pickset.semantic_model.parser import parse_semantic_model


def _hash_input(gid):
    return segment_spec.subsegment_hash_input(load_golden(gid)["segment"]["set_expression"])


def _rel(name):
    return next(r for r in parse_semantic_model(load_test_model())[0].relationships if r.name == name)


def test_attribute_cte_name():
    assert identifiers.attribute_cte_name(_hash_input("G1")) == "s_attr_39abe67f"


def test_aggregate_names_share_hash():
    h = _hash_input("G7")
    assert identifiers.aggregate_cte_name(h) == "s_agg_05520eda"
    assert identifiers.aggregate_subquery_alias(h) == "a_05520eda"


def test_yaml_date_and_iso_string_hash_equal():
    assert (
        identifiers.aggregate_cte_name(_hash_input("G16"))
        == identifiers.aggregate_cte_name(_hash_input("G17"))
        == "s_agg_fada62d2"
    )


def test_set_operation_cte_name():
    assert (
        identifiers.set_operation_cte_name("intersect", ["s_agg_5490b0a8", "s_agg_05520eda"])
        == "n_intersect_486b1260"
    )


def test_chain_alias_from_population():
    assert (
        identifiers.chain_alias("p", _rel("rental_to_member"), "fact_rental_progress")
        == "fact_rental_progress_72159461"
    )


def test_chain_alias_from_main():
    assert (
        identifiers.chain_alias("s_agg_8e049884_main", _rel("lines_to_title_history"), "dim_titles_history")
        == "dim_titles_history_5333877c"
    )


def test_on_string_multi_condition():
    assert (
        identifiers.on_string(_rel("lines_to_title_history"))
        == "TITLE_IDeqTITLE_ID,RENTAL_DATEgteVALID_FROM,RENTAL_DATEltVALID_TO"
    )


def test_main_alias_and_key_column_name():
    assert identifiers.main_alias("s_agg_edb00c07") == "s_agg_edb00c07_main"
    assert identifiers.key_column_name("MEMBER_ID") == "key_MEMBER_ID"


def test_metric_column_names():
    assert identifiers.metric_column_name("count", False, "RENTAL_ID") == "count_RENTAL_ID"
    assert identifiers.metric_column_name("count", True, "RENTAL_ID") == "count_distinct_RENTAL_ID"
    assert identifiers.metric_column_name("count", False, None) == "count_all"


def test_flag_column_name():
    assert identifiers.flag_column_name(["TITLE_ID", "X", "TITLE_ID"]) == "flag_TITLE_ID_X"
    assert identifiers.flag_column_name([]) == "flag"
