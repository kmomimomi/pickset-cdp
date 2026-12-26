"""解決済みのセグメントから論理プランを作る。

論理プランは識別子を持たない。CTE 名や別名は renderer が `identifiers` で作る。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, assert_never

from pickset.compile.exists_boundaries import FromScope, PredicateNode, place_exists_boundaries
from pickset.compile.resolved import (
    ResolvedAggregateSubsegment,
    ResolvedAttributeSubsegment,
    ResolvedMetricHaving,
    ResolvedSegment,
    ResolvedSetExpression,
    ResolvedSetOperation,
    ResolvedSqlHaving,
)
from pickset.semantic_model.model import Field
from pickset.semantic_model.reach_graph import Hop, ReachPath


@dataclass(frozen=True)
class AttributeSubsegmentNode:
    hash_input: str
    scope: FromScope
    where: PredicateNode


@dataclass(frozen=True)
class AggregateSubsegmentNode:
    hash_input: str
    dataset: str
    scope: FromScope
    # キー解決の経路のうち、一側への JOIN として並べるホップ（最後のホップを除く）
    key_join_hops: ReachPath
    key_column: Field
    where: PredicateNode | None
    having: ResolvedMetricHaving | ResolvedSqlHaving


@dataclass(frozen=True)
class SetOperationNode:
    op: Literal["union", "intersect", "except"]
    nodes: tuple[LogicalNode, ...]


type LogicalNode = AttributeSubsegmentNode | AggregateSubsegmentNode | SetOperationNode


@dataclass(frozen=True)
class LogicalPlan:
    population: str
    root: LogicalNode


def plan_segment(resolved: ResolvedSegment) -> LogicalPlan:
    return LogicalPlan(resolved.population, _plan_node(resolved.root, resolved.population))


def _plan_node(node: ResolvedSetExpression, population: str) -> LogicalNode:
    match node:
        case ResolvedAttributeSubsegment(hash_input=hash_input, where=where):
            placed, scope = place_exists_boundaries(where, population)
            return AttributeSubsegmentNode(hash_input, scope, placed)
        case ResolvedAggregateSubsegment():
            return _plan_aggregate_subsegment(node)
        case ResolvedSetOperation(op=op, nodes=nodes):
            return SetOperationNode(op, tuple(_plan_node(child, population) for child in nodes))
        case _:
            assert_never(node)


def _plan_aggregate_subsegment(node: ResolvedAggregateSubsegment) -> AggregateSubsegmentNode:
    """集約サブセグメントの論理ノードを作る（`sql-generation.md`「5. 集約サブセグメント」）。

    `FromScope` の一側への JOIN は、次の順に並べる。キー解決の経路（最後のホップを除く）、述語の一側への参照、
    having の一側への参照（メトリック式の列、またはエスケープハッチのタグ）の順である。
    キー解決の最後のホップは JOIN にしない。事前集約はその出発側の列で `GROUP BY` する。
    """
    where: PredicateNode | None = None
    where_to_one_hops: tuple[Hop, ...] = ()
    if node.where is not None:
        where, where_scope = place_exists_boundaries(node.where, node.dataset)
        where_to_one_hops = where_scope.to_one_hops
    scope = FromScope.of(node.dataset, node.key.join_hops, where_to_one_hops, _having_to_one_hops(node.having))
    return AggregateSubsegmentNode(
        node.hash_input, node.dataset, scope, node.key.join_hops, node.key.column, where, node.having
    )


def _having_to_one_hops(having: ResolvedMetricHaving | ResolvedSqlHaving) -> tuple[Hop, ...]:
    """having が参照する列の一側へのホップ。

    メトリック式の参照は、一側へのホップだけの経路で届く（semantic model の検査12）。
    """
    match having:
        case ResolvedMetricHaving(metric_references=references):
            return tuple(hop for reference in references for hop in reference.trailing_to_one_hops)
        case ResolvedSqlHaving(tags=tags):
            # 検査17により having のタグは集約のデータセット自身の field なので、経路は空である
            return tuple(hop for _, reference in tags for hop in reference.trailing_to_one_hops)
        case _:
            assert_never(having)
