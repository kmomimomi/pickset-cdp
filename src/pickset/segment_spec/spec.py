"""セグメント仕様の型（`segment-spec.md`）。外から来た dict を検査しながら作る不変の値。

モデルを作れた時点で、Stage 1 の検査（検査 2〜4・16〜18）を通っている。検査 1（version）は `segment_spec/parser.py`。
エスケープハッチの構文は、検査の失敗として `escape_hatch_syntax` の型名で報告する。
"""

from __future__ import annotations

import json
from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Discriminator,
    Field,
    ModelWrapValidatorHandler,
    Tag,
    ValidationInfo,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError

from pickset.check_errors import check_error
from pickset.datatypes import HAVING_OPS, PREDICATE_OPS
from pickset.segment_spec.tags import replace_tags, tag_tokens
from pickset.sql_inspection import ExpressionParseError, check_condition_syntax

# is_empty / is_not_empty も value を取らない（G4 の入力、sql-generation.md の op 対応表）
VALUELESS_OPS = ("is_null", "is_not_null", "is_empty", "is_not_empty")
# value を書かなかったことを、書いた null と見分けるための印。
_MISSING: Any = object()

type Scalar = str | int | float | bool | date | datetime


def _json_default(value: Any) -> str:
    if isinstance(value, date | datetime):
        return value.isoformat()
    raise TypeError(f"JSON にできない型です: {type(value).__name__}")


def canonical_json(obj: Any) -> str:
    return json.dumps(
        obj,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=_json_default,
    )


def subsegment_hash_input(declaration: dict) -> str:
    kind = declaration["kind"]
    if kind == "attribute_subsegment":
        selected: dict[str, Any] = {"where": declaration.get("where")}
    elif kind == "aggregate_subsegment":
        selected = {
            "dataset": declaration["dataset"],
            "having": declaration["having"],
        }
        if "where" in declaration:
            selected["where"] = declaration["where"]
    else:
        raise ValueError(f"サブセグメントではない kind です: {kind}")
    return canonical_json(selected)


class _Model(BaseModel):
    # 仕様にないキーは読み捨てる。
    model_config = ConfigDict(frozen=True, extra="ignore")


def _reference_token(token: str) -> str:
    """検査 4。参照トークンのドットは 0 個か 1 個。"""
    if token.count(".") > 1:
        raise check_error(4, "参照トークン {token!r} のドットは 0 個か 1 個にします", token=token)
    return token


class FieldValue(_Model):
    kind: Literal["field"]
    name: str

    @field_validator("name")
    @classmethod
    def _name_is_reference_token(cls, value: str) -> str:
        return _reference_token(value)


class RelativeDate(_Model):
    kind: Literal["relative_date"]
    offset: int = 0
    unit: Literal["day"] = "day"

    @model_validator(mode="after")
    def _unit_with_offset(self) -> RelativeDate:
        if "offset" in self.model_fields_set and "unit" not in self.model_fields_set:
            raise check_error(2, "offset があるときは unit が必要です")
        return self


# 下流の型注釈に使う、素の型。
type Value = Scalar | tuple[Scalar, ...] | FieldValue | RelativeDate | None


def _value_tag(value: Any) -> str:
    """value の入力を、どの型で読むかに振り分ける。"""
    if isinstance(value, dict):
        return value["kind"] if value.get("kind") in ("field", "relative_date") else "unknown_node"
    if isinstance(value, list | tuple):
        return "list"
    return "none" if value is None else "scalar"


# value の欄の型。入力の形で候補を 1 つに絞るので、エラーは関係する候補のものだけになる。
_ValueField = Annotated[
    Annotated[FieldValue, Tag("field")]
    | Annotated[RelativeDate, Tag("relative_date")]
    | Annotated[tuple[Scalar, ...], Tag("list")]
    | Annotated[Scalar, Tag("scalar")]
    | Annotated[None, Tag("none")],
    Discriminator(_value_tag),
]
_ScalarOrNodeField = Annotated[
    Annotated[FieldValue, Tag("field")]
    | Annotated[RelativeDate, Tag("relative_date")]
    | Annotated[Scalar, Tag("scalar")],
    Discriminator(_value_tag),
]


def _escape_hatch_syntax(expression: str) -> None:
    """エスケープハッチの式が、条件式として構文が正しいかを確かめる。"""
    counter = iter(range(len(expression) + 1))
    # renderer がタグを展開する形（"<別名>"."<物理列名>"）と同じ形に置き換える。展開後にだけ壊れる式も、ここで弾く
    placeholder = replace_tags(expression, lambda _token: f'"t"."__tag_{next(counter)}"')
    try:
        check_condition_syntax(placeholder)
    except ExpressionParseError as error:
        raise PydanticCustomError("escape_hatch_syntax", "条件式の構文が不正です", {}) from error


