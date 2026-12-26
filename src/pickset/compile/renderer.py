"""論理プランを SQL に描画する。

`sql-generation.md`「2. 3層構造」「4. 属性サブセグメント」「5. 集約サブセグメント」に従う。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import assert_never

from sqlglot import exp

from pickset.compile import identifiers
from pickset.compile.exists_boundaries import (
    BooleanNode,
    EscapeHatchAtom,
    ExistsNode,
    FromScope,
    PredicateAtom,
    PredicateNode,
)
from pickset.compile.planner import (
    AggregateSubsegmentNode,
    AttributeSubsegmentNode,
    LogicalNode,
    LogicalPlan,
    SetOperationNode,
)
from pickset.compile.references import FieldReference
from pickset.compile.resolved import ResolvedMetricHaving, ResolvedSqlHaving
from pickset.compile.sql_builder import (
    and_all,
    column,
    metric_aggregate,
    or_all,
    parse_condition,
    predicate_condition,
    value_expression,
)
from pickset.dialect import DIALECT
from pickset.segment_spec.spec import FieldValue, Value
from pickset.segment_spec.tags import replace_tags
from pickset.semantic_model.model import Dataset, Relationship, SemanticModel
from pickset.semantic_model.reach_graph import Hop

# population の別名（`sql-generation.md`「3. 識別子」）
POPULATION_ALIAS = "p"


@dataclass
class RenderContext:
    model: SemanticModel
    population: Dataset
    # 定義順の CTE。子を先に登録する
    ctes: list[tuple[str, exp.Query]] = field(default_factory=list)

    @property
    def population_key_column(self) -> str:
        key = self.population.population_key
        assert key is not None
        key_field = self.population.field(key)
        assert key_field is not None
        return key_field.expression

    def register(self, name: str, query: exp.Query) -> None:
        """CTE を登録する。同じ名前の CTE は1つだけ定義する。"""
        if all(registered != name for registered, _ in self.ctes):
            self.ctes.append((name, query))


class ScopeAliases:
    """1つの `FromScope` の別名を引き、一側へのホップの `LEFT JOIN` を描く。

    `sql-generation.md`「6. 到達グラフとJOIN導出」の「一側へのホップ」と時点解決に従う。
    各ホップの別名は、出発側の別名を種にした連鎖別名である。到達先データセット1つにつき別名は1つである。
    """

    def __init__(self, scope: FromScope, root_alias: str, model: SemanticModel) -> None:
        self._scope = scope
        self._model = model
        self._aliases: dict[str, str] = {scope.root: root_alias}
        for hop in scope.to_one_hops:
            target = model.require_dataset(hop.target)
            previous = self._aliases[hop.source]
            self._aliases[hop.target] = identifiers.chain_alias(previous, hop.relationship, target.physical_table)

    def alias_for(self, to_one_hops: tuple[Hop, ...]) -> str:
        """一側へのホップの並びを先頭から辿り、最後に着いたデータセットの別名を返す。空なら起点の別名を返す。"""
        dataset = self._scope.root
        for hop in to_one_hops:
            assert hop.source == dataset, f"ホップ {hop.relationship.name} は {dataset} から出ていません"
            assert hop.target in self._aliases, f"{hop.target} への一側へのホップが FromScope に登録されていません"
            dataset = hop.target
        return self._aliases[dataset]

    def joins(self) -> list[exp.Join]:
        """`FromScope.to_one_hops` の順に `LEFT JOIN <source> AS <別名> ON <on の全条件を AND>` を返す。"""
        return [self._join(hop) for hop in self._scope.to_one_hops]

    @property
    def root_alias(self) -> str:
        """起点データセットの別名。"""
        return self._aliases[self._scope.root]

    @property
    def root(self) -> str:
        """起点データセットの ID。"""
        return self._scope.root

    def _join(self, hop: Hop) -> exp.Join:
        relationship = hop.relationship
        # ON 条件は辿る向きに関わらず、関係の from 側を左、to 側を右に置く
        on = _relationship_condition(
            self._model,
            relationship,
            self._aliases[relationship.from_dataset],
            self._aliases[relationship.to_dataset],
        )
        target = self._model.require_dataset(hop.target)
        return exp.Join(
            this=exp.alias_(exp.to_table(target.source, dialect=DIALECT), self._aliases[hop.target], table=True),
            side="LEFT",
            on=on,
        )


def _relationship_condition(
    model: SemanticModel, relationship: Relationship, from_alias: str, to_alias: str
) -> exp.Expr:
    """関係の `on[]` を宣言順に `<from 側の別名>.<from 列> <op> <to 側の別名>.<to 列>` にし、AND で結ぶ。"""
    from_dataset = model.require_dataset(relationship.from_dataset)
    to_dataset = model.require_dataset(relationship.to_dataset)
    conditions = []
    for condition in relationship.on:
        from_field = from_dataset.field(condition.from_field)
        to_field = to_dataset.field(condition.to_field)
        assert from_field is not None and to_field is not None, f"関係 {relationship.name} の列がありません"
        conditions.append(
            predicate_condition(
                condition.op, column(from_alias, from_field.expression), column(to_alias, to_field.expression)
            )
        )
    return and_all(conditions)


def render_sql(plan: LogicalPlan, model: SemanticModel) -> str:
    population = model.require_dataset(plan.population)
    context = RenderContext(model, population)
    top = _render_node(plan.root, context)
    key_column = context.population_key_column
    query = exp.select(column(top, key_column)).from_(exp.to_table(top, dialect=DIALECT))
    query.set(
        "with_",
        exp.With(
            expressions=[
                exp.CTE(this=cte, alias=exp.TableAlias(this=exp.to_identifier(name))) for name, cte in context.ctes
            ]
        ),
    )
    return query.sql(dialect=DIALECT, pretty=True, identify=True)


def _render_node(node: LogicalNode, context: RenderContext) -> str:
    """ノードの CTE を context に登録し、CTE 名を返す。"""
    match node:
        case AttributeSubsegmentNode():
            return _render_attribute_subsegment(node, context)
        case AggregateSubsegmentNode():
            return _render_aggregate_subsegment(node, context)
        case SetOperationNode():
            return _render_set_operation(node, context)
        case _:
            assert_never(node)


def _render_set_operation(node: SetOperationNode, context: RenderContext) -> str:
    """子の CTE を集合演算で組み、CTE を1つ登録する。子は書かれた順のままにする。

    `SELECT <pk> FROM <子>` を左から順に1つずつ演算子で繋ぎ、`(子1 <演算子> 子2) <演算子> 子3` の形にする。
    """
    child_names = [_render_node(child, context) for child in node.nodes]
    name = identifiers.set_operation_cte_name(node.op, child_names)
    key_column = context.population_key_column
    members = [
        exp.select(column(child, key_column)).from_(exp.to_table(child, dialect=DIALECT)) for child in child_names
    ]
    query: exp.Query = members[0]
    for member in members[1:]:
        match node.op:
            case "union":
                query = exp.union(query, member, distinct=True, dialect=DIALECT)
            case "intersect":
                query = exp.intersect(query, member, distinct=True, dialect=DIALECT)
            case "except":
                query = exp.except_(query, member, distinct=True, dialect=DIALECT)
            case _:
                assert_never(node.op)
    context.register(name, query)
    return name


def _render_attribute_subsegment(node: AttributeSubsegmentNode, context: RenderContext) -> str:
    name = identifiers.attribute_cte_name(node.hash_input)
    aliases = ScopeAliases(node.scope, POPULATION_ALIAS, context.model)
    source = exp.to_table(context.population.source, dialect=DIALECT)
    query = exp.select(column(POPULATION_ALIAS, context.population_key_column)).from_(
        exp.alias_(source, POPULATION_ALIAS, table=True)
    )
    _set_joins(query, aliases)
    # Select.where() は内部で exp.and_ と同じ結合を通る。exp.and_ は使わない決まりなので、Where を直接置く
    query.set("where", exp.Where(this=_render_predicate(node.where, (aliases,), context.model)))
    context.register(name, query)
    return name


def _render_aggregate_subsegment(node: AggregateSubsegmentNode, context: RenderContext) -> str:
    """`p LEFT JOIN (事前集約) AS a_<h> ON p.<pk> = a_<h>.key_<キー列> WHERE <判定>` を描く。

    事前集約の `FROM` には、`FromScope` の一側へのホップを `LEFT JOIN` で並べる。
    キー列と `GROUP BY` は、キー解決の最後のホップの出発側の別名に置く（多段キー解決）。
    """
    name = identifiers.aggregate_cte_name(node.hash_input)
    subquery_alias = identifiers.aggregate_subquery_alias(node.hash_input)
    main = identifiers.main_alias(name)
    dataset = context.model.require_dataset(node.dataset)
    aliases = ScopeAliases(node.scope, main, context.model)
    key_alias = aliases.alias_for(node.key_join_hops)

    key_name = identifiers.key_column_name(node.key_column.expression)
    match node.having:
        case ResolvedMetricHaving():
            metric_select, judgement = _render_metric_having(node.having, aliases, subquery_alias)
        case ResolvedSqlHaving():
            metric_select, judgement = _render_sql_having(node.having, aliases, subquery_alias)
        case _:
            assert_never(node.having)

    aggregation = exp.select(
        exp.alias_(column(key_alias, node.key_column.expression), key_name),
        metric_select,
    ).from_(exp.alias_(exp.to_table(dataset.source, dialect=DIALECT), main, table=True))
    _set_joins(aggregation, aliases)
    if node.where is not None:
        aggregation.set("where", exp.Where(this=_render_predicate(node.where, (aliases,), context.model)))
    aggregation = aggregation.group_by(column(key_alias, node.key_column.expression))

    key_column = context.population_key_column
    join = exp.Join(
        this=exp.Subquery(this=aggregation, alias=exp.TableAlias(this=exp.to_identifier(subquery_alias))),
        side="LEFT",
        on=exp.EQ(this=column(POPULATION_ALIAS, key_column), expression=column(subquery_alias, key_name)),
    )
    query = exp.select(column(POPULATION_ALIAS, key_column)).from_(
        exp.alias_(exp.to_table(context.population.source, dialect=DIALECT), POPULATION_ALIAS, table=True)
    )
    query.set("joins", [join])
    query.set("where", exp.Where(this=judgement))
    context.register(name, query)
    return name


def _set_joins(query: exp.Select, aliases: ScopeAliases) -> None:
    joins = aliases.joins()
    if joins:
        query.set("joins", joins)


def _render_metric_having(
    having: ResolvedMetricHaving, aliases: ScopeAliases, subquery_alias: str
) -> tuple[exp.Expr, exp.Expr]:
    """事前集約の SELECT に置くメトリック列と、外側の WHERE に置く判定を返す。

    メトリック式の列は、resolver が解決した参照の経路で別名を引く。修飾なしの列はメトリックのデータセットの列である。
    """
    metric = having.metric

    def column_for(table: str | None, field_name: str) -> exp.Column:
        dataset_id = table if table is not None else metric.dataset
        reference = next(
            (
                candidate
                for candidate in having.metric_references
                if candidate.dataset_id == dataset_id and candidate.field.name == field_name
            ),
            None,
        )
        assert reference is not None, f"メトリック {metric.name} の列 {dataset_id}.{field_name} が解決されていません"
        return column(aliases.alias_for(reference.path), reference.field.expression)

    aggregate = metric_aggregate(metric.expression, column_for)
    metric_name = identifiers.metric_column_name(aggregate.function, aggregate.distinct, aggregate.physical_column)
    left: exp.Expr = column(subquery_alias, metric_name)
    if metric.has_default:
        left = exp.Coalesce(this=left, expressions=[value_expression(metric.default_value, metric.datatype)])
    judgement = predicate_condition(having.op, left, _right_side(having.value, metric.datatype))
    return exp.alias_(aggregate.expression, metric_name), judgement


def _render_sql_having(
    having: ResolvedSqlHaving, aliases: ScopeAliases, subquery_alias: str
) -> tuple[exp.Expr, exp.Expr]:
    """事前集約の SELECT に置く `(<式>) AS <flag列名>` と、外側の WHERE に置く判定を返す。

    `sql-generation.md`「10. エスケープハッチの挿入位置」に従う。
    flag 列名には、物理列名ではなくタグに書かれた field 名を使う（「3. 識別子」）。
    """
    expression = _expand_tags(having.expression, having.tags, (aliases,))
    flag_name = identifiers.flag_column_name([token for token, _ in having.tags])
    judgement: exp.Expr = column(subquery_alias, flag_name)
    if having.default_value is not None:
        judgement = exp.Coalesce(this=judgement, expressions=[exp.Boolean(this=having.default_value)])
    return exp.alias_(exp.Paren(this=expression), flag_name), judgement


def _render_escape_hatch(atom: EscapeHatchAtom, scopes: tuple[ScopeAliases, ...]) -> exp.Expr:
    """述語エスケープハッチを1つの原子として描く。`negated` なら `NOT (...)` で包む。"""
    condition = _expand_tags(atom.expression, atom.tags, scopes)
    if atom.negated:
        return exp.Not(this=exp.Paren(this=condition))
    return condition


def _expand_tags(
    expression: str, tags: tuple[tuple[str, FieldReference], ...], scopes: tuple[ScopeAliases, ...]
) -> exp.Expr:
    """各タグを `"<別名>"."<物理列名>"` に置き換えてからパースする。タグの外側の文字列は書き換えない。"""
    references = dict(tags)

    def replacement(token: str) -> str:
        return _reference_column(references[token], scopes).sql(dialect=DIALECT, identify=True)

    return parse_condition(replace_tags(expression, replacement))


def _right_side(value: Value, left_datatype: str) -> exp.Expr | tuple[exp.Expr, ...] | None:
    """値の右辺を描画する。`FieldValue` は呼び出し側で列にする。"""
    match value:
        case FieldValue():
            # 述語の field は `_render_atom` が列にする。having の value に field は書けない
            # （セグメント仕様の検査9。resolver が確かめる）
            raise AssertionError("field の値は列として描画します")
        case tuple():
            return tuple(value_expression(element, left_datatype) for element in value)
        case None:
            return None
        case _:
            return value_expression(value, left_datatype)


def _render_predicate(node: PredicateNode, scopes: tuple[ScopeAliases, ...], model: SemanticModel) -> exp.Expr:
    """述語木を描画する。

    `scopes` はEXISTS の段の順に並べた `ScopeAliases` である。
    先頭はサブセグメント直下の `FROM`、末尾は今いる EXISTS の `FROM` である。
    """
    match node:
        case PredicateAtom():
            return _render_atom(node, scopes)
        case EscapeHatchAtom():
            return _render_escape_hatch(node, scopes)
        case BooleanNode(op=op, children=children):
            conditions = [_render_predicate(child, scopes, model) for child in children]
            return and_all(conditions) if op == "and" else or_all(conditions)
        case ExistsNode():
            return _render_exists(node, scopes, model)
        case _:
            assert_never(node)


def _render_exists(node: ExistsNode, scopes: tuple[ScopeAliases, ...], model: SemanticModel) -> exp.Exists:
    """多側へのホップを `EXISTS (SELECT 1 FROM <到達先> [一側への JOIN] WHERE <相関条件> AND <本体>)` で描く。

    多側への到達は JOIN にしない。JOIN にすると行が増え、重複なし集合が崩れる。
    `why-this-structure.md`「重複なし集合をどう守るか」に従う。
    """
    outer = scopes[-1]
    hop = node.hop
    assert hop.source == outer.root, f"多側へのホップ {hop.relationship.name} は {outer.root} から出ていません"
    target = model.require_dataset(hop.target)
    inner_root_alias = identifiers.chain_alias(outer.root_alias, hop.relationship, target.physical_table)
    inner = ScopeAliases(node.scope, inner_root_alias, model)

    # 相関条件は辿る向きに関わらず、関係の from 側を左、to 側を右に置く
    relationship = hop.relationship
    if hop.source == relationship.from_dataset:
        correlation = _relationship_condition(model, relationship, outer.root_alias, inner_root_alias)
    else:
        correlation = _relationship_condition(model, relationship, inner_root_alias, outer.root_alias)
    body = _render_predicate(node.body, (*scopes, inner), model)

    query = exp.select(exp.Literal.number(1)).from_(
        exp.alias_(exp.to_table(target.source, dialect=DIALECT), inner_root_alias, table=True)
    )
    _set_joins(query, inner)
    query.set("where", exp.Where(this=and_all([correlation, body])))
    return exp.Exists(this=query)


def _render_atom(atom: PredicateAtom, scopes: tuple[ScopeAliases, ...]) -> exp.Expr:
    left_reference = atom.references[0]
    left = _reference_column(left_reference, scopes)
    if isinstance(atom.value, FieldValue):
        right: exp.Expr | tuple[exp.Expr, ...] | None = _reference_column(atom.references[1], scopes)
    else:
        right = _right_side(atom.value, left_reference.field.datatype)
    condition = predicate_condition(atom.op, left, right)
    if atom.negated:
        return exp.Not(this=exp.Paren(this=condition))
    return condition


def _reference_column(reference: FieldReference, scopes: tuple[ScopeAliases, ...]) -> exp.Column:
    """参照の列を、経路の到達先の別名で修飾する。

    経路の先頭の多側へのホップが `n` 本なら、EXISTS の段 `n` の `ScopeAliases` で残りの一側へのホップを辿る。
    `n` が0ならサブセグメント直下の `ScopeAliases` で引く。
    """
    assert len(reference.leading_to_many_hops) < len(scopes), (
        f"{reference.dataset_id} の列が、多側へのホップの数より浅い EXISTS で参照されています"
    )
    aliases = scopes[len(reference.leading_to_many_hops)]
    return column(aliases.alias_for(reference.trailing_to_one_hops), reference.field.expression)
