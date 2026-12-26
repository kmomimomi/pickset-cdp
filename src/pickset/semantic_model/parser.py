"""semantic model YAML の dict を SemanticModel にする。

フィールドの検証で出た pydantic のエラーは、ここで ValidationError に直す。
複数の値にまたがる検査（`checks.py`）は ValidationError を直接投げる。
pydantic はそれを包まないので、そのまま呼び出し元に届く。
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, field_validator
from pydantic import ValidationError as PydanticValidationError
from pydantic_core import ErrorDetails

from pickset.check_errors import check_error, check_number, format_path
from pickset.errors import ValidationError
from pickset.semantic_model.model import SemanticModel
from pickset.semantic_model.reach_graph import ReachGraph

# 必須キーの欠けや型の違い。`semantic-model.md` に番号が無いので、仮の番号で報告する。
SHAPE_CHECK = 14


class _Document(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    semantic_model: tuple[SemanticModel, ...]

    @field_validator("semantic_model", mode="before")
    @classmethod
    def _exactly_one(cls, value: Any) -> Any:
        if not isinstance(value, list) or len(value) != 1:
            count = len(value) if isinstance(value, list) else 0
            raise check_error(1, "semantic_model は 1 件のリストでなければならない（{count} 件）", count=count)
        return value


def _to_validation_error(error: ErrorDetails) -> ValidationError:
    kind = error["type"]
    check = check_number(kind)
    if check is not None:
        return ValidationError("semantic-model", check, format_path(error["loc"]), error["msg"])
    if kind == "missing" and error["loc"] == ("semantic_model",):
        return ValidationError("semantic-model", 1, "semantic_model", "semantic_model が無い")
    message = f"入力の形が不正: {error['msg']}"
    return ValidationError("semantic-model", SHAPE_CHECK, format_path(error["loc"]), message)


def parse_semantic_model(doc: dict[str, Any]) -> tuple[SemanticModel, ReachGraph]:
    """semantic model を検査して SemanticModel にする。問題が複数あるときは、どれか 1 件を報告する。"""
    try:
        model = _Document.model_validate(doc).semantic_model[0]
    except PydanticValidationError as error:
        raise _to_validation_error(error.errors()[0]) from error
    return model, model.reach_graph
