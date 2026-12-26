"""セグメント仕様を semantic model と突き合わせて解決する（`segment-spec.md` Stage 2 の検査5〜15）。"""

from __future__ import annotations

import difflib
from collections.abc import Iterable
from dataclasses import dataclass, replace
from typing import NoReturn, assert_never

from pickset import sql_inspection
from pickset.compile.references import FieldReference, reachable_field_names, resolve_reference
from pickset.compile.resolved import (
    KeyResolution,
    ResolvedAggregateSubsegment,
    ResolvedAttributeSubsegment,
    ResolvedBooleanExpression,
    ResolvedEscapeHatchPredicate,
    ResolvedMetricHaving,
    ResolvedNotExpression,
    ResolvedPredicate,
    ResolvedPredicateExpression,
    ResolvedSegment,
    ResolvedSetExpression,
    ResolvedSetOperation,
    ResolvedSqlHaving,
)
from pickset.datatypes import DATE_DATATYPES, PREDICATE_OPS, fields_compatible, scalar_compatible
from pickset.errors import ValidationError
from pickset.segment_spec.spec import (
    AggregateSubsegment,
    AttributeSubsegment,
    BooleanExpression,
    EscapeHatchPredicate,
    FieldValue,
    MetricHaving,
    NotExpression,
    Predicate,
    PredicateExpression,
    RelativeDate,
    SegmentSpec,
    SetExpression,
    SetOperation,
    SqlHaving,
    Value,
)
from pickset.segment_spec.tags import tag_tokens
from pickset.semantic_model.model import Field, Metric, SemanticModel
from pickset.semantic_model.reach_graph import Direction, Hop, ReachGraph, ReachPath, is_valid_shape


def _fail(check: int, path: str, message: str) -> NoReturn:
    raise ValidationError("segment-spec", check, path, message)


def _with_suggestions(message: str, name: str, candidates: Iterable[str]) -> str:
    """名前が見つからないときのメッセージに、近い名前の候補を足す。候補が無ければそのまま返す。"""
    matches = difflib.get_close_matches(name, list(candidates), n=3)
    if not matches:
        return message
    return f"{message}。候補: {', '.join(matches)}"


@dataclass(frozen=True)
class _Origin:
    """参照トークンを解決する起点と、field が見つからないときに報告する検査番号。"""

    dataset: str
    # 属性サブセグメントの述語は検査6、集約サブセグメントの述語と having は検査8、右辺の field は検査9
    missing_check: int


