"""セグメント仕様の dict を SegmentSpec にする（Stage 1 の検査）。pydantic のエラーを ValidationError に直す。"""

from typing import Any, Literal, get_args

from pydantic import BaseModel, ConfigDict
from pydantic import ValidationError as PydanticValidationError
from pydantic_core import ErrorDetails

from pickset.check_errors import check_number, format_path
from pickset.errors import EscapeHatchSyntaxError, PicksetError, ValidationError
from pickset.segment_spec.spec import SegmentSpec

# 受け付ける version。型の検証とエラーメッセージの両方がここから読む
type SupportedVersion = Literal["0.0.1"]
SUPPORTED_VERSION: str = get_args(SupportedVersion.__value__)[0]

# 判別ユニオンの候補の名前が、エラーの位置の中でこの field の直後に入る。
_UNION_FIELDS = frozenset({"set_expression", "where", "node", "having", "value"})
_VALUE_TAGS = frozenset({"field", "relative_date", "list", "scalar", "none"})


class _Document(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    version: SupportedVersion
    segment: SegmentSpec


def _clean_loc(loc: tuple[int | str, ...], error_type: str) -> tuple[int | str, ...]:
    """エラーの位置から判別ユニオンの候補の名前を外し、仕様の文書の中の位置にする。"""
    cleaned: list[int | str] = []
    for index, part in enumerate(loc):
        previous = loc[index - 1] if index else None
        after_union = isinstance(previous, int) or previous in _UNION_FIELDS
        if isinstance(part, str) and after_union and (previous != "value" or part in _VALUE_TAGS):
            continue
        cleaned.append(part)
    # set_expression 以下は、segment を付けない位置で報告する（set_expression 自体の欠けだけは付ける）
    if cleaned[:2] == ["segment", "set_expression"] and not (len(cleaned) == 2 and error_type == "missing"):
        cleaned = cleaned[1:]
    return tuple(cleaned)


def _to_error(error: ErrorDetails) -> PicksetError:
    kind = error["type"]
    loc = _clean_loc(error["loc"], kind)
    if kind == "escape_hatch_syntax":
        return EscapeHatchSyntaxError(format_path(loc[:-1]), error["input"])
    check = check_number(kind)
    if check is not None:
        return ValidationError("segment-spec", check, format_path(loc), error["msg"])
    if not loc or loc[0] == "version":
        return ValidationError("segment-spec", 1, "version", f'version は "{SUPPORTED_VERSION}" にします')
    if kind in ("union_tag_invalid", "union_tag_not_found"):
        if loc[-1] == "value" and not isinstance(error["input"], dict):
            return ValidationError("segment-spec", 3, format_path(loc), "value はスカラーか Value Node で書きます")
        return ValidationError("segment-spec", 2, format_path((*loc, "kind")), "kind が不正です")
    return ValidationError("segment-spec", 2, format_path(loc), error["msg"])


def parse_segment(doc: dict[str, Any]) -> SegmentSpec:
    """セグメント仕様の dict を SegmentSpec にする。Stage 1 の検査 1〜4・16〜18 とエスケープハッチの構文を確かめる。

    問題が複数あるときは、番号付きの検査を、エスケープハッチの構文より先に報告する。
    """
    try:
        return _Document.model_validate(doc).segment
    except PydanticValidationError as error:
        errors = error.errors()
        numbered = [e for e in errors if e["type"] != "escape_hatch_syntax"]
        raise _to_error((numbered or errors)[0]) from error
