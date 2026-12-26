"""pickset の例外。"""

from typing import Literal


class PicksetError(Exception):
    """pickset の例外の基底クラス。"""


class ValidationError(PicksetError):
    """semantic model またはセグメント仕様の検査に失敗した。"""

    def __init__(self, doc: Literal["semantic-model", "segment-spec"], check: int, path: str, message: str):
        self.doc = doc
        self.check = check
        self.path = path
        self.message = message
        super().__init__(str(self))

    def __str__(self) -> str:
        return f"{self.doc} 検査{self.check}: {self.path}\n  {self.message}"


class EscapeHatchSyntaxError(PicksetError):
    """セグメント仕様のエスケープハッチが SQL として構文エラーだった。"""

    def __init__(self, path: str, expression: str):
        self.path = path
        self.expression = expression
        super().__init__(str(self))

    def __str__(self) -> str:
        return f"segment-spec エスケープハッチの構文エラー: {self.path}\n  {self.expression}"


class InputFileError(PicksetError):
    """入力ファイルを読めない、または YAML として不正だった。"""

    def __init__(self, file_path: str, message: str):
        self.file_path = file_path
        self.message = message
        super().__init__(str(self))

    def __str__(self) -> str:
        return f"{self.file_path}: {self.message}"
