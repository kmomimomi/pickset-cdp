"""検査番号を pydantic のエラーに載せる決まりと、エラーの位置の書き方。

semantic model とセグメント仕様の両方が使う。2つのパッケージは互いを import しないので、ここに置く。
"""

from typing import Any

from pydantic_core import PydanticCustomError

_PREFIX = "check_"


def check_error(check: int, message: str, **context: Any) -> PydanticCustomError:
    """検査番号を型名に載せたエラー。各パッケージの `parser.py` が `check_number` で番号を取り出す。"""
    return PydanticCustomError(f"{_PREFIX}{check}", message, context)  # ty: ignore[invalid-argument-type]


def check_number(error_type: str) -> int | None:
    """`check_error` が作ったエラーの型名から検査番号を取り出す。ほかの型名なら `None` を返す。"""
    if not error_type.startswith(_PREFIX):
        return None
    return int(error_type.removeprefix(_PREFIX))


def format_path(loc: tuple[int | str, ...]) -> str:
    """pydantic のエラーの位置を `a.b[0].c` の形にする。"""
    path = ""
    for part in loc:
        if isinstance(part, int):
            path += f"[{part}]"
        else:
            path += f".{part}" if path else part
    return path
