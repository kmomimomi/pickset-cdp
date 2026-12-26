"""pickset のデモ用 Web サーバー。

標準ライブラリの HTTP サーバーで、静的ファイルと JSON API を返す。
データは起動時にメモリ上の DuckDB へ作る。セグメント仕様は demo/segments/ に YAML で保存する。

    uv run python demo/server.py [--port 8765]
"""

import argparse
import io
import json
import os
import re
import subprocess
import tempfile
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import duckdb
from ruamel.yaml import YAML
from ruamel.yaml.scalarstring import DoubleQuotedScalarString

from pickset import tasks
from pickset.errors import EscapeHatchSyntaxError, InputFileError, ValidationError
from pickset.yaml_loader import load_yaml_file, load_yaml_text

DEMO_DIR = Path(__file__).resolve().parent
REPO_DIR = DEMO_DIR.parent
STATIC_DIR = DEMO_DIR / "static"
SEGMENTS_DIR = DEMO_DIR / "segments"
MODEL_PATH = DEMO_DIR / "semantic_model.yaml"
SCHEMA_SQL = REPO_DIR / "tests/fixtures/duckdb/schema.sql"
DATA_SQL = DEMO_DIR / "data.sql"
SEGMENT_SPEC_DOC = REPO_DIR / "docs/spec/segment-spec.md"

CLAUDE_COMMAND = os.environ.get("PICKSET_DEMO_CLAUDE", "claude")
CLAUDE_MODEL = os.environ.get("PICKSET_DEMO_MODEL")
CHAT_MAX_ATTEMPTS = 3
SAMPLE_LIMIT = 100
BREAKDOWN_MAX_DISTINCT = 12

MODEL_DOC = load_yaml_file(MODEL_PATH)


# ---------------------------------------------------------------- DuckDB


def _create_database() -> duckdb.DuckDBPyConnection:
    connection = duckdb.connect(":memory:")
    connection.execute(SCHEMA_SQL.read_text(encoding="utf-8"))
    connection.execute(DATA_SQL.read_text(encoding="utf-8"))
    return connection


DATABASE = _create_database()


def _cursor() -> duckdb.DuckDBPyConnection:
    """スレッドごとに別のカーソルを使う。接続そのものはスレッド間で共有しない。"""
    return DATABASE.cursor()


# ---------------------------------------------------------------- モデル


def _model_body() -> dict[str, Any]:
    return MODEL_DOC["semantic_model"][0]


def _population_dataset(segment: dict[str, Any]) -> dict[str, Any]:
    population = segment["segment"]["population"]
    return next(d for d in _model_body()["datasets"] if d["id"] == population)


def _sample_values() -> dict[str, list[str]]:
    """文字列の列ごとに、実データの値の候補を返す。ビルダーの入力補完と、チャットの前提に使う。"""
    values: dict[str, list[str]] = {}
    cursor = _cursor()
    for dataset in _model_body()["datasets"]:
        for field in dataset["fields"]:
            if field["datatype"] != "String":
                continue
            rows = cursor.execute(
                f"SELECT DISTINCT {field['expression']} FROM {dataset['source']} "
                f"WHERE {field['expression']} IS NOT NULL ORDER BY 1 LIMIT 21"
            ).fetchall()
            if len(rows) <= 20:
                values[f"{dataset['id']}.{field['name']}"] = [row[0] for row in rows]
    return values


SAMPLE_VALUES = _sample_values()


def model_summary() -> dict[str, Any]:
    body = _model_body()
    return {
        "name": body["name"],
        "datasets": [
            {
                "id": d["id"],
                "name": d["name"],
                "population_key": d.get("population_key"),
                "fields": [{"name": f["name"], "datatype": f["datatype"]} for f in d["fields"]],
            }
            for d in body["datasets"]
        ],
        "relationships": [
            {"name": r["name"], "from": r["from"], "to": r["to"], "cardinality": r["cardinality"]}
            for r in body.get("relationships", [])
        ],
        "metrics": [
            {"name": m["name"], "dataset": m["dataset"], "datatype": m["datatype"], "expression": m["expression"]}
            for m in body.get("metrics", [])
        ],
        "sample_values": SAMPLE_VALUES,
    }


# ---------------------------------------------------------------- YAML


def _yaml() -> YAML:
    yaml = YAML()
    yaml.allow_unicode = True
    yaml.default_flow_style = False
    yaml.indent(mapping=2, sequence=4, offset=2)
    yaml.width = 120
    return yaml


