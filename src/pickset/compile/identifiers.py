"""識別子の命名規則（`sql-generation.md`「3. 識別子」）。

sqlglot には依存しない。文字列と素の値だけを扱う。
"""

import hashlib
from collections.abc import Sequence

from pickset.semantic_model.model import Relationship


def hash8(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


def attribute_cte_name(hash_input: str) -> str:
    return f"s_attr_{hash8(hash_input)}"


def aggregate_cte_name(hash_input: str) -> str:
    return f"s_agg_{hash8(hash_input)}"


def aggregate_subquery_alias(hash_input: str) -> str:
    return f"a_{hash8(hash_input)}"


def main_alias(cte_name: str) -> str:
    return f"{cte_name}_main"


def set_operation_cte_name(op: str, child_cte_names: Sequence[str]) -> str:
    return f"n_{op}_{hash8('|'.join([op, *child_cte_names]))}"


def on_string(relationship: Relationship) -> str:
    return ",".join(f"{c.from_field}{c.op}{c.to_field}" for c in relationship.on)


def chain_alias(previous_alias: str, relationship: Relationship, physical_table: str) -> str:
    return f"{physical_table}_{hash8(previous_alias + on_string(relationship) + physical_table)}"


def key_column_name(physical_column: str) -> str:
    return f"key_{physical_column}"


def metric_column_name(function: str, distinct: bool, physical_column: str | None) -> str:
    if physical_column is None:
        return f"{function}_all"
    if distinct:
        return f"{function}_distinct_{physical_column}"
    return f"{function}_{physical_column}"


def flag_column_name(tag_fields: Sequence[str]) -> str:
    unique_fields = list(dict.fromkeys(tag_fields))
    if not unique_fields:
        return "flag"
    return "flag_" + "_".join(unique_fields)
