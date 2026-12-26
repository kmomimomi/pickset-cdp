"""解決済みのセグメントの型。resolver が作り、planner と renderer が読む。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pickset.compile.references import FieldReference
from pickset.segment_spec.spec import Value
from pickset.semantic_model.model import Field, Metric
from pickset.semantic_model.reach_graph import ReachPath


@dataclass(frozen=True)
class ResolvedPredicate:
    op: str
    value: Value
    # 左辺、右辺が FieldValue ならその順
    references: tuple[FieldReference, ...]
    # 参照の先頭の多側へのホップの並びのうち最長のもの。ほかの参照の並びは、この並びの先頭部分である（検査14）
    expansion_chain: ReachPath


@dataclass(frozen=True)
class ResolvedEscapeHatchPredicate:
    expression: str
    tags: tuple[tuple[str, FieldReference], ...]
    expansion_chain: ReachPath


@dataclass(frozen=True)
class ResolvedBooleanExpression:
    op: Literal["and", "or"]
    nodes: tuple[ResolvedPredicateExpression, ...]


@dataclass(frozen=True)
class ResolvedNotExpression:
    node: ResolvedPredicateExpression


type ResolvedPredicateExpression = (
    ResolvedPredicate | ResolvedEscapeHatchPredicate | ResolvedBooleanExpression | ResolvedNotExpression
)


@dataclass(frozen=True)
class ResolvedMetricHaving:
    metric: Metric
    metric_references: tuple[FieldReference, ...]
    op: str
    value: Value


@dataclass(frozen=True)
class ResolvedSqlHaving:
    expression: str
    default_value: bool | None
    tags: tuple[tuple[str, FieldReference], ...]


@dataclass(frozen=True)
class KeyResolution:
    """集約の `dataset` から population へ、キーを辿る経路と、その先で population_key と結ばれる列（検査7）。"""

    # dataset から population への一側へのホップだけの経路（1ホップ以上）
    path: ReachPath
    # 最後のホップの出発側にある、population_key と結ばれる列
    column: Field

    @property
    def join_hops(self) -> ReachPath:
        """`FROM` に一側への JOIN として並べるホップ。

        最後のホップは JOIN にしない（その出発側の列で `GROUP BY` する）。
        """
        return self.path[:-1]


@dataclass(frozen=True)
class ResolvedAttributeSubsegment:
    hash_input: str
    where: ResolvedPredicateExpression


@dataclass(frozen=True)
class ResolvedAggregateSubsegment:
    hash_input: str
    dataset: str
    key: KeyResolution
    where: ResolvedPredicateExpression | None
    having: ResolvedMetricHaving | ResolvedSqlHaving


@dataclass(frozen=True)
class ResolvedSetOperation:
    op: Literal["union", "intersect", "except"]
    nodes: tuple[ResolvedSetExpression, ...]


type ResolvedSetExpression = ResolvedAttributeSubsegment | ResolvedAggregateSubsegment | ResolvedSetOperation


@dataclass(frozen=True)
class ResolvedSegment:
    population: str
    root: ResolvedSetExpression