def dump_yaml(document: dict[str, Any]) -> str:
    buffer = io.StringIO()
    # version を引用符なしで書くと、読み手が数値と誤解しやすいので常に "0.0.1" の形にする。
    document = {**document, "version": DoubleQuotedScalarString(str(document.get("version", "")))}
    _yaml().dump(document, buffer)
    return buffer.getvalue()


def _jsonable(value: Any) -> Any:
    """YAML の日付型などを JSON に載る形にする。"""
    return json.loads(json.dumps(value, default=str, ensure_ascii=False))


# ---------------------------------------------------------------- コンパイルと実行


def _error_payload(error: Exception) -> dict[str, Any]:
    if isinstance(error, ValidationError):
        return {
            "type": "validation",
            "doc": error.doc,
            "check": error.check,
            "path": error.path,
            "message": error.message,
            "text": str(error),
        }
    if isinstance(error, EscapeHatchSyntaxError):
        return {
            "type": "escape_hatch",
            "path": error.path,
            "message": "エスケープハッチの SQL 構文エラー",
            "expression": error.expression,
            "text": str(error),
        }
    if isinstance(error, InputFileError):
        return {"type": "input", "message": error.message, "text": str(error)}
    if isinstance(error, duckdb.Error):
        return {"type": "database", "message": str(error), "text": str(error)}
    message = f"{type(error).__name__}: {error}"
    return {"type": "unexpected", "message": message, "text": message}


def _segment_from_request(body: dict[str, Any]) -> dict[str, Any]:
    if "yaml" in body:
        return load_yaml_text(body["yaml"], "<request>")
    return body["segment"]


def compile_request(body: dict[str, Any]) -> dict[str, Any]:
    try:
        segment = _segment_from_request(body)
        sql = tasks.compile(MODEL_DOC, segment)
    except Exception as error:  # noqa: BLE001 - デモでは全ての失敗を画面に出す
        return {"ok": False, "error": _error_payload(error)}
    return {"ok": True, "sql": sql, "yaml": dump_yaml(segment), "segment": _jsonable(segment)}


def _fetch_count(cursor: duckdb.DuckDBPyConnection, sql: str) -> int:
    row = cursor.execute(sql).fetchone()
    assert row is not None  # 集約だけの COUNT(*) は必ず 1 行を返す
    return row[0]


def count_request(body: dict[str, Any]) -> dict[str, Any]:
    compiled = compile_request(body)
    if not compiled["ok"]:
        return compiled
    try:
        cursor = _cursor()
        population = _population_dataset(compiled["segment"])
        compiled["count"] = _fetch_count(cursor, f"SELECT COUNT(*) FROM ({compiled['sql']}) AS seg")
        compiled["total"] = _fetch_count(cursor, f"SELECT COUNT(*) FROM {population['source']}")
    except Exception as error:  # noqa: BLE001
        return {"ok": False, "error": _error_payload(error), "sql": compiled["sql"]}
    return compiled


def run_request(body: dict[str, Any]) -> dict[str, Any]:
    result = count_request(body)
    if not result["ok"]:
        return result
    try:
        cursor = _cursor()
        population = _population_dataset(result["segment"])
        key_column = cursor.execute(f"SELECT * FROM ({result['sql']}) AS seg LIMIT 0").description[0][0]
        joined = (
            f"SELECT p.* FROM ({result['sql']}) AS seg "
            f"JOIN {population['source']} AS p ON p.{population['population_key']} = seg.{key_column}"
        )
        sample = cursor.execute(f"SELECT COLUMNS(*)::VARCHAR FROM ({joined}) ORDER BY 1 LIMIT {SAMPLE_LIMIT}")
        result["columns"] = [column[0] for column in sample.description]
        result["rows"] = sample.fetchall()
        result["breakdowns"] = _breakdowns(cursor, population, joined)
    except Exception as error:  # noqa: BLE001
        return {"ok": False, "error": _error_payload(error), "sql": result["sql"]}
    return result


def _breakdowns(cursor: duckdb.DuckDBPyConnection, population: dict[str, Any], joined: str) -> list[dict[str, Any]]:
    """population の文字列属性のうち、値の種類が少ないものについて、セグメント内と全体の内訳を返す。"""
    breakdowns = []
    for field in population["fields"]:
        if field["datatype"] != "String" or field["name"] == population["population_key"]:
            continue
        values = SAMPLE_VALUES.get(f"{population['id']}.{field['name']}")
        if values is None or len(values) > BREAKDOWN_MAX_DISTINCT:
            continue
        column = field["expression"]
        segment_rows = dict(
            cursor.execute(f"SELECT COALESCE({column}, '(NULL)'), COUNT(*) FROM ({joined}) GROUP BY 1").fetchall()
        )
        total_rows = dict(
            cursor.execute(
                f"SELECT COALESCE({column}, '(NULL)'), COUNT(*) FROM {population['source']} GROUP BY 1"
            ).fetchall()
        )
        breakdowns.append(
            {
                "field": field["name"],
                "items": [
                    {
                        "value": value if value != "" else "(空文字)",
                        "count": segment_rows.get(value, 0),
                        "total": total_rows[value],
                    }
                    for value in sorted(total_rows, key=lambda v: -total_rows[v])
                ],
            }
        )
    return breakdowns


