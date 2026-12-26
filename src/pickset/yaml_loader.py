"""YAML ファイルを読んで dict にする（入出力層）。"""

from pathlib import Path
from typing import Any

from ruamel.yaml import YAML, YAMLError

from pickset.errors import InputFileError


def load_yaml_text(text: str, source: str = "<string>") -> dict[str, Any]:
    try:
        document = YAML(typ="safe").load(text)
    except YAMLError as error:
        raise InputFileError(source, f"YAML として読めない: {error}") from error
    if not isinstance(document, dict):
        raise InputFileError(source, "最上位が mapping ではない")
    return document


def load_yaml_file(path: str | Path) -> dict[str, Any]:
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as error:
        raise InputFileError(str(path), f"ファイルを読めない: {error}") from error
    except UnicodeDecodeError as error:
        raise InputFileError(str(path), f"UTF-8 として読めない: {error}") from error
    return load_yaml_text(text, str(path))
