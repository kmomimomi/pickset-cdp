"""semantic model の型。外から来た dict を検査しながら作る不変の値。

モデルを作れた時点で、`semantic-model.md` の検査 1 以外の全検査を通っている（検査 1 は `semantic_model/parser.py`）。
形の宣言と 1 つの値で決まる検査（3・4・10・11・13）はフィールドの検証で、複数の値にまたがる検査は
`SemanticModel` の検証で行う。
"""

from typing import Any

import pydantic
from pydantic import BaseModel, ConfigDict, PrivateAttr, ValidationInfo, field_validator, model_validator

from pickset.check_errors import check_error
from pickset.datatypes import CARDINALITIES, DATATYPES, JOIN_OPS, scalar_compatible
from pickset.semantic_model import checks
from pickset.semantic_model.reach_graph import ReachGraph


class _Model(BaseModel):
    # Ossie の拡張フィールド（description、primary_key など）は読み捨てる。
    model_config = ConfigDict(frozen=True, extra="ignore", populate_by_name=True)


def _one_of(value: Any, allowed: frozenset[str], label: str) -> Any:
    if not (isinstance(value, str) and value in allowed):
        raise check_error(3, "{label} が enum に含まれない: {value}", label=label, value=repr(value))
    return value


class Field(_Model):
    name: str
    expression: str
    datatype: str

    @field_validator("name")
    @classmethod
    def _no_dots(cls, value: str) -> str:
        if "." in value:
            raise check_error(11, "field name にドットが含まれる: {value}", value=value)
        return value

    @field_validator("datatype", mode="before")
    @classmethod
    def _known_datatype(cls, value: Any) -> Any:
        return _one_of(value, DATATYPES, "datatype")


class Dataset(_Model):
    id: str
    name: str
    source: str
    fields: tuple[Field, ...] = ()
    population_key: str | None = None

    @field_validator("id")
    @classmethod
    def _no_dots(cls, value: str) -> str:
        if "." in value:
            raise check_error(10, "データセット id にドットが含まれる: {value}", value=value)
        return value

    @field_validator("population_key")
    @classmethod
    def _is_a_field(cls, value: str | None, info: ValidationInfo) -> str | None:
        # fields の検証に失敗したときは info.data に fields が無い。その検査は fields の側で報告される。
        if value is not None and "fields" in info.data and value not in {f.name for f in info.data["fields"]}:
            raise check_error(
                4, "population_key がデータセット {id} の field 名ではない: {value!r}",
                id=info.data.get("id"), value=value,
            )
        return value

    def field(self, name: str) -> Field | None:
        for candidate in self.fields:
            if candidate.name == name:
                return candidate
        return None

    @property
    def physical_table(self) -> str:
        return self.source.rsplit(".", 1)[-1]


class OnCondition(_Model):
    from_field: str = pydantic.Field(alias="from")
    op: str
    to_field: str = pydantic.Field(alias="to")

    @field_validator("op", mode="before")
    @classmethod
    def _known_op(cls, value: Any) -> Any:
        return _one_of(value, JOIN_OPS, "op")


class Relationship(_Model):
    name: str
    from_dataset: str = pydantic.Field(alias="from")
    to_dataset: str = pydantic.Field(alias="to")
    cardinality: str
    # 空の on は JOIN の条件を作れない。spec に番号が無いので、形の誤り（仮の検査14）として報告する
    on: tuple[OnCondition, ...] = pydantic.Field(min_length=1)

    @field_validator("cardinality", mode="before")
    @classmethod
    def _known_cardinality(cls, value: Any) -> Any:
        return _one_of(value, CARDINALITIES, "cardinality")


class Metric(_Model):
    name: str
    dataset: str
    datatype: str
    expression: str
    default_value: Any = None

    @property
    def has_default(self) -> bool:
        return "default_value" in self.model_fields_set

    @field_validator("datatype", mode="before")
    @classmethod
    def _known_datatype(cls, value: Any) -> Any:
        return _one_of(value, DATATYPES, "datatype")

    @field_validator("default_value")
    @classmethod
    def _compatible_with_datatype(cls, value: Any, info: ValidationInfo) -> Any:
        # 既定値は検証されないので、このメソッドは default_value が書かれたときだけ動く。
        datatype = info.data.get("datatype")
        if datatype is not None and not scalar_compatible(value, datatype):
            raise check_error(
                13, "default_value {value!r} が datatype {datatype} と互換でない", value=value, datatype=datatype
            )
        return value


class SemanticModel(_Model):
    datasets: tuple[Dataset, ...] = ()
    relationships: tuple[Relationship, ...] = ()
    metrics: tuple[Metric, ...] = ()
    # 検証の中で作る到達グラフ。model_copy(update=...) で作り直したモデルには、古いグラフが残る
    _reach_graph: ReachGraph = PrivateAttr()

    @model_validator(mode="after")
    def _check_cross_references(self) -> "SemanticModel":
        """複数の値にまたがる検査を、番号順に行う。最初の失敗で止まる。"""
        checks.check_duplicates(self)
        checks.check_has_population(self)
        checks.check_relationship_endpoints(self)
        checks.check_acyclic(self)
        graph = ReachGraph.from_model(self)
        self._reach_graph = graph
        checks.check_single_population_path(self, graph)
        checks.check_population_cardinality(self)
        checks.check_metric_expressions(self, graph)
        return self

    def dataset(self, id: str) -> Dataset | None:
        for candidate in self.datasets:
            if candidate.id == id:
                return candidate
        return None

    def require_dataset(self, id: str) -> Dataset:
        """あるはずのデータセットを引く。検査を通った参照に使う。無ければ内部の不変条件の違反である。"""
        dataset = self.dataset(id)
        assert dataset is not None, f"データセット {id} がありません"
        return dataset

    def metric(self, name: str) -> Metric | None:
        for candidate in self.metrics:
            if candidate.name == name:
                return candidate
        return None

    @property
    def reach_graph(self) -> ReachGraph:
        """データセット間の到達グラフ。検証の中で1回だけ作る。"""
        return self._reach_graph

    @property
    def populations(self) -> tuple[Dataset, ...]:
        return tuple(d for d in self.datasets if d.population_key is not None)
