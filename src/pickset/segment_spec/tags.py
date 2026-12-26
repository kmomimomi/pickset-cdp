"""エスケープハッチの `{{ }}` タグ（`segment-spec.md`「Escape Hatches」）。文字列だけを扱う。"""

import re
from collections.abc import Callable

TAG_PATTERN = re.compile(r"\{\{\s*(.*?)\s*\}\}")


def tag_tokens(expression: str) -> tuple[str, ...]:
    """タグの中身を初出順に返す。重複は残す。"""
    return tuple(TAG_PATTERN.findall(expression))


def replace_tags(expression: str, replacement: Callable[[str], str]) -> str:
    """各タグを replacement(タグの中身) の戻り値に置き換える。"""
    return TAG_PATTERN.sub(lambda match: replacement(match.group(1)), expression)
