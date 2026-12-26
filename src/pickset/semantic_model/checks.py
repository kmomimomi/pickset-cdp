"""semantic model の参照・グラフ・式の検査（`semantic-model.md` の検査 2・5〜9・12）。

型の宣言だけでは書けない検査を、番号ごとの関数にしたもの。`SemanticModel` の検証が番号順に呼ぶ。
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pickset import sql_inspection
from pickset.datatypes import TO_ONE_CARDINALITIES
from pickset.errors import ValidationError
from pickset.semantic_model.reach_graph import Direction, ReachGraph

if TYPE_CHECKING:
    from pickset.semantic_model.model import SemanticModel

ROOT = "semantic_model[0]"


def _error(check: int, path: str, message: str) -> ValidationError:
    """検査の失敗を表す例外を作って返す。投げるのは呼び出し側である。"""
    return ValidationError("semantic-model", check, path, message)


def _first_duplicate(names: list[Any]) -> int | None:
    """2 回目以降に現れる値の最初の添字を返す。"""
    seen: set[Any] = set()
    for index, name in enumerate(names):
        if name in seen:
            return index
        seen.add(name)
    return None


def check_duplicates(model: SemanticModel) -> None:
    """検査 2: データセット id・関係の name・メトリックの name・データセット内の field name が重複しない。"""
    index = _first_duplicate([d.id for d in model.datasets])
    if index is not None:
        raise _error(2, f"{ROOT}.datasets[{index}].id", f"データセット id が重複している: {model.datasets[index].id}")
    for key, label, items in (("relationships", "関係", model.relationships), ("metrics", "メトリック", model.metrics)):
        index = _first_duplicate([i.name for i in items])
        if index is not None:
            raise _error(2, f"{ROOT}.{key}[{index}].name", f"{label}の name が重複している: {items[index].name}")
    for i, dataset in enumerate(model.datasets):
        index = _first_duplicate([f.name for f in dataset.fields])
        if index is not None:
            raise _error(
                2, f"{ROOT}.datasets[{i}].fields[{index}].name",
                f"データセット {dataset.id} の field name が重複している: {dataset.fields[index].name}",
            )


def check_has_population(model: SemanticModel) -> None:
    """検査 5: population_key を持つデータセットが 1 つ以上ある。"""
    if not model.populations:
        raise _error(5, f"{ROOT}.datasets", "population_key を持つデータセットが無い")


def check_relationship_endpoints(model: SemanticModel) -> None:
    """検査 6: 関係の from / to が実在するデータセットで、on の左右がそれぞれの field 名を指す。"""
    for i, relationship in enumerate(model.relationships):
        base = f"{ROOT}.relationships[{i}]"
        from_dataset = model.dataset(relationship.from_dataset)
        to_dataset = model.dataset(relationship.to_dataset)
        for side, name, dataset in (
            ("from", relationship.from_dataset, from_dataset),
            ("to", relationship.to_dataset, to_dataset),
        ):
            if dataset is None:
                raise _error(6, f"{base}.{side}", f"関係の {side} が実在するデータセットではない: {name!r}")
        assert from_dataset is not None and to_dataset is not None
        for k, condition in enumerate(relationship.on):
            for side, dataset, field_name in (
                ("from", from_dataset, condition.from_field),
                ("to", to_dataset, condition.to_field),
            ):
                if dataset.field(field_name) is None:
                    raise _error(
                        6, f"{base}.on[{k}].{side}",
                        f"on の {side} がデータセット {dataset.id} の field 名ではない: {field_name!r}",
                    )


def check_acyclic(model: SemanticModel) -> None:
    """検査 7: 関係を from から to への辺とみなした有向グラフに閉路が無い。"""
    successors: dict[str, list[str]] = {d.id: [] for d in model.datasets}
    for relationship in model.relationships:
        successors[relationship.from_dataset].append(relationship.to_dataset)
    state: dict[str, int] = {}  # 1: 探索中、2: 完了

    def visit(node: str) -> bool:
        state[node] = 1
        for successor in successors[node]:
            if state.get(successor) == 1:
                return True
            if successor not in state and visit(successor):
                return True
        state[node] = 2
        return False

    for dataset in model.datasets:
        if dataset.id not in state and visit(dataset.id):
            raise _error(7, f"{ROOT}.relationships", "関係の有向グラフに閉路がある")


def check_single_population_path(model: SemanticModel, graph: ReachGraph) -> None:
    """検査 8: 各データセットから population への単純路が合計ちょうど 1 本。"""
    for i, dataset in enumerate(model.datasets):
        total = sum(graph.simple_path_count(dataset.id, population.id) for population in model.populations)
        if total != 1:
            raise _error(
                8, f"{ROOT}.datasets[{i}]",
                f"データセット {dataset.id} から population への単純路が合計 {total} 本ある（1 本でなければならない）",
            )


def check_population_cardinality(model: SemanticModel) -> None:
    """検査 9: population_key を指す関係の cardinality が many_to_one か one_to_one。"""
    for i, relationship in enumerate(model.relationships):
        target = model.dataset(relationship.to_dataset)
        if target is None or target.population_key is None:
            continue
        points_at_key = any(condition.to_field == target.population_key for condition in relationship.on)
        if points_at_key and relationship.cardinality not in TO_ONE_CARDINALITIES:
            allowed = " か ".join(sorted(TO_ONE_CARDINALITIES))
            raise _error(
                9, f"{ROOT}.relationships[{i}].cardinality",
                f"to の population_key を指す関係の cardinality が {relationship.cardinality}"
                f"（{allowed} でなければならない）",
            )


def check_metric_expressions(model: SemanticModel, graph: ReachGraph) -> None:
    """検査 12: メトリック式が参照する列は宣言済みで、dataset から一側へのホップだけの経路で届く。"""
    for i, metric in enumerate(model.metrics):
        if model.dataset(metric.dataset) is None:
            raise _error(
                12, f"{ROOT}.metrics[{i}].dataset", f"dataset が宣言済みのデータセットでない: {metric.dataset}"
            )
        path = f"{ROOT}.metrics[{i}].expression"
        try:
            info = sql_inspection.inspect_metric_expression(metric.expression)
        except sql_inspection.ExpressionParseError as error:
            raise _error(12, path, f"メトリック式をパースできない: {error}") from error
        if not info.has_aggregate:
            raise _error(12, path, f"メトリック式に集約関数が無い: {metric.expression}")
        for table, column in info.columns:
            # 修飾の無い列は metric.dataset の field を指す（resolver も同じ規則で解決する）
            dataset = model.dataset(table if table is not None else metric.dataset)
            if dataset is None or dataset.field(column) is None:
                token = sql_inspection.reference_token(table, column)
                raise _error(12, path, f"メトリック式の列が宣言済みの field でない: {token}")
            if table is None:
                continue
            hops = graph.path(metric.dataset, table)
            if hops is None:
                raise _error(12, path, f"{metric.dataset} から {table}.{column} への経路が無い")
            if any(hop.direction is not Direction.TO_ONE for hop in hops):
                raise _error(
                    12, path, f"{metric.dataset} から {table}.{column} への経路に多側へのホップ（1:N）が含まれる"
                )
