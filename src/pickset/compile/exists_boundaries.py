"""述語木の NNF 正規化と EXISTS 境界の導出（`sql-generation.md`「6. 到達グラフとJOIN導出」）。"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import chain
from typing import Literal, assert_never

from pickset.compile.references import FieldReference
from pickset.compile.resolved import (
    ResolvedBooleanExpression,
    ResolvedEscapeHatchPredicate,
    ResolvedNotExpression,
    ResolvedPredicate,
    ResolvedPredicateExpression,
)
from pickset.segment_spec.spec import Value
from pickset.semantic_model.reach_graph import Hop, ReachPath


@dataclass(frozen=True)
class FromScope:
    """1つの `FROM` の起点データセットと、そこに並べる一側へのホップ（登録順、到達先1つにつき1本）。"""

    root: str
    to_one_hops: tuple[Hop, ...]

    @classmethod
    def of(cls, root: str, *hop_groups: Iterable[Hop]) -> FromScope:
        """ホップの組を順に並べ、到達先がすでにあるホップは捨てて作る。"""
        to_one_hops: list[Hop] = []
        for hop in chain.from_iterable(hop_groups):
            if all(registered.target != hop.target for registered in to_one_hops):
                to_one_hops.append(hop)
        return cls(root, tuple(to_one_hops))


@dataclass(frozen=True)
class PredicateAtom:
    op: str
    value: Value
    references: tuple[FieldReference, ...]
    expansion_chain: ReachPath
    negated: bool


@dataclass(frozen=True)
class EscapeHatchAtom:
    expression: str
    tags: tuple[tuple[str, FieldReference], ...]
    expansion_chain: ReachPath
    negated: bool


@dataclass(frozen=True)
class BooleanNode:
    op: Literal["and", "or"]
    children: tuple[PredicateNode, ...]


@dataclass(frozen=True)
class ExistsNode:
    hop: Hop
    scope: FromScope
    body: PredicateNode


type PredicateNode = PredicateAtom | EscapeHatchAtom | BooleanNode | ExistsNode


@dataclass(frozen=True)
class _UnplacedBoolean:
    """境界を置く前の `and` / `or`。子は ExistsNode を含まない。"""

    op: Literal["and", "or"]
    children: tuple[_UnplacedNode, ...]


type _UnplacedNode = PredicateAtom | EscapeHatchAtom | _UnplacedBoolean


def _dual(op: Literal["and", "or"]) -> Literal["and", "or"]:
    return "or" if op == "and" else "and"


def place_exists_boundaries(
    expression: ResolvedPredicateExpression, origin: str
) -> tuple[PredicateNode, FromScope]:
    """述語木に EXISTS 境界を置く。2つ目の戻り値は、境界の外側の `FROM`（起点は `origin`）。"""
    tree = _to_unplaced(expression, negated=False)
    placer = _Placer()
    node = placer.place(tree, exists_level=0)
    return node, FromScope.of(origin, placer.scopes[0])


def _to_unplaced(expression: ResolvedPredicateExpression, negated: bool) -> _UnplacedNode:
    """`not` を De Morgan で原子まで押し下げ（NNF）、否定を原子の `negated` に移す。`op` は反転しない。"""
    match expression:
        case ResolvedPredicate(op=op, value=value, references=references, expansion_chain=expansion_chain):
            return PredicateAtom(op, value, references, expansion_chain, negated)
        case ResolvedEscapeHatchPredicate(expression=text, tags=tags, expansion_chain=expansion_chain):
            return EscapeHatchAtom(text, tags, expansion_chain, negated)
        case ResolvedBooleanExpression(op=op, nodes=nodes):
            return _UnplacedBoolean(
                _dual(op) if negated else op, tuple(_to_unplaced(node, negated) for node in nodes)
            )
        case ResolvedNotExpression(node=inner):
            return _to_unplaced(inner, not negated)
        case _:
            assert_never(expression)


def _atom_references(atom: PredicateAtom | EscapeHatchAtom) -> tuple[FieldReference, ...]:
    match atom:
        case PredicateAtom(references=references):
            return references
        case EscapeHatchAtom(tags=tags):
            return tuple(reference for _, reference in tags)
        case _:
            assert_never(atom)


def _atom_expansion(atom: PredicateAtom | EscapeHatchAtom, exists_level: int) -> Hop | None:
    """EXISTS の段 `exists_level` での原子の展開先。展開の並びの `exists_level` 番目の多側へのホップである。

    展開の並びがそこまで無ければ None。
    """
    return atom.expansion_chain[exists_level] if exists_level < len(atom.expansion_chain) else None


def _subtree_expansions(node: _UnplacedNode, exists_level: int) -> tuple[Hop | None, ...]:
    """部分木の原子の展開先を、重複を除いて出現順に返す。"""
    match node:
        case PredicateAtom() | EscapeHatchAtom():
            return (_atom_expansion(node, exists_level),)
        case _UnplacedBoolean(children=children):
            expansions: list[Hop | None] = []
            for child in children:
                for expansion in _subtree_expansions(child, exists_level):
                    if expansion not in expansions:
                        expansions.append(expansion)
            return tuple(expansions)
        case _:
            assert_never(node)


def _flatten_and(children: tuple[_UnplacedNode, ...]) -> list[_UnplacedNode]:
    flat: list[_UnplacedNode] = []
    for child in children:
        if isinstance(child, _UnplacedBoolean) and child.op == "and":
            flat.extend(_flatten_and(child.children))
        else:
            flat.append(child)
    return flat


def _group_by_required_expansion(
    children: tuple[_UnplacedNode, ...], exists_level: int
) -> list[tuple[Hop | None, list[_UnplacedNode]]]:
    """`and` の子を、必須の展開先ごとの組に分ける。組の位置は最初の子の位置。

    展開先が1つに定まる子は、その展開先を必須にする。必須の展開先 h を持つ兄弟のうち、
    展開先が h と基底側（None）だけの子は、h の組に入る。
    それ以外の子は、1つずつの組（展開先は None）になる。
    """
    flat = _flatten_and(children)
    expansion_sets = [set(_subtree_expansions(child, exists_level)) for child in flat]
    required: list[Hop] = []
    for expansions in expansion_sets:
        if len(expansions) == 1:
            (only,) = expansions
            if only is not None and only not in required:
                required.append(only)
    groups: list[tuple[Hop | None, list[_UnplacedNode]]] = []
    index: dict[Hop, int] = {}
    for child, expansions in zip(flat, expansion_sets, strict=True):
        hop = next((h for h in required if h in expansions and expansions <= {h, None}), None)
        if hop is None:
            groups.append((None, [child]))
        elif hop in index:
            groups[index[hop]][1].append(child)
        else:
            index[hop] = len(groups)
            groups.append((hop, [child]))
    return groups


class _Placer:
    """境界を置きながら、各スコープの一側へのホップを原子の宣言順に登録する。"""

    def __init__(self) -> None:
        # 添字は EXISTS の段。0 は境界の外側の FROM、d は d 本目の多側へのホップの到達先を起点にした FROM。
        # 到達先の重複は、`FromScope.of` が除く
        self.scopes: list[list[Hop]] = [[]]

    def place(self, node: _UnplacedNode, exists_level: int) -> PredicateNode:
        expansions = _subtree_expansions(node, exists_level)
        if len(expansions) == 1 and expansions[0] is not None:
            return self._wrap(expansions[0], node, exists_level)
        match node:
            case PredicateAtom() | EscapeHatchAtom():
                # 展開先が1つで None でなければ上で包んでいるので、ここに来る原子は基底側にある
                self._register_to_one_hops(node)
                return node
            case _UnplacedBoolean(op="and", children=children) if expansions != (None,):
                placed: list[PredicateNode] = []
                for hop, members in _group_by_required_expansion(children, exists_level):
                    if hop is None or len(members) == 1:
                        placed.extend(self.place(member, exists_level) for member in members)
                    else:
                        placed.append(self._wrap(hop, _UnplacedBoolean("and", tuple(members)), exists_level))
                return placed[0] if len(placed) == 1 else BooleanNode("and", tuple(placed))
            case _UnplacedBoolean(op=op, children=children):
                return BooleanNode(op, tuple(self.place(child, exists_level) for child in children))
            case _:
                assert_never(node)

    def _wrap(self, hop: Hop, node: _UnplacedNode, exists_level: int) -> ExistsNode:
        self.scopes.append([])
        body = self.place(node, exists_level + 1)
        to_one_hops = self.scopes.pop()
        return ExistsNode(hop, FromScope.of(hop.target, to_one_hops), body)

    def _register_to_one_hops(self, atom: PredicateAtom | EscapeHatchAtom) -> None:
        """原子の各参照の一側へのホップを、参照の先頭の多側へのホップの本数に当たる段のスコープに登録する。"""
        for reference in _atom_references(atom):
            self.scopes[len(reference.leading_to_many_hops)].extend(reference.trailing_to_one_hops)