# ---------------------------------------------------------------- 保存


def _segment_path(name: str) -> Path:
    stem = Path(unquote(name)).name
    stem = re.sub(r"\.ya?ml$", "", stem).strip()
    if not stem or stem.startswith("."):
        raise ValueError("ファイル名が空")
    return SEGMENTS_DIR / f"{stem}.yaml"


def list_segments() -> list[dict[str, Any]]:
    items = []
    for path in sorted(SEGMENTS_DIR.glob("*.yaml")):
        try:
            document = load_yaml_file(path)
            name = document["segment"]["name"]
        except Exception:  # noqa: BLE001
            name = "(読めない)"
        items.append({"file": path.stem, "name": name, "updated_at": path.stat().st_mtime})
    return items


def save_segment(name: str, body: dict[str, Any]) -> dict[str, Any]:
    compiled = compile_request(body)
    if not compiled["ok"]:
        return compiled
    path = _segment_path(name)
    path.write_text(compiled["yaml"], encoding="utf-8")
    return {"ok": True, "file": path.stem}


# ---------------------------------------------------------------- チャット


CHAT_INSTRUCTIONS = """\
あなたはマーケターの依頼を受けて、pickset のセグメント仕様（YAML）を書くアシスタントです。

# 出力の形
1. まず日本語で 2〜4 行、どう解釈して何を条件にしたかを書く。数値や期間を仮定したら、その仮定を書く
2. 続けて ```yaml のコードブロックを 1 つだけ出す。中身はセグメント仕様の全文
3. コードブロックの後には何も書かない

# 守ること
- version は "0.0.1"、population は dim_members
- 下の「セグメント仕様」と「semantic model」に無いフィールド・データセット・メトリック・演算子は使わない
- relative_date の unit は day だけ。「3か月」は 90 日、「1年」は 365 日に読み替える
- 値の候補が載っている列は、その候補の表記どおりに書く
- 依頼が曖昧でも聞き返さず、妥当な仮定を置いて作る
- 修正の依頼では、現在のセグメント仕様を土台に必要な箇所だけ変える
- エスケープハッチ（kind: sql）は、構造で書けないときだけ使う
"""


def _chat_system_prompt() -> str:
    values = "\n".join(f"- {key}: {', '.join(repr(v) for v in vals)}" for key, vals in SAMPLE_VALUES.items())
    return (
        CHAT_INSTRUCTIONS
        + "\n# semantic model\n```yaml\n"
        + MODEL_PATH.read_text(encoding="utf-8")
        + "```\n"
        + "\n# 文字列の列に入っている値の候補\n"
        + values
        + "\n"
        + "\n# セグメント仕様\n"
        + SEGMENT_SPEC_DOC.read_text(encoding="utf-8")
    )


CHAT_SYSTEM_PROMPT = _chat_system_prompt()


def _run_claude(prompt: str) -> str:
    command = [
        CLAUDE_COMMAND,
        "-p",
        "--setting-sources",
        "",
        "--strict-mcp-config",
        "--tools",
        "",
        "--no-session-persistence",
        "",
        "--model",
        "haiku",
        "",
        "--output-format",
        "json",
        "--system-prompt",
        CHAT_SYSTEM_PROMPT,
    ]
    if CLAUDE_MODEL:
        command += ["--model", CLAUDE_MODEL]
    # リポジトリの外で起動して、プロジェクトの hooks や CLAUDE.md を読ませない。
    with tempfile.TemporaryDirectory() as workdir:
        completed = subprocess.run(command, input=prompt, capture_output=True, text=True, cwd=workdir, timeout=300)
    try:
        output = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"claude の出力を読めない: {completed.stderr or completed.stdout}") from error
    if output.get("is_error"):
        raise RuntimeError(f"claude がエラーを返した: {output.get('result')}")
    return output["result"]


YAML_BLOCK = re.compile(r"```ya?ml\s*\n(.*?)```", re.DOTALL)


def _split_reply(reply: str) -> tuple[str, str | None]:
    """応答を説明文と YAML に分ける。"""
    match = YAML_BLOCK.search(reply)
    if match is None:
        return reply.strip(), None
    return reply[: match.start()].strip(), match.group(1)