class Predicate(_Model):
    kind: Literal["predicate"]
    field: str
    op: str
    value: _ValueField = Field(default=_MISSING, validate_default=True)

    @field_validator("field")
    @classmethod
    def _field_is_reference_token(cls, value: str) -> str:
        return _reference_token(value)

    @field_validator("op")
    @classmethod
    def _known_op(cls, value: str) -> str:
        if value not in PREDICATE_OPS:
            raise check_error(3, "未知の op です: {value!r}", value=value)
        return value

    @field_validator("value", mode="before")
    @classmethod
    def _value_matches_op(cls, value: Any, info: ValidationInfo) -> Any:
        """検査 3・18。op に応じた value の形を確かめる。"""
        op = info.data.get("op")
        if op is None:  # op の検証に失敗している。その失敗が報告される
            return None
        if op in VALUELESS_OPS:
            if value is not _MISSING:
                raise check_error(3, "{op} には value を書きません", op=op)
            return None
        if value is _MISSING:
            raise check_error(3, "{op} には value が必要です", op=op)
        if op in ("in", "not_in"):
            if not isinstance(value, list) or not value:
                raise check_error(3, "in / not_in の value は空でないリストで書きます")
            for index, element in enumerate(value):
                if not isinstance(element, str | int | float | date):
                    raise check_error(
                        18, "リストの要素は str / int / float / bool / date / datetime にします（{index} 番目）",
                        index=index,
                    )
            return value
        if isinstance(value, list) or value is None:
            raise check_error(3, "value はスカラーか Value Node で書きます")
        return value


class EscapeHatchPredicate(_Model):
    kind: Literal["sql"]
    expression: str

    @field_validator("expression")
    @classmethod
    def _tags(cls, value: str) -> str:
        for token in tag_tokens(value):
            _reference_token(token)
        _escape_hatch_syntax(value)
        return value


class BooleanExpression(_Model):
    kind: Literal["and", "or"]
    nodes: tuple[_PredicateField, ...] = Field(min_length=2)

    @property
    def op(self) -> Literal["and", "or"]:
        return self.kind


class NotExpression(_Model):
    kind: Literal["not"]
    node: _PredicateField


PredicateExpression = Predicate | EscapeHatchPredicate | BooleanExpression | NotExpression
_PredicateField = Annotated[PredicateExpression, Field(discriminator="kind")]


class MetricHaving(_Model):
    kind: Literal["metric"]
    name: str
    op: str
    value: _ScalarOrNodeField

    @field_validator("op")
    @classmethod
    def _known_op(cls, value: str) -> str:
        if value not in HAVING_OPS:
            raise check_error(
                3, "having の op は {ops} のいずれかです: {value!r}", ops=" / ".join(sorted(HAVING_OPS)), value=value
            )
        return value


class SqlHaving(_Model):
    kind: Literal["sql"]
    expression: str
    default_value: bool | None = None

    @field_validator("default_value", mode="before")
    @classmethod
    def _boolean(cls, value: Any) -> Any:
        # 既定値は検証されないので、このメソッドは default_value が書かれたときだけ動く。null も弾く。
        if not isinstance(value, bool):
            raise check_error(16, "default_value は真偽値で書きます")
        return value

    @field_validator("expression")
    @classmethod
    def _tags(cls, value: str) -> str:
        for token in tag_tokens(value):
            if "." in token:
                raise check_error(17, "having のタグにドットは書けません: {token!r}", token=token)
        _escape_hatch_syntax(value)
        return value


Having = MetricHaving | SqlHaving
_HavingField = Annotated[Having, Field(discriminator="kind")]


def _with_hash_input[M: BaseModel](data: Any, handler: ModelWrapValidatorHandler[M]) -> M:
    """サブセグメントを検証してから、書かれた dict からハッシュ入力を作って載せる。

    ハッシュ入力は検証前の dict から作る（`sql-generation.md`「`a_<hash8>`・`s_<attr|agg>_<hash8>`のハッシュ入力」）。
    検証を先に済ませるのは、検査 3・18 などの誤りを、JSON にできない誤りより先に報告するためである。
    """
    if not isinstance(data, dict):
        return handler(data)
    model = handler({**data, "hash_input": ""})
    try:
        hash_input = subsegment_hash_input(data)
    except TypeError as error:
        # pydantic は bytes を str に変え、仕様にないキーを読み捨てる。検証を通っても JSON にできないことがある
        raise check_error(2, "宣言を JSON にできません。文字列でないキーか、bytes などの値があります") from error
    return model.model_copy(update={"hash_input": hash_input})


class AttributeSubsegment(_Model):
    kind: Literal["attribute_subsegment"]
    hash_input: str
    where: _PredicateField

    @model_validator(mode="wrap")
    @classmethod
    def _add_hash_input(
        cls, data: Any, handler: ModelWrapValidatorHandler[AttributeSubsegment]
    ) -> AttributeSubsegment:
        return _with_hash_input(data, handler)


class AggregateSubsegment(_Model):
    kind: Literal["aggregate_subsegment"]
    hash_input: str
    dataset: str
    where: _PredicateField | None = None
    having: _HavingField

    @field_validator("where", mode="before")
    @classmethod
    def _not_null(cls, value: Any) -> Any:
        # 省略は許すが、書いた null は許さない。このメソッドは where が書かれたときだけ動く。
        if value is None:
            raise check_error(2, "where は null にできません。使わないときは書きません")
        return value

    @model_validator(mode="wrap")
    @classmethod
    def _add_hash_input(
        cls, data: Any, handler: ModelWrapValidatorHandler[AggregateSubsegment]
    ) -> AggregateSubsegment:
        return _with_hash_input(data, handler)


class SetOperation(_Model):
    kind: Literal["union", "intersect", "except"]
    nodes: tuple[_SetField, ...] = Field(min_length=2)

    @property
    def op(self) -> Literal["union", "intersect", "except"]:
        return self.kind


SetExpression = AttributeSubsegment | AggregateSubsegment | SetOperation
_SetField = Annotated[SetExpression, Field(discriminator="kind")]


class SegmentSpec(_Model):
    name: str
    population: str
    set_expression: _SetField


for _model in (BooleanExpression, NotExpression, SetOperation, AttributeSubsegment, AggregateSubsegment, SegmentSpec):
    _model.model_rebuild()