class _Resolver:
    """セグメント仕様の木を辿り、検査5〜15を当てながら解決済みの木を作る。最初の失敗で止める。"""

    def __init__(self, population: str, model: SemanticModel, graph: ReachGraph) -> None:
        self.population = population
        self.model = model
        self.graph = graph

    def resolve(self, spec: SegmentSpec) -> ResolvedSegment:
        """セグメント全体を解決する。最初に検査5で population を確かめる。"""
        population_ids = tuple(d.id for d in self.model.populations)
        if self.population not in population_ids:
            message = f"{self.population!r} は population_key を持つデータセットではありません"
            _fail(5, "segment.population", _with_suggestions(message, self.population, population_ids))
        root = self._resolve_set_expression(spec.set_expression, "set_expression")
        return ResolvedSegment(self.population, root)

    def _resolve_set_expression(self, node: SetExpression, path: str) -> ResolvedSetExpression:
        match node:
            case SetOperation():
                children = tuple(
                    self._resolve_set_expression(child, f"{path}.nodes[{index}]")
                    for index, child in enumerate(node.nodes)
                )
                return ResolvedSetOperation(node.op, children)
            case AttributeSubsegment():
                origin = _Origin(self.population, missing_check=6)
                return ResolvedAttributeSubsegment(
                    node.hash_input, self._resolve_predicate_expression(node.where, origin, f"{path}.where")
                )
            case AggregateSubsegment():
                return self._resolve_aggregate_subsegment(node, path)
            case _:
                assert_never(node)

    def _resolve_aggregate_subsegment(self, node: AggregateSubsegment, path: str) -> ResolvedAggregateSubsegment:
        key = self._resolve_key(node, f"{path}.dataset")
        origin = _Origin(node.dataset, missing_check=8)
        where = None
        if node.where is not None:
            where = self._resolve_predicate_expression(node.where, origin, f"{path}.where")
        having = self._resolve_having(node.having, origin, f"{path}.having")
        return ResolvedAggregateSubsegment(node.hash_input, node.dataset, key, where, having)

    def _resolve_key(self, node: AggregateSubsegment, path: str) -> KeyResolution:
        """検査7を当て、キー解決を作る。

        検査7は、dataset が宣言済みで、population へ1ホップ以上の一側へのホップだけで辿れることを確かめる。
        後者は仕様に無い判断である。
        """
        if self.model.dataset(node.dataset) is None:
            candidates = (d.id for d in self.model.datasets)
            message = f"データセット {node.dataset!r} は宣言されていません"
            _fail(7, path, _with_suggestions(message, node.dataset, candidates))
        hops = self.graph.path(node.dataset, self.population)
        if not hops or any(hop.direction is not Direction.TO_ONE for hop in hops):
            _fail(
                7, path,
                f"{node.dataset} から population {self.population} へ、一側へ（N:1）のホップだけの経路がありません",
            )
        last_hop = hops[-1]
        column = self._key_column(last_hop)
        if column is None:
            _fail(
                7, path,
                f"関係 {last_hop.relationship.name} の on に、"
                f"population {self.population} の population_key を指す条件がありません",
            )
        return KeyResolution(hops, column)

    def _key_column(self, last_hop: Hop) -> Field | None:
        """キー解決の最後のホップの `on` のうち、population 側が `population_key` を指す条件の、反対側の field。"""
        population_dataset = self.model.require_dataset(self.population)
        relationship = last_hop.relationship
        population_is_to_side = relationship.to_dataset == last_hop.target
        source = self.model.require_dataset(last_hop.source)
        for condition in relationship.on:
            population_side, other_side = (
                (condition.to_field, condition.from_field)
                if population_is_to_side
                else (condition.from_field, condition.to_field)
            )
            if population_side == population_dataset.population_key:
                column = source.field(other_side)
                assert column is not None, f"関係 {relationship.name} の列 {other_side} が {source.id} にありません"
                return column
        return None

    def _resolve_predicate_expression(
        self, node: PredicateExpression, origin: _Origin, path: str
    ) -> ResolvedPredicateExpression:
        match node:
            case Predicate():
                return self._resolve_predicate(node, origin, path)
            case EscapeHatchPredicate():
                expression_path = f"{path}.expression"
                tags = self._resolve_tags(node.expression, origin, expression_path)
                references = tuple(reference for _, reference in tags)
                expansion_chain = self._longest_expansion_chain(references, expression_path)
                return ResolvedEscapeHatchPredicate(node.expression, tags, expansion_chain)
            case BooleanExpression():
                children = tuple(
                    self._resolve_predicate_expression(child, origin, f"{path}.nodes[{index}]")
                    for index, child in enumerate(node.nodes)
                )
                return ResolvedBooleanExpression(node.op, children)
            case NotExpression():
                child = self._resolve_predicate_expression(node.node, origin, f"{path}.node")
                return ResolvedNotExpression(child)
            case _:
                assert_never(node)

    def _resolve_predicate(self, node: Predicate, origin: _Origin, path: str) -> ResolvedPredicate:
        """述語を解決する。左辺と右辺の参照を解決し、検査11・12・13・14をこの順に当てる。"""
        left = self._resolve_field_reference(node.field, origin, f"{path}.field")
        references = [left]
        if isinstance(node.value, FieldValue):
            right_origin = replace(origin, missing_check=9)
            references.append(self._resolve_field_reference(node.value.name, right_origin, f"{path}.value.name"))

        datatype = left.field.datatype
        allowed = PREDICATE_OPS[node.op]
        if allowed is not None and datatype not in allowed:
            _fail(11, f"{path}.op", f"op {node.op} は datatype {datatype} の field {node.field} に使えません")

        self._check_value(node.value, datatype, f"{path}.value")

        if len(references) == 2 and not fields_compatible(datatype, references[1].field.datatype):
            right = references[1].field
            _fail(
                13, f"{path}.value.name",
                f"右辺 {right.name} の datatype {right.datatype} は、"
                f"左辺 {node.field} の datatype {datatype} と互換ではありません",
            )

        expansion_chain = self._longest_expansion_chain(tuple(references), path)
        return ResolvedPredicate(node.op, node.value, tuple(references), expansion_chain)

    def _resolve_field_reference(self, token: str, origin: _Origin, path: str) -> FieldReference:
        """参照トークンを起点から解決する。

        見つからなければ `origin.missing_check` の番号で、経路の形が崩れていれば検査15で失敗にする。
        """
        reference = resolve_reference(token, origin.dataset, self.model, self.graph)
        if reference is None:
            candidates = reachable_field_names(origin.dataset, self.model, self.graph)
            message = f"{origin.dataset} から参照できる field に {token!r} がありません"
            _fail(origin.missing_check, path, _with_suggestions(message, token, candidates))
        if not is_valid_shape(reference.path):
            _fail(15, path, f"{reference.dataset_id} への経路が (1:N)* → (N:1)* の形になっていません")
        return reference

    def _resolve_tags(self, expression: str, origin: _Origin, path: str) -> tuple[tuple[str, FieldReference], ...]:
        """エスケープハッチのタグを、出現順に参照トークンと解決した参照の組にする。"""
        return tuple(
            (token, self._resolve_field_reference(token, origin, path)) for token in tag_tokens(expression)
        )

    def _longest_expansion_chain(self, references: tuple[FieldReference, ...], path: str) -> ReachPath:
        """検査14を当て、参照の先頭の多側へのホップの並びのうち最長のものを返す。

        検査14は、どの2つの参照についても、片方の並びがもう片方の先頭部分であることを確かめる。
        """
        for index, a in enumerate(references):
            for b in references[index + 1:]:
                a_hops, b_hops = a.leading_to_many_hops, b.leading_to_many_hops
                if a_hops != b_hops[: len(a_hops)] and b_hops != a_hops[: len(b_hops)]:
                    _fail(
                        14, path,
                        f"{a.dataset_id} と {b.dataset_id} への多側へのホップの並びが入れ子になっていません。"
                        "経路が分かれた先の2つのデータセットは、1つの述語で名指しできません",
                    )
        return max((reference.leading_to_many_hops for reference in references), key=len, default=())

    def _check_value(self, value: Value, datatype: str, path: str) -> None:
        """検査12。FieldValue は検査13で見るので、ここでは見ない。"""
        match value:
            case None | FieldValue():
                return
            case RelativeDate():
                if datatype not in DATE_DATATYPES:
                    _fail(12, path, f"relative_date は datatype {datatype} と互換ではありません")
            case tuple():
                for index, element in enumerate(value):
                    if not scalar_compatible(element, datatype):
                        _fail(12, f"{path}[{index}]", f"値 {element!r} は datatype {datatype} と互換ではありません")
            case _:
                if not scalar_compatible(value, datatype):
                    _fail(12, path, f"値 {value!r} は datatype {datatype} と互換ではありません")

    def _resolve_having(
        self, node: MetricHaving | SqlHaving, origin: _Origin, path: str
    ) -> ResolvedMetricHaving | ResolvedSqlHaving:
        match node:
            case MetricHaving():
                return self._resolve_metric_having(node, origin.dataset, path)
            case SqlHaving():
                tags = self._resolve_tags(node.expression, origin, f"{path}.expression")
                return ResolvedSqlHaving(node.expression, node.default_value, tags)
            case _:
                assert_never(node)

    def _resolve_metric_having(self, node: MetricHaving, dataset: str, path: str) -> ResolvedMetricHaving:
        """メトリックの having を解決する。検査10・9・12をこの順に当てる。

        検査10は、name が宣言済みで、メトリックの dataset がサブセグメントの dataset と一致することを確かめる。
        検査9は、value に field を書いていないことを確かめる。
        """
        name_path = f"{path}.name"
        metric = self.model.metric(node.name)
        if metric is None:
            candidates = (m.name for m in self.model.metrics)
            message = f"メトリック {node.name!r} は宣言されていません"
            _fail(10, name_path, _with_suggestions(message, node.name, candidates))
        if metric.dataset != dataset:
            message = (
                f"メトリック {metric.name} の dataset {metric.dataset} が、"
                f"サブセグメントの dataset {dataset} と一致しません"
            )
            _fail(10, name_path, message)
        value_path = f"{path}.value"
        if isinstance(node.value, FieldValue):
            _fail(9, value_path, "having の value に field は書けません")
        self._check_value(node.value, metric.datatype, value_path)
        return ResolvedMetricHaving(metric, self._resolve_metric_references(metric), node.op, node.value)

    def _resolve_metric_references(self, metric: Metric) -> tuple[FieldReference, ...]:
        """メトリック式が参照する列を、式に現れる順に解決する。"""
        references = []
        for table, column in sql_inspection.inspect_metric_expression(metric.expression).columns:
            token = sql_inspection.reference_token(table, column)
            reference = resolve_reference(token, metric.dataset, self.model, self.graph)
            # semantic model の検査12が、メトリック式の列が field として存在し、経路があることを保証する
            assert reference is not None, f"メトリック {metric.name} の列 {token} を解決できない"
            references.append(reference)
        return tuple(references)


def resolve_segment(spec: SegmentSpec, model: SemanticModel, graph: ReachGraph) -> ResolvedSegment:
    """セグメント仕様を semantic model と突き合わせる。Stage 2 の検査5〜15を当て、最初の失敗で止める。"""
    return _Resolver(spec.population, model, graph).resolve(spec)
