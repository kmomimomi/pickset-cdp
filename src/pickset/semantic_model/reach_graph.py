"""データセット間の到達グラフ。関係を無向の辺として持ち、各ホップに一側へ・多側へのどちらかの向きを付ける。"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from pickset.datatypes import FROM_ONE_CARDINALITIES, TO_ONE_CARDINALITIES

if TYPE_CHECKING:  # semantic_model の検証が ReachGraph を使うので、型の参照だけにして循環を避ける
    from pickset.semantic_model.model import Relationship, SemanticModel


class Direction(Enum):
    TO_ONE = "to_one"
    TO_MANY = "to_many"


@dataclass(frozen=True)
class Hop:
    relationship: Relationship
    source: str
    target: str
    direction: Direction


ReachPath = tuple[Hop, ...]


def _hops_of(relationship: Relationship) -> tuple[Hop, Hop]:
    """関係から、from から to へのホップと to から from へのホップを作る。"""
    forward_to_one = relationship.cardinality in TO_ONE_CARDINALITIES
    backward_to_one = relationship.cardinality in FROM_ONE_CARDINALITIES
    forward = Hop(
        relationship, relationship.from_dataset, relationship.to_dataset,
        Direction.TO_ONE if forward_to_one else Direction.TO_MANY,
    )
    backward = Hop(
        relationship, relationship.to_dataset, relationship.from_dataset,
        Direction.TO_ONE if backward_to_one else Direction.TO_MANY,
    )
    return forward, backward


class ReachGraph:
    def __init__(self, adjacency: dict[str, tuple[Hop, ...]]) -> None:
        self._adjacency = adjacency

    def __eq__(self, other: object) -> bool:
        # SemanticModel がグラフを持つので、モデルどうしの比較がここに来る
        return isinstance(other, ReachGraph) and self._adjacency == other._adjacency

    @classmethod
    def from_model(cls, model: SemanticModel) -> ReachGraph:
        lists: dict[str, list[Hop]] = {d.id: [] for d in model.datasets}
        for relationship in model.relationships:
            for hop in _hops_of(relationship):
                lists.setdefault(hop.source, []).append(hop)
        return cls({key: tuple(hops) for key, hops in lists.items()})

    def path(self, source: str, target: str) -> ReachPath | None:
        if source == target:
            return ()
        visited = {source}
        queue: deque[tuple[str, ReachPath]] = deque([(source, ())])
        while queue:
            current, so_far = queue.popleft()
            for hop in self._adjacency.get(current, ()):
                if hop.target in visited:
                    continue
                if hop.target == target:
                    return (*so_far, hop)
                visited.add(hop.target)
                queue.append((hop.target, (*so_far, hop)))
        return None

    def simple_path_count(self, source: str, target: str) -> int:
        if source == target:
            return 1
        return self._count(source, target, {source})

    def _count(self, current: str, target: str, visited: set[str]) -> int:
        total = 0
        for hop in self._adjacency.get(current, ()):
            if hop.target in visited:
                continue
            if hop.target == target:
                total += 1
                continue
            visited.add(hop.target)
            total += self._count(hop.target, target, visited)
            visited.remove(hop.target)
        return total


def leading_to_many_hops(path: ReachPath) -> ReachPath:
    count = 0
    for hop in path:
        if hop.direction is not Direction.TO_MANY:
            break
        count += 1
    return path[:count]


def is_valid_shape(path: ReachPath) -> bool:
    """経路が (多側へ)*(一側へ)* の形か。"""
    remaining = path[len(leading_to_many_hops(path)):]
    return all(hop.direction is Direction.TO_ONE for hop in remaining)
