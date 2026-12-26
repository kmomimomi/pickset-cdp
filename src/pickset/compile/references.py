"""field の参照トークンを、semantic model に当てて解決する（`segment-spec.md`「Reachable Fields」）。"""

from dataclasses import dataclass

from pickset.semantic_model.model import Field, SemanticModel
from pickset.semantic_model.reach_graph import ReachGraph, ReachPath, leading_to_many_hops


@dataclass(frozen=True)
class FieldReference:
    """参照トークンが指す field と、起点からその field のデータセットへの経路。"""

    dataset_id: str
    field: Field
    path: ReachPath

    @property
    def leading_to_many_hops(self) -> ReachPath:
        """経路の先頭から続く多側へのホップ。"""
        return leading_to_many_hops(self.path)

    @property
    def trailing_to_one_hops(self) -> ReachPath:
        """経路のうち、先頭の多側へのホップより後ろの一側へのホップ。"""
        return self.path[len(self.leading_to_many_hops):]


def resolve_reference(token: str, origin: str, model: SemanticModel, graph: ReachGraph) -> FieldReference | None:
    """参照トークンを起点から解決する。ドットなしは起点の field を指す。見つからなければ None。"""
    dataset_id, _, field_name = token.rpartition(".")
    if not dataset_id:
        dataset_id = origin
    dataset = model.dataset(dataset_id)
    if dataset is None:
        return None
    field = dataset.field(field_name)
    if field is None:
        return None
    path = graph.path(origin, dataset_id)
    if path is None:
        return None
    return FieldReference(dataset_id, field, path)


def reachable_field_names(origin: str, model: SemanticModel, graph: ReachGraph) -> tuple[str, ...]:
    """起点の field 名と、起点と連結なデータセットの `<id>.<field>` を返す。候補を選ぶ範囲に使う。"""
    origin_dataset = model.dataset(origin)
    names = [field.name for field in origin_dataset.fields] if origin_dataset is not None else []
    for dataset in model.datasets:
        if graph.path(origin, dataset.id) is not None:
            names.extend(f"{dataset.id}.{field.name}" for field in dataset.fields)
    return tuple(names)