def _chat_prompt(messages: list[dict[str, str]], current_yaml: str | None) -> str:
    history = messages[:-1]
    lines = []
    if history:
        lines.append("# これまでの会話")
        for message in history:
            speaker = "ユーザー" if message["role"] == "user" else "アシスタント"
            lines.append(f"{speaker}: {message['content']}")
        lines.append("")
    if current_yaml:
        lines += ["# 現在のセグメント仕様", "```yaml", current_yaml.rstrip(), "```", ""]
    lines += ["# 新しい依頼", messages[-1]["content"]]
    return "\n".join(lines)


def chat_request(body: dict[str, Any]) -> dict[str, Any]:
    prompt = _chat_prompt(body["messages"], body.get("current_yaml"))
    attempts = []
    for _ in range(CHAT_MAX_ATTEMPTS):
        try:
            reply = _run_claude(prompt)
        except (RuntimeError, subprocess.TimeoutExpired, FileNotFoundError) as error:
            return {
                "ok": False,
                "error": {"type": "claude", "message": str(error), "text": str(error)},
                "attempts": attempts,
            }
        explanation, yaml_text = _split_reply(reply)
        if yaml_text is None:
            return {
                "ok": False,
                "reply": explanation,
                "attempts": attempts,
                "error": {"type": "no_yaml", "message": "応答に YAML が含まれていない", "text": reply},
            }
        result = count_request({"yaml": yaml_text})
        attempts.append({"yaml": yaml_text, "error": result.get("error")})
        if result["ok"]:
            return {**result, "reply": explanation, "attempts": attempts}
        prompt += (
            "\n\n# あなたの前回の出力\n"
            + reply
            + "\n\n# 前回の YAML をコンパイルしたら次のエラーが出た。直した全文を同じ出力の形で出して\n"
            + result["error"]["text"]
        )
    return {
        "ok": False,
        "reply": explanation,
        "attempts": attempts,
        "error": attempts[-1]["error"],
        "yaml": attempts[-1]["yaml"],
    }


# ---------------------------------------------------------------- HTTP


CONTENT_TYPES = {".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        if not str(args[0]).startswith("GET /static"):
            super().log_message(format, *args)

    def _send_json(self, payload: Any, status: HTTPStatus = HTTPStatus.OK) -> None:
        data = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(length) or b"{}")

    def _send_static(self, relative: str) -> None:
        path = (STATIC_DIR / relative).resolve()
        if STATIC_DIR not in path.parents or not path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        data = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", CONTENT_TYPES.get(path.suffix, "application/octet-stream") + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/":
            self._send_static("index.html")
        elif path.startswith("/static/"):
            self._send_static(path.removeprefix("/static/"))
        elif path == "/api/model":
            self._send_json(model_summary())
        elif path == "/api/segments":
            self._send_json(list_segments())
        elif path.startswith("/api/segments/"):
            try:
                segment_path = _segment_path(path.removeprefix("/api/segments/"))
                text = segment_path.read_text(encoding="utf-8")
            except (ValueError, OSError):
                self._send_json({"ok": False, "error": {"message": "見つからない"}}, HTTPStatus.NOT_FOUND)
                return
            self._send_json({"ok": True, "file": segment_path.stem, "yaml": text})
        else:
            self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        body = self._read_json()
        routes = {
            "/api/compile": compile_request,
            "/api/count": count_request,
            "/api/run": run_request,
            "/api/chat": chat_request,
        }
        if path in routes:
            self._send_json(routes[path](body))
        else:
            self.send_error(HTTPStatus.NOT_FOUND)

    def do_PUT(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if not path.startswith("/api/segments/"):
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        try:
            self._send_json(save_segment(path.removeprefix("/api/segments/"), self._read_json()))
        except ValueError as error:
            self._send_json({"ok": False, "error": {"message": str(error)}}, HTTPStatus.BAD_REQUEST)

    def do_DELETE(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        try:
            _segment_path(path.removeprefix("/api/segments/")).unlink()
        except (ValueError, OSError):
            self._send_json({"ok": False}, HTTPStatus.NOT_FOUND)
            return
        self._send_json({"ok": True})


def main() -> None:
    parser = argparse.ArgumentParser(description="pickset デモサーバー")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1")
    arguments = parser.parse_args()
    SEGMENTS_DIR.mkdir(exist_ok=True)
    server = ThreadingHTTPServer((arguments.host, arguments.port), Handler)
    print(f"pickset デモ: http://{arguments.host}:{arguments.port}/")
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
