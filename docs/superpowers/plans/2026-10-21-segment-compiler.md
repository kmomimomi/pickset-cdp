# セグメントコンパイラ Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** semantic model とセグメント仕様の2つの YAML を受け取り、検査を通ったら `population_key` の重複なし集合を返す ANSI SQL を標準出力に返す CLI `pickset compile` を作る。

**Architecture:** コードはインターフェース（`cli.py`）・アプリケーション（`usecases.py`）・コア・入出力（`yaml_loader.py`）の4層に分かれる。コアは「パース（`parse_semantic_model`・`parse_segment`）→ 解決（`resolve_segment`）→ 論理プラン（`plan_segment`）→ 描画（`render_sql`）」の一方向の流れで、各段階は frozen dataclass の値を返す。識別子は描画の段階で、パースの時点に作った `hash_input` のハッシュから決める。

**Tech Stack:** Python 3.12、sqlglot 30.19.0、ruamel.yaml、argparse、pytest、DuckDB（テストのみ）、ty 0.0.90・ruff・import-linter（開発時のみ）、uv

**Spec:**
- `docs/spec/semantic-model.md`（semantic model の宣言形式と検査 1〜13）
- `docs/spec/segment-spec.md`（セグメント仕様と Stage 1 / Stage 2 の検査）
- `docs/spec/sql-generation.md`（生成 SQL の正規形）
- `docs/test-plan/test-cases.md`（テストの観点、Golden 37件と Negative N1〜N33 の一覧）
- `docs/architecture/code-structure.md`（層・モジュール・依存の向き・名前・不変条件。この計画が作る構成）
- `docs/architecture/why-this-structure.md`（この構成を選んだ理由と、採らなかった別の構成）

## 計画の前にユーザーと決めたこと

golden と仕様の食い違いを3点見つけ、ユーザーと次のとおり決めた。本文の「決定1〜3」はこの表を指す。

| # | 見つけた食い違い | 決めたこと | 理由 |
| --- | --- | --- | --- |
| 決定1 | 到達 JOIN の別名の連鎖ハッシュが2形式ある。起点が `p` の G18/G26/G27/G28 は `"p"\|<on>\|<table>`（引用符付き・パイプ区切り）。起点が `_main` の9件（G19, G19b, G29〜G31, G33〜G36）は区切りなしの連結 | 区切りなしに統一する。G18/G26/G27/G28 の期待 SQL の別名を再計算する | `sql-generation.md` の「この順に連結」の文言と合い、書き換えも4件で済む |
| 決定2 | G18 の YAML は `CURRENT_DATE - 90` なのに、期待 SQL は `CURRENT_DATE - INTERVAL '90' DAY` | 期待 SQL を `CURRENT_DATE - 90` に直す | エスケープハッチはタグの外側を書き換えない。golden の正規化もこの差を吸収しない |
| 決定3 | テスト用 model のメトリックの `datatype` が小文字（`integer` / `date`）。検査3の enum は `Integer` / `Date` | 文書を大文字に直し、照合は大小文字を区別する | 厳密な照合を後で緩めても既存のモデルは壊れない。緩い照合を後で厳密にすると、利用者のモデルが壊れる |

構成・名前・道具の決定は `docs/architecture/` の2文書にある。この計画はそれに従う。

## 前提

本文で根拠に使う主張と、その保証の強度。

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 仕様どおりのハッシュ規則で、37件の golden の CTE 名がすべて再現できる | 計画作成時の照合（sqlglot 30.19.0、正規化した JSON は日付を `isoformat()`） | **未検査。** 単発の実測。Task 5 のテストで継続的に検査する |
| `s_attr_` のハッシュ入力は `{"where": <whereノード>}` だけである | `sql-generation.md`「3. 識別子」のハッシュ入力の表 | 未検査。文書の記述と、上の照合の結果が一致している |
| 検査8を通ったモデルでは、population を含む連結成分は木であり、2つのデータセットの間の経路は一意である | `semantic-model.md` の検査8。ある頂点から全頂点への単純路が1本ずつなら、その連結成分は木である | 検査で保証される。ただし、population 自身への経路を1本と数える（この計画で決めた数え方。「仕様に書かれていないため、この計画で決めた振る舞い」の表）ことが前提 |
| ruamel.yaml の `YAML(typ="safe")` は、`true` / `True` / `TRUE` / `false` を真偽値、`no` / `on` / `yes` / `off` を文字列、`2026-08-13` を `datetime.date`、`2026-08-13T10:00:00` を `datetime.datetime`、`on:` キーを文字列 `"on"` として読む | 2026-10-22 の実測 | **未検査。** 単発の実測。Task 2 のテストで継続的に検査する |
| `parse_one(expr, into=exp.Condition)` は複数文・`DROP TABLE`・`SELECT` 文を `ParseError` で落とす | T20 Resolution、計画作成時の実測（sqlglot 30.19.0） | **未検査。** 単発の実測。Task 6 のテストで継続的に検査する |
| 引用済みの識別子は `qualify` で小文字にならない。そのため、正規化の前に引用符を取り除く必要がある | T19 Resolution 2 | **未検査。** sqlglot 30.19.0 での単発の実測 |
| import-linter 2.15 は、契約に書いたモジュールが無いとエラーで止まる | 2026-10-22 の実測（`Module 'pkg.not_yet' does not exist.`） | **未検査。** 単発の実測。そのため Task 2 で全モジュールを空のファイルとして作る |

## Global Constraints

- Python `>=3.12`。実行時の依存は `sqlglot==30.19.0` と `ruamel.yaml`。開発時の依存は `pytest`・`duckdb`・`ty==0.0.90`・`ruff`・`import-linter`
- パッケージのバージョンは `0.1.0`。セグメント仕様の `version`（`"0.0.1"`）とは別に管理する
- 各タスクの検証では、`uv run pytest` に加えて `uv run ty check src` と `uv run ruff check --fix` を通す。型検査は `src` だけにかける（テストは pytest の `pythonpath` で `conftest` を読むため、ty からは解決できない）。import の並びは `ruff check --fix` で整える。import-linter は `tests/test_architecture.py` が pytest の中で動かす
- 名前は `code-structure.md`「名前の決まり」に従う。略語を使わない。仕様書の節番号（Stage 1 など）は名前に使わず、エラーメッセージと docstring にだけ書く
- frozen dataclass の中身は、文字列・数値・真偽値・日付・タプル・enum・ほかの frozen dataclass だけにする。dict とリストは持たない。`in` / `not_in` の値のリストはタプルにする
- `match` 文の最後の分岐は `case _: assert_never(x)` にする
- コアとアプリケーション層は `print` しない。ログは `logging.getLogger(__name__)` に書く。`pickset` のロガーには `logging.NullHandler` だけを付ける
- 描画の dialect は `dialect=""`（ANSI）。`sql_expressions.DIALECT` の1か所で定める（`sql-generation.md`「Dialect」）
- 出力は正規形のまま返す。識別子はすべて二重引用符で囲み、物理名の大小文字を残す（`sql-generation.md`「3. 識別子」）。描画は `.sql(dialect="", pretty=True, identify=True)`
- 小文字化はテスト側の正規化でだけ起きる。正規化は「出力から `"` を全て取り除く → `parse_one(dialect="")` → `qualify(dialect="", validate_qualify_columns=False, quote_identifiers=True)` → `.sql(dialect="", pretty=True, comments=False, normalize_functions="upper")`」。golden ファイルは正規化済みの文字列なので、正規化した出力と golden ファイルの `strip()` を文字列一致で比べる（`test-cases.md` 冒頭、T19 Resolution 2）
- 正規化した JSON は `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`。`datetime.date` / `datetime.datetime` は `isoformat()` で文字列にする
- ハッシュは `sha256` の16進数の先頭8桁（`hash8`）
- 到達 JOIN の別名の連鎖ハッシュの入力は、`<前のホップの別名><on文字列><到達先の物理テーブル名>` を**区切りなし**で連結した文字列（決定1）。最初のホップの前の別名は、属性サブセグメントでは `p`、集約サブセグメントでは `<CTE名>_main`。引用符は付けない
- `on` 文字列は、関係の宣言の `on[]` の各要素を `<from列の field 名><op><to列の field 名>` にし、カンマで連結する。辿る向きに関わらず宣言順である
- 物理テーブル名は `source` の最後のドット区切り（`warehouse.dim_members` → `dim_members`）
- `ON` 条件と EXISTS の相関条件は、辿る向きに関わらず `<関係の from 側の別名>.<from 列> <op> <関係の to 側の別名>.<to 列>` の形で描く（G26 / G27 / G31 / G35）
- 列の描画には field の `expression`（物理列名）を使う。`key_<物理列名>`・メトリック列名も物理列名から作る。`flag_<field>` だけはタグに書かれた field 名を使う（`sql-generation.md`「3. 識別子」）
- `datatype` の照合は大小文字を区別する（決定3）
- 検査の実行順は「semantic model 1〜13 → Stage 1 → Stage 2」で固定し、最初の失敗で止める
- テストは Markdown を読まない。テストの入力と期待値は `tests/` のファイルに置く

## Review Focus

1. **Apache Ossie 由来のフィールドを含む semantic model。** `description` / `label` / `ai_context` などが付いていても、エラーにせず読み飛ばすこと（`semantic-model.md`「無視するフィールド」）。Ossie から持ってきたモデルにはほぼ必ず入っている。Task 4 にテストを置く
2. **`'` を含む文字列値。** `value: "O'Neil"` は `'O''Neil'` に描画され、生成 SQL がパースできること。Task 9 にテストを置く
3. **String の field に `value: no` / `value: on` を書く。** 文字列 `'no'` / `'on'` として描画され、真偽値にならないこと。Task 2（ローダー）と Task 9 にテストを置く
4. **`and([or([A, B]), C])`。** `(A OR B) AND C` と括弧付きで描画されること。`or([and([A, B]), C])` には括弧が付かないこと。Task 9 にテストを置く
5. **`expression` と `name` が異なる field。** 述語・`GROUP BY`・`key_` 列名・メトリック列名のすべてに物理列名が出ること。テスト用 model は全 field で `name` = `expression` なので、golden では検出できない。Task 10 にテストを置く

同じサブセグメントを2回含む集合式で CTE の定義が1つになることは、`sql-generation.md`「3. 識別子」が定める必須の処理なので、Task 11 のテストで固定する。

`expression` に二重引用符付きの物理名（`'"会員ID"'`）を書いた場合の描画と `key_` の語幹は決めていない。`semantic-model.md`「Expression」が想定している書き方なので、次の計画で扱う。

### 仕様に書かれていないため、この計画で決めた振る舞い

レビュー時に確認してほしい判断である。どれも、各タスクのテストで固定する。

| 入力 | 決めた振る舞い | 置き場所 |
| --- | --- | --- |
| `aggregate_subsegment.dataset` から population への経路が一側へのホップだけで構成されない（例: `dim_prefecture`、`dim_members` 自身） | segment-spec 検査7 で落とす | Task 7 |
| `having.kind = metric` のメトリックの `dataset` が、サブセグメントの `dataset` と違う | segment-spec 検査10 で落とす | Task 7 |
| `in` / `not_in` の `value` が空リスト | segment-spec 検査3 で落とす（`IN ()` は SQL として不正） | Task 6 |
| `value` が YAML の datetime 型 | `CAST('<isoformat>' AS TIMESTAMP)` に描画する | Task 9 |
| ISO 8601 の日付文字列（`"2026-08-13"`） | 左辺が `Date` / `DateTime` / `DateTimeTz` のときだけ `CAST(... AS DATE)` にする。`String` の field では文字列リテラルのまま | Task 9 |
| `one_to_one` の関係 | どちらの向きに辿っても一側へのホップとして扱う | Task 3 |
| 検査8 の population 自身 | population から自分自身への長さ0の経路を1本と数える | Task 4 |
| `Opaque` の field と他の型の比較（検査13） | 常に互換とする | Task 7 |
| メトリック式に集約関数が2つ以上ある（`SUM(a.X) - SUM(a.Y)`） | 列名は、式を前順に辿って最初に現れる集約関数と、その中の最初の列から作る | Task 10 |
| メトリック式がパースできない、または集約関数を含まない | semantic-model 検査12 で落とす | Task 4 |
| エスケープハッチの構文エラー | 番号の無い `EscapeHatchSyntaxError` を、Stage 1 の中で投げる | Task 6 |
| YAML の最上位が mapping でない | `InputFileError` を投げる | Task 2 |

---

## File Structure

```
pyproject.toml                         # パッケージ定義・依存・CLI エントリポイント・import-linter の契約
src/pickset/
  __init__.py                 # 公開する名前: compile_segment・例外3つ・__version__
  errors.py                   # ValidationError / EscapeHatchSyntaxError / InputFileError
  cli.py                      # インターフェース層。argparse のサブコマンド
  usecases.py                 # アプリケーション層。compile_files
  yaml_loader.py              # 入出力層。YAML を UTF-8 で読み、dict にする
  compiler.py                 # コアの入口。compile_segment
  semantic_model.py           # semantic model の型
  semantic_model_parser.py    # parse_semantic_model。検査 1〜13
  reach_graph.py              # 到達グラフ。Hop・経路・ホップの向き（一側へ・多側へ）・単純路の本数
  datatypes.py                # datatype と op の表、値の互換
  references.py               # 参照トークン・{{ }} タグ・FieldReference への解決
  segment_spec.py             # セグメント仕様の型
  segment_spec_parser.py      # parse_segment。Stage 1 の検査と hash_input の作成
  resolver.py                 # resolve_segment。Stage 2 の検査と解決
  exists_boundaries.py        # place_exists_boundaries。NNF と EXISTS 境界
  planner.py                  # plan_segment。論理プラン
  renderer.py                 # render_sql。識別子の確定と描画
  identifiers.py              # 正規化した JSON・hash8・CTE 名・別名・列名。sqlglot を使わない
  sql_expressions.py          # sqlglot を使う唯一の補助。式のパース、値と op の描画、DIALECT
tests/
  conftest.py                 # テスト用 model の読み込み・正規化・ヘルパー
  fixtures/semantic_model.yaml        # テスト用 semantic model（test-cases.md から移す）
  fixtures/duckdb/schema.sql          # DuckDB のスキーマ（docs/test-plan/fixtures から移す）
  fixtures/duckdb/data-common.sql     # DuckDB のテストデータ（同上）
  golden/G*.yaml, G*.sql              # Golden 37件（docs/test-plan/golden から移す）
  test_yaml_loader.py
  test_architecture.py        # import-linter の契約
  test_reach_graph.py
  test_semantic_model_parser.py
  test_identifiers.py
  test_segment_spec_parser.py
  test_resolver.py
  test_exists_boundaries.py
  test_renderer.py            # golden で検出できない描画規則の単体テスト
  test_golden.py              # Golden 37件の正規化比較
  test_cli.py
  test_duckdb.py              # 生成 SQL を DuckDB のフィクスチャ上で実行する
```

---

### Task 1: テストの入力を `tests/` に移し、golden と文書の食い違いを直す

テストの入力と期待値を `docs/` から `tests/` に移し、文書からはリンクで指す。そのうえで、決定1〜3を golden とテスト用 model に反映する。コードは書かない。

**Files:**
- Move: `docs/test-plan/golden/` → `tests/golden/`、`docs/test-plan/fixtures/` → `tests/fixtures/duckdb/`
- Create: `tests/fixtures/semantic_model.yaml`（`test-cases.md` の28〜285行目のコードブロックの中身）
- Modify: `docs/test-plan/test-cases.md`、`docs/spec/semantic-model.md:285-295,411`、`docs/spec/segment-spec.md:496`
- Modify: `tests/golden/G18.sql`, `G26.sql`, `G27.sql`, `G28.sql`, `G28.yaml`, `G16.yaml`

**Interfaces:**
- Consumes: なし
- Produces: `tests/golden/`、`tests/fixtures/semantic_model.yaml`、`tests/fixtures/duckdb/`。後続タスクのテストはここだけを読む

- [ ] **Step 1: ファイルを移す**

```bash
mkdir -p tests/fixtures
git mv docs/test-plan/golden tests/golden
git mv docs/test-plan/fixtures tests/fixtures/duckdb
```

`test-cases.md` の「1. テスト用 semantic model」にある ```` ```yaml ```` ブロック（28〜285行目）の中身を `tests/fixtures/semantic_model.yaml` に書き出す。`test-cases.md` のブロックは、次の1文に置き換える。

```markdown
テスト用 semantic model は [`tests/fixtures/semantic_model.yaml`](../../tests/fixtures/semantic_model.yaml) にある。
```

- [ ] **Step 2: `test-cases.md` のリンクを直す**

`golden/` を指すリンク（冒頭の5行目、322行目、Golden の表の各行）を `../../tests/golden/` に置き換える。

- [ ] **Step 3: 連鎖ハッシュの別名を区切りなしの形式に置き換える（決定1）**

| ファイル | 置換前 | 置換後 |
| --- | --- | --- |
| `tests/golden/G18.sql`, `G27.sql`, `G28.sql` | `fact_rental_progress_bc87b523` | `fact_rental_progress_72159461` |
| `tests/golden/G26.sql`, `G28.sql` | `dim_prefecture_e25e7d78` | `dim_prefecture_4ba88a14` |

置換後の値は `sha256("pMEMBER_IDeqMEMBER_IDfact_rental_progress")` と `sha256("pPREFECTURE_IDeqPREFECTURE_IDdim_prefecture")` の先頭8桁である。

- [ ] **Step 4: G18.sql の式を YAML どおりに戻す（決定2）**

```diff
-        AND CAST("fact_rental_progress_72159461"."rental_date" AS DATE) >= CURRENT_DATE - INTERVAL '90' DAY
+        AND CAST("fact_rental_progress_72159461"."rental_date" AS DATE) >= CURRENT_DATE - 90
```

- [ ] **Step 5: メトリックの `datatype` を enum の表記に直す（決定3）**

`integer` → `Integer`、`date` → `Date`。対象は `tests/fixtures/semantic_model.yaml` のメトリック、`semantic-model.md:285-295,411`、`segment-spec.md:496` である。`test-cases.md` の N30 の説明文（`datatype: date` に `default_value: abc`）も `datatype: Date` に直す。

- [ ] **Step 6: SQL が変わらない YAML の修正を2件行う**

- `G28.yaml`: `set_expression` 直下の `kind: and` を `kind: attribute_subsegment` の `where` に入れる。CTE 名は変わらない（前提の表「`s_attr_` のハッシュ入力」）
- `G16.yaml`: `value: '2026-08-13'` を引用符なしの `value: 2026-08-13`（YAML の日付型）にする。`test-cases.md` の表は G16 を「YAML date 型」と説明している。正規化した JSON は日付を `isoformat()` にするので、ハッシュは変わらない

- [ ] **Step 7: 置換漏れとリンク切れが無いことを確かめる**

Run: `grep -rn "bc87b523\|e25e7d78\|INTERVAL '90' DAY" tests/golden/G18.sql tests/golden/G26.sql tests/golden/G27.sql tests/golden/G28.sql; grep -rn "datatype: \(integer\|date\)$" docs/spec tests/fixtures; grep -n "](golden/" docs/test-plan/test-cases.md; ls tests/golden/*.sql | wc -l`
Expected: grep は何も出力しない。最後の行は `37`

- [ ] **Step 8: Commit**

```bash
git add -A docs/test-plan docs/spec tests
git commit -m "テストの入力をtests/に移し、golden の連鎖ハッシュ形式とG18の式、メトリックのdatatype表記を仕様に揃える

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: プロジェクトの土台・全モジュールの空ファイル・YAML ローダー・テストの枠

全モジュールを空のファイルとして先に作る。import-linter は契約に書いたモジュールが無いと止まる（前提の表）ので、層のルールを最初から検査するためである。

**Files:**
- Create: `pyproject.toml`、`src/pickset/` の File Structure の全ファイル
- Create: `tests/conftest.py`, `tests/test_yaml_loader.py`, `tests/test_golden.py`, `tests/test_architecture.py`
- Modify: `.gitignore`（`.venv/`・`__pycache__/`・`*.duckdb` を足す）

**Interfaces:**
- Produces:
  - `errors.PicksetError(Exception)`
  - `errors.ValidationError(PicksetError)`。属性 `doc: Literal["semantic-model", "segment-spec"]`・`check: int`・`path: str`・`message: str`。`str(e)` は `f"{doc} 検査{check}: {path}\n  {message}"`
  - `errors.EscapeHatchSyntaxError(PicksetError)`。属性 `path: str`・`expression: str`。`str(e)` は `f"segment-spec エスケープハッチの構文エラー: {path}\n  {expression}"`
  - `errors.InputFileError(PicksetError)`。属性 `file_path: str`・`message: str`。`str(e)` は `f"{file_path}: {message}"`
  - `yaml_loader.load_yaml_text(text: str, source: str = "<string>") -> dict[str, Any]`。YAML として読めない、または最上位が mapping でなければ `InputFileError(source, ...)`
  - `yaml_loader.load_yaml_file(path: str | Path) -> dict[str, Any]`。UTF-8 で読む。ファイルが無ければ `InputFileError`
  - `compiler.compile_segment(model_doc: dict, segment_doc: dict, optimize: bool = False) -> str`（このタスクでは `NotImplementedError` を投げる）
  - `pickset.__init__`: `compile_segment`、`ValidationError`・`EscapeHatchSyntaxError`・`InputFileError`、`__version__`（`importlib.metadata.version("pickset")`）。`logging.getLogger("pickset").addHandler(logging.NullHandler())`
  - `tests/conftest.py`: `REPO: Path`、`GOLDEN_DIR = REPO / "tests/golden"`、`FIXTURES = REPO / "tests/fixtures"`、`load_test_model() -> dict`（`fixtures/semantic_model.yaml` を毎回読み直して返す。名前を `test_` で始めると、import 先で pytest がテストとして収集するので避ける）、`golden_ids() -> list[str]`、`load_golden(gid: str) -> dict`、`normalize(sql: str) -> str`、`segment(set_expression: dict, population: str = "dim_members") -> dict`（`version: "0.0.1"` と `segment.name` を補う）、fixture `golden_docs -> list[dict]`

- [ ] **Step 1: ローダーのテストを書く**

```python
# tests/test_yaml_loader.py
import datetime
import pytest
from pickset.errors import InputFileError
from pickset.yaml_loader import load_yaml_file, load_yaml_text

def test_on_key_is_string():
    assert load_yaml_text("on: [{from: A, op: eq, to: B}]") == {"on": [{"from": "A", "op": "eq", "to": "B"}]}

def test_yes_no_on_off_values_are_strings():
    assert load_yaml_text("v: [no, yes, on, off]") == {"v": ["no", "yes", "on", "off"]}

def test_true_false_are_bools():
    assert load_yaml_text("v: [true, false, True, FALSE]") == {"v": [True, False, True, False]}

def test_date_and_datetime_are_typed():
    assert load_yaml_text("d: 2026-08-13") == {"d": datetime.date(2026, 8, 13)}
    assert isinstance(load_yaml_text("t: 2026-08-13T10:00:00")["t"], datetime.datetime)

def test_top_level_must_be_mapping():
    with pytest.raises(InputFileError):
        load_yaml_text("- a\n- b")

def test_broken_yaml_is_input_file_error():
    with pytest.raises(InputFileError):
        load_yaml_text("a: [")

def test_missing_file_is_input_file_error(tmp_path):
    with pytest.raises(InputFileError):
        load_yaml_file(tmp_path / "none.yaml")

def test_file_is_read_as_utf8(tmp_path):
    p = tmp_path / "m.yaml"
    p.write_bytes("name: 決済\n".encode("utf-8"))
    assert load_yaml_file(p) == {"name": "決済"}
```

- [ ] **Step 2: golden テストの枠と依存の向きのテストを書く**

```python
# tests/test_golden.py
import pytest
from conftest import GOLDEN_DIR, golden_ids, load_golden, load_test_model, normalize
from pickset import compile_segment

# 未対応の golden。各タスクが自分の担当分をここから消す。strict なので、通ったのに残っていると失敗する
PENDING = {
    "G1", "G2", "G3", "G4", "G20", "G21", "G22", "G23", "G24", "G25",          # Task 9
    "G6", "G7", "G12", "G13", "G14", "G15", "G15b", "G16", "G17", "G32",       # Task 10
    "G8", "G9", "G10", "G11",                                                  # Task 11
    "G26", "G29", "G30", "G31", "G33", "G34",                                  # Task 12
    "G27", "G28", "G35", "G36",                                                # Task 13
    "G18", "G19", "G19b",                                                      # Task 14
}

@pytest.mark.parametrize("gid", [
    pytest.param(g, marks=pytest.mark.xfail(strict=True)) if g in PENDING else g
    for g in golden_ids()
])
def test_golden(gid):
    sql = compile_segment(load_test_model(), load_golden(gid))
    expected = (GOLDEN_DIR / f"{gid}.sql").read_text(encoding="utf-8").strip()
    assert normalize(sql) == expected

def test_all_golden_files_are_listed():
    assert len(golden_ids()) == 37
```

```python
# tests/test_architecture.py
import subprocess

def test_import_contracts_are_kept():
    result = subprocess.run(["lint-imports"], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
```

- [ ] **Step 3: テストが失敗することを確かめる**

Run: `uv run pytest tests/test_yaml_loader.py -v`
Expected: FAIL（`pickset` が import できない）

- [ ] **Step 4: `pyproject.toml` と `src/pickset/` を作る**

- `pyproject.toml`: src レイアウト、`version = "0.1.0"`、`[project.scripts] pickset = "pickset.cli:main"`、`[tool.pytest.ini_options] pythonpath = ["tests"]`、開発時の依存は `[dependency-groups] dev`
- ruff の設定: `line-length = 120`、`[tool.ruff.lint] select = ["E", "F", "I"]`、`[tool.ruff.lint.per-file-ignores] "tests/*" = ["E501", "E701", "E702"]`。テストの1行のヘルパー関数と、Negative ケースの長い行を許すためである
- File Structure の `src/pickset/` の全ファイルを作る。このタスクで中身を書くのは `__init__.py`・`errors.py`・`yaml_loader.py`・`compiler.py` だけで、残りは docstring 1行だけの空のモジュールにする
- `yaml_loader.py`: `YAML(typ="safe")` で読む。`ruamel.yaml.YAMLError` を `InputFileError` に変える
- import-linter の契約は次の5つ。

```toml
[tool.importlinter]
root_package = "pickset"
include_external_packages = true

[[tool.importlinter.contracts]]
name = "コアと入出力層は、上の層を import しない"
type = "forbidden"
source_modules = [
    "pickset.compiler",
    "pickset.semantic_model",
    "pickset.semantic_model_parser",
    "pickset.reach_graph",
    "pickset.datatypes",
    "pickset.references",
    "pickset.segment_spec",
    "pickset.segment_spec_parser",
    "pickset.resolver",
    "pickset.exists_boundaries",
    "pickset.planner",
    "pickset.renderer",
    "pickset.identifiers",
    "pickset.sql_expressions",
    "pickset.yaml_loader",
]
forbidden_modules = ["pickset.cli", "pickset.usecases"]

[[tool.importlinter.contracts]]
name = "コアは入出力をしない"
type = "forbidden"
source_modules = [
    "pickset.compiler",
    "pickset.semantic_model",
    "pickset.semantic_model_parser",
    "pickset.reach_graph",
    "pickset.datatypes",
    "pickset.references",
    "pickset.segment_spec",
    "pickset.segment_spec_parser",
    "pickset.resolver",
    "pickset.exists_boundaries",
    "pickset.planner",
    "pickset.renderer",
    "pickset.identifiers",
    "pickset.sql_expressions",
]
forbidden_modules = ["pickset.yaml_loader", "ruamel"]

[[tool.importlinter.contracts]]
name = "CLI はアプリケーション層だけを呼ぶ"
type = "forbidden"
source_modules = ["pickset.cli"]
forbidden_modules = [
    "pickset.compiler",
    "pickset.semantic_model",
    "pickset.semantic_model_parser",
    "pickset.reach_graph",
    "pickset.datatypes",
    "pickset.references",
    "pickset.segment_spec",
    "pickset.segment_spec_parser",
    "pickset.resolver",
    "pickset.exists_boundaries",
    "pickset.planner",
    "pickset.renderer",
    "pickset.identifiers",
    "pickset.sql_expressions",
    "pickset.yaml_loader",
]
allow_indirect_imports = true

[[tool.importlinter.contracts]]
name = "sqlglot を import するのは sql_expressions と renderer だけ"
type = "forbidden"
source_modules = [
    "pickset.cli",
    "pickset.usecases",
    "pickset.yaml_loader",
    "pickset.errors",
    "pickset.compiler",
    "pickset.semantic_model",
    "pickset.semantic_model_parser",
    "pickset.reach_graph",
    "pickset.datatypes",
    "pickset.references",
    "pickset.segment_spec",
    "pickset.segment_spec_parser",
    "pickset.resolver",
    "pickset.exists_boundaries",
    "pickset.planner",
    "pickset.identifiers",
]
forbidden_modules = ["sqlglot"]
allow_indirect_imports = true

[[tool.importlinter.contracts]]
name = "論理プランまでは識別子を持たない"
type = "forbidden"
source_modules = ["pickset.planner", "pickset.exists_boundaries"]
forbidden_modules = ["pickset.identifiers"]
```

- [ ] **Step 5: テストが通ることを確かめる**

Run: `uv sync && uv run pytest -v && uv run ty check src && uv run ruff check --fix`
Expected: `test_yaml_loader.py` と `test_architecture.py` は全件 PASS。`test_golden` は37件すべて XFAIL、`test_all_golden_files_are_listed` は PASS。ty と ruff はエラー無し

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml uv.lock .gitignore src tests
git commit -m "pickset の土台と全モジュールの枠、YAMLローダー、golden比較と依存の向きの検査を作る

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: semantic model の型と到達グラフ

**Files:**
- Modify: `src/pickset/semantic_model.py`, `src/pickset/reach_graph.py`, `src/pickset/semantic_model_parser.py`（`build_semantic_model` だけ）
- Test: `tests/test_reach_graph.py`

**Interfaces:**
- Consumes: `load_test_model()`（Task 2）
- Produces:
  - `semantic_model.Field(name: str, expression: str, datatype: str)`
  - `semantic_model.Dataset(id: str, name: str, source: str, fields: tuple[Field, ...], population_key: str | None)`。メソッド `field(name) -> Field | None`、プロパティ `physical_table -> str`
  - `semantic_model.OnCondition(from_field: str, op: str, to_field: str)`
  - `semantic_model.Relationship(name: str, from_dataset: str, to_dataset: str, cardinality: str, on: tuple[OnCondition, ...])`
  - `semantic_model.Metric(name: str, dataset: str, datatype: str, expression: str, has_default: bool, default_value: Any)`
  - `semantic_model.SemanticModel(datasets: tuple[Dataset, ...], relationships: tuple[Relationship, ...], metrics: tuple[Metric, ...])`。メソッド `dataset(id) -> Dataset | None`・`metric(name) -> Metric | None`、プロパティ `populations -> tuple[Dataset, ...]`
  - `reach_graph.Direction`（enum。`TO_ONE` / `TO_MANY`）
  - `reach_graph.Hop(relationship: Relationship, source: str, target: str, direction: Direction)`
  - `reach_graph.ReachPath = tuple[Hop, ...]`（型エイリアス）
  - `reach_graph.ReachGraph`。`ReachGraph.from_model(model: SemanticModel) -> ReachGraph`。構築後は変えない。メソッド:
    - `path(source: str, target: str) -> ReachPath | None`。連結でなければ `None`、`source == target` なら `()`
    - `simple_path_count(source: str, target: str) -> int`（無向の多重グラフとして数える。`source == target` は1）
  - `reach_graph.leading_to_many_hops(path: ReachPath) -> ReachPath`（先頭から連続する多側へのホップ）
  - `reach_graph.is_valid_shape(path: ReachPath) -> bool`（`(多側へ)*(一側へ)*` か）

向きの判定: `many_to_one` では `from → to` が一側へのホップになる。`one_to_many` では `to → from` が一側へのホップになる。`one_to_one` ではどちら向きも一側へのホップになる。

- [ ] **Step 1: テストを書く**

```python
# tests/test_reach_graph.py
from conftest import load_test_model
from pickset.reach_graph import Direction, ReachGraph, is_valid_shape, leading_to_many_hops
from pickset.semantic_model_parser import build_semantic_model

def _graph(doc=None):
    return ReachGraph.from_model(build_semantic_model(doc or load_test_model()))

def _names(path):
    return [(h.relationship.name, h.direction) for h in path]

TO_ONE, TO_MANY = Direction.TO_ONE, Direction.TO_MANY

def test_to_one_only_path():
    assert _names(_graph().path("fact_rental_lines", "dim_members")) == [
        ("lines_to_progress", TO_ONE), ("rental_to_member", TO_ONE)]

def test_to_many_then_to_one_path():
    p = _graph().path("fact_rental_progress", "dim_titles")
    assert _names(p) == [("lines_to_progress", TO_MANY), ("lines_to_title", TO_ONE)]
    assert is_valid_shape(p) and len(leading_to_many_hops(p)) == 1

def test_to_one_then_to_many_is_invalid_shape():
    assert not is_valid_shape(_graph().path("fact_rental_lines", "fact_rental_shipments"))

def test_same_dataset_is_empty_path():
    assert _graph().path("dim_members", "dim_members") == ()

def test_one_to_one_is_to_one_both_ways():
    doc = load_test_model()
    for r in doc["semantic_model"][0]["relationships"]:
        if r["name"] == "members_to_prefecture":
            r["cardinality"] = "one_to_one"
    assert _names(_graph(doc).path("dim_prefecture", "dim_members")) == [("members_to_prefecture", TO_ONE)]

def test_physical_table_is_last_part_of_source():
    assert build_semantic_model(load_test_model()).dataset("fact_payments").physical_table == "fact_payments"

def test_simple_path_count():
    g = _graph()
    assert g.simple_path_count("fact_rental_line_events", "dim_members") == 1
    assert g.simple_path_count("dim_members", "dim_members") == 1
```

`build_semantic_model(doc) -> SemanticModel` は、検査済みの dict から型付きの値を作る内部関数である。`semantic_model_parser.py` に置き、`parse_semantic_model` が検査1〜6の後に呼ぶ（Task 4）。このタスクで先に作る。既知のキーだけを取り出す。

- [ ] **Step 2: テストが失敗することを確かめる**

Run: `uv run pytest tests/test_reach_graph.py -v`
Expected: FAIL（`build_semantic_model` が無い）

- [ ] **Step 3: `semantic_model.py`・`reach_graph.py`・`build_semantic_model` を実装する**

`path` は無向グラフを BFS で探す。経路は一意である（前提の表「検査8を通ったモデルでは…木」）。`simple_path_count` は DFS で単純路を数え上げる（関係が2本ある同じ2点の間は2本と数える）。`ReachGraph` の隣接表はタプルで持つ。

- [ ] **Step 4: テストが通ることを確かめる**

Run: `uv run pytest tests/test_reach_graph.py -v && uv run ty check src && uv run ruff check --fix`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/pickset tests/test_reach_graph.py
git commit -m "semantic model の型と到達グラフを作る

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: semantic model のパース（検査 1〜13）

**Files:**
- Modify: `src/pickset/datatypes.py`, `src/pickset/semantic_model_parser.py`, `src/pickset/sql_expressions.py`
- Test: `tests/test_semantic_model_parser.py`

**Interfaces:**
- Consumes: `build_semantic_model`・`ReachGraph`（Task 3）、`ValidationError`（Task 2）
- Produces:
  - `datatypes.DATATYPES: frozenset[str]`（`semantic-model.md`「Data types」の10値）
  - `datatypes.CARDINALITIES`・`datatypes.JOIN_OPS`
  - `datatypes.scalar_compatible(value: Any, datatype: str) -> bool`（下表）
  - `sql_expressions.DIALECT = ""`
  - `sql_expressions.ExpressionParseError(Exception)`。sqlglot の `ParseError` を包む。コアのほかのモジュールが sqlglot を import せずに済むようにするため
  - `sql_expressions.MetricExpressionInfo(columns: tuple[tuple[str | None, str], ...], has_aggregate: bool)`。`columns` は `(テーブル修飾, 列名)` を出現順に並べたもの
  - `sql_expressions.inspect_metric_expression(expression: str) -> MetricExpressionInfo`。パースできなければ `ExpressionParseError`
  - `semantic_model_parser.parse_semantic_model(doc: dict) -> tuple[SemanticModel, ReachGraph]`。失敗時は `ValidationError(doc="semantic-model", check=n, path=..., message=...)`

`scalar_compatible` の表。`bool` は `int` の、`datetime` は `date` のサブクラスなので、先に判定する。

| datatype | 受ける値 |
| --- | --- |
| `String` / `Time` | `str` |
| `Integer` | `int`（`bool` を除く） |
| `Decimal` / `Float` | `int` / `float`（`bool` を除く） |
| `Boolean` | `bool` |
| `Date` | `date`（`datetime` を除く）、`YYYY-MM-DD` の `str` |
| `DateTime` / `DateTimeTz` | `date`、`datetime`、ISO 8601 の日付・日時の `str` |
| `Opaque` | すべてのスカラー |

検査ごとの要点。番号の順に実行し、最初の失敗で止める。検査1〜6は dict の上で行い、通ったら `build_semantic_model` と `ReachGraph.from_model` を呼んで検査7〜13を行う。

| # | 実装の要点 |
| --- | --- |
| 1 | `semantic_model` がちょうど1要素のリスト |
| 2 | データセット `id`、関係 `name`、メトリック `name`、データセット内の field `name` の重複 |
| 3 | field・metric の `datatype` と `cardinality` が enum に含まれる（大小を区別） |
| 6 | `on` の `from` 列は関係の `from` データセット、`to` 列は `to` データセットの field |
| 7 | `from → to` の有向グラフの閉路 |
| 8 | 各データセットについて、全 population への `simple_path_count` の合計が1 |
| 12 | `inspect_metric_expression` が成功し、`has_aggregate` が真で、`columns` の `table` ごとに `metric.dataset` からの経路がすべて一側へのホップだけで構成される |
| 13 | `default_value` があれば `scalar_compatible(default_value, datatype)` |

`path` は `semantic_model[0].datasets[<i>].fields[<j>].datatype` のように、キーと添字をドットでつなぐ。

- [ ] **Step 1: Negative ケースのテストを書く**

各ケースはテスト用 model を最小限だけ変える。

```python
# tests/test_semantic_model_parser.py
import copy

import pytest
from conftest import load_test_model
from pickset.errors import ValidationError
from pickset.semantic_model_parser import parse_semantic_model

def _sm(m): return m["semantic_model"][0]
def _ds(m, i): return next(d for d in _sm(m)["datasets"] if d["id"] == i)
def _rel(m, n): return next(r for r in _sm(m)["relationships"] if r["name"] == n)
def _met(m, n): return next(x for x in _sm(m)["metrics"] if x["name"] == n)
def _add_rel(m, **r): _sm(m)["relationships"].append(r)

CASES = [
    ("N16a", lambda m: m.update(semantic_model=[]), 1),
    ("N16b", lambda m: m["semantic_model"].append(copy.deepcopy(_sm(m))), 1),
    ("N17a", lambda m: _sm(m)["datasets"].append(copy.deepcopy(_ds(m, "dim_titles"))), 2),
    ("N17b", lambda m: _ds(m, "dim_titles")["fields"].append(
        {"name": "NAME", "expression": "NAME2", "datatype": "String"}), 2),
    ("N18", lambda m: _ds(m, "dim_titles")["fields"][1].update(datatype="Str"), 3),
    ("N18m", lambda m: _met(m, "rental_count").update(datatype="integer"), 3),
    ("N19", lambda m: _rel(m, "lines_to_title").update(cardinality="one_to_thousand"), 3),
    ("N20", lambda m: _ds(m, "dim_members").update(population_key="NO_SUCH"), 4),
    ("N21", lambda m: _ds(m, "dim_members").pop("population_key"), 5),
    ("N22a", lambda m: _rel(m, "lines_to_title").update(to="no_such"), 6),
    ("N22b", lambda m: _rel(m, "lines_to_title")["on"][0].update({"from": "NO_SUCH"}), 6),
    ("N23", lambda m: _add_rel(m, name="members_to_rental", **{"from": "dim_members", "to": "fact_rental_progress"},
        cardinality="one_to_many", on=[{"from": "MEMBER_ID", "op": "eq", "to": "MEMBER_ID"}]), 7),
    ("N24", lambda m: _sm(m)["relationships"].remove(_rel(m, "events_to_line")), 8),
    ("N25", lambda m: (_ds(m, "fact_rental_line_events")["fields"].append(
        {"name": "RENTAL_ID", "expression": "RENTAL_ID", "datatype": "String"}),
        _add_rel(m, name="events_to_progress", **{"from": "fact_rental_line_events", "to": "fact_rental_progress"},
        cardinality="many_to_one", on=[{"from": "RENTAL_ID", "op": "eq", "to": "RENTAL_ID"}])), 8),
    ("N26", lambda m: _rel(m, "payments_to_member").update(cardinality="one_to_many"), 9),
    ("N27", lambda m: (_ds(m, "fact_payments").update(id="fact.payments"),
        _rel(m, "payments_to_member").update({"from": "fact.payments"})), 10),
    ("N28", lambda m: _ds(m, "dim_prefecture")["fields"].append(
        {"name": "a.b", "expression": "AB", "datatype": "String"}), 11),
    ("N29", lambda m: _sm(m)["metrics"].append({"name": "bad", "dataset": "fact_rental_progress",
        "datatype": "Integer", "expression": "COUNT(fact_rental_lines.LINE_ID)"}), 12),
    ("N29p", lambda m: _met(m, "rental_count").update(expression="COUNT("), 12),
    ("N29a", lambda m: _met(m, "rental_count").update(expression="fact_rental_progress.RENTAL_ID"), 12),
    ("N30", lambda m: _met(m, "last_rental_date").update(default_value="abc"), 13),
]

@pytest.mark.parametrize("cid,mutate,check", CASES, ids=[c[0] for c in CASES])
def test_negative(cid, mutate, check):
    m = load_test_model()
    mutate(m)
    with pytest.raises(ValidationError) as e:
        parse_semantic_model(m)
    assert (e.value.doc, e.value.check) == ("semantic-model", check)

def test_error_has_path():
    m = load_test_model()
    _ds(m, "dim_titles")["fields"][1].update(datatype="Str")
    with pytest.raises(ValidationError) as e:
        parse_semantic_model(m)
    i = next(n for n, d in enumerate(_sm(m)["datasets"]) if d["id"] == "dim_titles")
    assert e.value.path == f"semantic_model[0].datasets[{i}].fields[1].datatype"

def test_test_model_passes():
    model, graph = parse_semantic_model(load_test_model())
    assert model.dataset("dim_members").population_key == "MEMBER_ID"

def test_ossie_fields_are_ignored():
    m = load_test_model()
    extra = {"description": "説明", "label": "ラベル", "ai_context": "x", "custom_extensions": []}
    for d in _sm(m)["datasets"]:
        d.update(extra, primary_key=["X"], unique_keys=[])
        for f in d["fields"]:
            f.update(extra, dimension={"is_time": False})
    for r in _sm(m)["relationships"]:
        r.update(extra)
    for x in _sm(m)["metrics"]:
        x.update(extra)
    parse_semantic_model(m)
```

N18m は決定3（大小を区別する）を固定するケースである。N29p（パースできない）と N29a（集約関数が無い）は、「この計画で決めた振る舞い」の表の検査12の扱いを固定する。

- [ ] **Step 2: テストが失敗することを確かめる**

Run: `uv run pytest tests/test_semantic_model_parser.py -v`
Expected: FAIL（`parse_semantic_model` が無い）

- [ ] **Step 3: `datatypes.py`・`sql_expressions.py` の2関数・`parse_semantic_model` を実装する**

- [ ] **Step 4: テストが通ることを確かめる**

Run: `uv run pytest tests/test_semantic_model_parser.py tests/test_architecture.py -v && uv run ty check src && uv run ruff check --fix`
Expected: 25件 PASS

- [ ] **Step 5: Commit**

```bash
git add src/pickset tests/test_semantic_model_parser.py
git commit -m "semantic model のパース（検査1〜13）を実装する

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: 識別子の命名

`identifiers.py` は sqlglot を使わない（import-linter の契約）。メトリック列名も、集約関数の名前と列名の文字列から作る。

**Files:**
- Modify: `src/pickset/identifiers.py`
- Test: `tests/test_identifiers.py`

**Interfaces:**
- Consumes: `Relationship`（Task 3）
- Produces:
  - `canonical_json(obj: Any) -> str` / `hash8(text: str) -> str`
  - `subsegment_hash_input(declaration: dict) -> str`。YAML を読んだままのサブセグメントの dict を受け取る。`attribute_subsegment` は `{"where": ...}`、`aggregate_subsegment` は `{"dataset", "having"}` に、`where` があれば足し、`canonical_json` にする
  - `attribute_cte_name(hash_input: str) -> str`（`s_attr_<h>`）・`aggregate_cte_name(hash_input: str) -> str`（`s_agg_<h>`）・`aggregate_subquery_alias(hash_input: str) -> str`（`a_<h>`）・`main_alias(cte_name: str) -> str`（`<cte>_main`）
  - `set_operation_cte_name(op: str, child_cte_names: Sequence[str]) -> str`（`n_<op>_<hash8("<op>|<子1>|<子2>...")>`）
  - `on_string(relationship: Relationship) -> str`
  - `chain_alias(previous_alias: str, relationship: Relationship, physical_table: str) -> str`
  - `key_column_name(physical_column: str) -> str`（`key_<物理列名>`）
  - `metric_column_name(function: str, distinct: bool, physical_column: str | None) -> str`（`<fn>_<col>`、`<fn>_distinct_<col>`、`<fn>_all`。`function` は小文字の関数名）
  - `flag_column_name(tag_fields: Sequence[str]) -> str`（初出順・重複除去で `_` 連結。空なら `flag`）

- [ ] **Step 1: golden の実値でテストを書く**

```python
# tests/test_identifiers.py
from conftest import load_golden, load_test_model
from pickset import identifiers
from pickset.semantic_model_parser import build_semantic_model

def _hash_input(gid): return identifiers.subsegment_hash_input(load_golden(gid)["segment"]["set_expression"])
def _rel(name): return next(r for r in build_semantic_model(load_test_model()).relationships if r.name == name)

def test_attribute_cte_name():
    assert identifiers.attribute_cte_name(_hash_input("G1")) == "s_attr_39abe67f"

def test_aggregate_names_share_hash():
    h = _hash_input("G7")
    assert identifiers.aggregate_cte_name(h) == "s_agg_05520eda"
    assert identifiers.aggregate_subquery_alias(h) == "a_05520eda"

def test_yaml_date_and_iso_string_hash_equal():
    assert identifiers.aggregate_cte_name(_hash_input("G16")) == identifiers.aggregate_cte_name(_hash_input("G17")) == "s_agg_fada62d2"

def test_set_operation_cte_name():
    assert identifiers.set_operation_cte_name("intersect", ["s_agg_5490b0a8", "s_agg_05520eda"]) == "n_intersect_486b1260"

def test_chain_alias_from_population():
    assert identifiers.chain_alias("p", _rel("rental_to_member"), "fact_rental_progress") == "fact_rental_progress_72159461"

def test_chain_alias_from_main():
    assert identifiers.chain_alias("s_agg_8e049884_main", _rel("lines_to_title_history"), "dim_titles_history") \
        == "dim_titles_history_5333877c"

def test_on_string_multi_condition():
    assert identifiers.on_string(_rel("lines_to_title_history")) == "TITLE_IDeqTITLE_ID,RENTAL_DATEgteVALID_FROM,RENTAL_DATEltVALID_TO"

def test_metric_column_names():
    assert identifiers.metric_column_name("count", False, "RENTAL_ID") == "count_RENTAL_ID"
    assert identifiers.metric_column_name("count", True, "RENTAL_ID") == "count_distinct_RENTAL_ID"
    assert identifiers.metric_column_name("count", False, None) == "count_all"

def test_flag_column_name():
    assert identifiers.flag_column_name(["TITLE_ID", "X", "TITLE_ID"]) == "flag_TITLE_ID_X"
    assert identifiers.flag_column_name([]) == "flag"
```

- [ ] **Step 2: テストが失敗することを確かめる**

Run: `uv run pytest tests/test_identifiers.py -v`
Expected: FAIL（`identifiers` の関数が無い）

- [ ] **Step 3: `identifiers.py` を実装する**

- [ ] **Step 4: テストが通ることを確かめる**

Run: `uv run pytest tests/test_identifiers.py tests/test_architecture.py -v && uv run ty check src && uv run ruff check --fix`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/pickset/identifiers.py tests/test_identifiers.py
git commit -m "識別子の命名規則を実装する

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: セグメント仕様のパース（Stage 1）

`parse_segment` は dict を素通しせず、型付きの `SegmentSpec` を返す。エスケープハッチの構文もここで確かめる。

**Files:**
- Modify: `src/pickset/segment_spec.py`, `src/pickset/segment_spec_parser.py`, `src/pickset/references.py`, `src/pickset/datatypes.py`, `src/pickset/sql_expressions.py`
- Test: `tests/test_segment_spec_parser.py`

**Interfaces:**
- Consumes: `subsegment_hash_input`（Task 5）、`ExpressionParseError`（Task 4）
- Produces:
  - `datatypes.PREDICATE_OPS: dict[str, frozenset[str] | None]`（`segment-spec.md`「Predicate operators」。`None` は全型）・`datatypes.HAVING_OPS: frozenset[str]`
  - `references.TAG_PATTERN`（`\{\{\s*(.*?)\s*\}\}`）、`references.tag_tokens(expression: str) -> tuple[str, ...]`（初出順、重複を残す）、`references.replace_tags(expression: str, replacement: Callable[[str], str]) -> str`
  - `sql_expressions.check_condition_syntax(expression: str) -> None`。`parse_one(expression, into=exp.Condition, dialect=DIALECT)` が失敗したら `ExpressionParseError`
  - `segment_spec.py` の型（すべて frozen dataclass。`path` は文書内の位置）:
    - `FieldValue(name: str)`・`RelativeDate(offset: int, unit: str)`
    - `Scalar = str | int | float | bool | date | datetime`、`Value = Scalar | tuple[Scalar, ...] | FieldValue | RelativeDate | None`
    - `Predicate(field: str, op: str, value: Value, path: str)`
    - `EscapeHatchPredicate(expression: str, path: str)`
    - `BooleanExpression(op: Literal["and", "or"], nodes: tuple[PredicateExpression, ...])`
    - `NotExpression(node: PredicateExpression)`
    - `PredicateExpression = Predicate | EscapeHatchPredicate | BooleanExpression | NotExpression`
    - `MetricHaving(name: str, op: str, value: Value, path: str)`・`SqlHaving(expression: str, default_value: bool | None, path: str)`
    - `AttributeSubsegment(hash_input: str, where: PredicateExpression, path: str)`
    - `AggregateSubsegment(hash_input: str, dataset: str, where: PredicateExpression | None, having: MetricHaving | SqlHaving, path: str)`
    - `SetOperation(op: Literal["union", "intersect", "except"], nodes: tuple[SetExpression, ...], path: str)`
    - `SetExpression = AttributeSubsegment | AggregateSubsegment | SetOperation`
    - `SegmentSpec(name: str, population: str, set_expression: SetExpression)`
  - `segment_spec_parser.parse_segment(doc: dict) -> SegmentSpec`。失敗時は `ValidationError(doc="segment-spec", ...)` か `EscapeHatchSyntaxError`

Stage 1 の要点。`path` は `set_expression` から始め、`set_expression.nodes[1].where.field` のように書く。

| # | 実装の要点 |
| --- | --- |
| 1 | `version == "0.0.1"` |
| 2 | `segment.name` / `population` / `set_expression` の存在。各 `kind` の判別と必須フィールド。`nodes` は2個以上。Value Node の `kind` の判別。`relative_date` に `offset` があれば `unit` が `day` |
| 3 | `op` が `PREDICATE_OPS` / `HAVING_OPS` にある。`in` / `not_in` は空でないリスト。`is_null` / `is_not_null` は `value` キーが無い。それ以外はスカラーか Value Node |
| 4 | `predicate.field`・`{kind: field}.name`・述語エスケープハッチのタグ内のドットが0個か1個 |
| 16 | `having.kind = sql` の `default_value` が `bool` |
| 17 | `having.kind = sql` のタグにドットが無い |
| 18 | `in` / `not_in` のリスト要素が `str` / `int` / `float` / `bool` / `date` / `datetime` |

番号付きの検査をすべて通った後、エスケープハッチ（述語と having）のタグを仮の識別子 `__tag_<n>` に置き換え、`check_condition_syntax` に渡す。`ExpressionParseError` は `EscapeHatchSyntaxError(path, expression)` にする。

`hash_input` は、型に変換する前の dict を `subsegment_hash_input` に渡して作る。

- [ ] **Step 1: テストを書く**

```python
# tests/test_segment_spec_parser.py
import pytest
from conftest import segment
from pickset.errors import EscapeHatchSyntaxError, ValidationError
from pickset.segment_spec import AttributeSubsegment, Predicate
from pickset.segment_spec_parser import parse_segment

def _attr(where): return {"kind": "attribute_subsegment", "where": where}
def _p(field, op, **kw): return {"kind": "predicate", "field": field, "op": op, **kw}
def _agg_sql_having(**having):
    return {"kind": "aggregate_subsegment", "dataset": "fact_rental_progress",
            "having": {"kind": "sql", **having}}

G1 = _attr(_p("AGE_GROUP", "eq", value="40代"))

def _with_version(v):
    d = segment(G1); d["version"] = v; return d

def _without_version():
    d = segment(G1); del d["version"]; return d

CASES = [
    ("N1a", _with_version("0.0.2"), 1),
    ("N1b", _without_version(), 1),
    ("N2a", segment({"kind": "xor", "nodes": [G1, G1]}), 2),
    ("N2b", segment({"kind": "intersect"}), 2),
    ("N2c", segment({"kind": "union", "nodes": [G1]}), 2),
    ("N3a", segment(_attr(_p("AGE_GROUP", "in", value="40代"))), 3),
    ("N3b", segment(_attr(_p("LAST_LOGIN_AT", "is_null", value=None))), 3),
    ("N3c", segment(_attr(_p("AGE_GROUP", "in", value=[]))), 3),
    ("N3d", segment(_attr(_p("AGE_GROUP", "between", value=1))), 3),
    ("N4", segment(_attr(_p("this.is.id.column", "eq", value=1))), 4),
    ("N4t", segment(_attr({"kind": "sql", "expression": "{{ a.b.c }} = 1"})), 4),
    ("N31", segment(_agg_sql_having(expression="COUNT(*) > 0", default_value="abc")), 16),
    ("N32", segment(_agg_sql_having(expression="COUNT({{ dim_titles.CATEGORY }}) > 0")), 17),
    ("C18", segment(_attr(_p("AGE_GROUP", "in", value=["40代", None]))), 18),
]

@pytest.mark.parametrize("cid,doc,check", CASES, ids=[c[0] for c in CASES])
def test_negative(cid, doc, check):
    with pytest.raises(ValidationError) as e:
        parse_segment(doc)
    assert (e.value.doc, e.value.check) == ("segment-spec", check)

def test_error_path_points_into_nested_node():
    doc = segment({"kind": "union", "nodes": [G1, _attr(_p("AGE_GROUP", "in", value="x"))]})
    with pytest.raises(ValidationError) as e:
        parse_segment(doc)
    assert e.value.path == "set_expression.nodes[1].where.value"

@pytest.mark.parametrize("expr", ["{{ AGE_GROUP }} = 1; DROP TABLE x", "SELECT 1", "{{ AGE_GROUP }} ="])
def test_escape_hatch_syntax_error(expr):
    with pytest.raises(EscapeHatchSyntaxError) as e:
        parse_segment(segment(_attr({"kind": "sql", "expression": expr})))
    assert e.value.path == "set_expression.where"

def test_returns_typed_spec_with_tuple_values():
    spec = parse_segment(segment(_attr(_p("AGE_GROUP", "in", value=["40代", "50代"]))))
    assert isinstance(spec.set_expression, AttributeSubsegment)
    assert isinstance(spec.set_expression.where, Predicate)
    assert spec.set_expression.where.value == ("40代", "50代")
    hash(spec)  # dict もリストも残っていない

def test_golden_inputs_pass(golden_docs):
    for doc in golden_docs:
        parse_segment(doc)
```

N32 のデータセットは、テスト用 model に無い `dim_products` の代わりに `dim_titles` を使う。

- [ ] **Step 2: テストが失敗することを確かめる**

Run: `uv run pytest tests/test_segment_spec_parser.py -v`
Expected: FAIL（`parse_segment` が無い）

- [ ] **Step 3: 型と `parse_segment` を実装する**

- [ ] **Step 4: テストが通ることを確かめる**

Run: `uv run pytest tests/test_segment_spec_parser.py tests/test_architecture.py -v && uv run ty check src && uv run ruff check --fix`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/pickset tests/test_segment_spec_parser.py
git commit -m "セグメント仕様のパース（Stage 1）を実装する

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: セグメント仕様の解決（Stage 2）

**Files:**
- Modify: `src/pickset/resolver.py`, `src/pickset/references.py`, `src/pickset/datatypes.py`
- Test: `tests/test_resolver.py`

**Interfaces:**
- Consumes: `SegmentSpec` とその型（Task 6）、`ReachGraph`・`leading_to_many_hops`・`is_valid_shape`（Task 3）、`inspect_metric_expression`（Task 4）
- Produces:
  - `datatypes.fields_compatible(a: str, b: str) -> bool`。同じ群なら互換。群は `{Integer, Decimal, Float}`・`{Date, DateTime, DateTimeTz}`・`{String}`・`{Boolean}`・`{Time}`。`Opaque` はどれとも互換
  - `references.FieldReference(dataset_id: str, field: Field, path: ReachPath)`
  - `references.resolve_reference(token: str, origin: str, model: SemanticModel, graph: ReachGraph) -> FieldReference | None`。ドットなしは起点の field、`<id>.<field>` は起点と連結なデータセットの field。見つからなければ `None`
  - `references.reachable_field_names(origin: str, model: SemanticModel, graph: ReachGraph) -> tuple[str, ...]`。起点の field 名と、連結なデータセットの `<id>.<field>`。候補を選ぶ範囲に使う
  - `resolver.py` の型（すべて frozen dataclass）:
    - `ResolvedPredicate(op: str, value: Value, references: tuple[FieldReference, ...])`。`references` は左辺、右辺が `FieldValue` ならその順
    - `ResolvedEscapeHatchPredicate(expression: str, tags: tuple[tuple[str, FieldReference], ...])`
    - `ResolvedBooleanExpression(op: Literal["and", "or"], nodes: tuple[ResolvedPredicateExpression, ...])`・`ResolvedNotExpression(node: ResolvedPredicateExpression)`
    - `ResolvedPredicateExpression = ResolvedPredicate | ResolvedEscapeHatchPredicate | ResolvedBooleanExpression | ResolvedNotExpression`
    - `ResolvedMetricHaving(metric: Metric, metric_references: tuple[FieldReference, ...], op: str, value: Value)`・`ResolvedSqlHaving(expression: str, default_value: bool | None, tags: tuple[tuple[str, FieldReference], ...])`
    - `ResolvedAttributeSubsegment(hash_input: str, where: ResolvedPredicateExpression)`
    - `ResolvedAggregateSubsegment(hash_input: str, dataset: str, key_path: ReachPath, where: ResolvedPredicateExpression | None, having: ResolvedMetricHaving | ResolvedSqlHaving)`
    - `ResolvedSetOperation(op: Literal["union", "intersect", "except"], nodes: tuple[ResolvedSetExpression, ...])`
    - `ResolvedSetExpression = ResolvedAttributeSubsegment | ResolvedAggregateSubsegment | ResolvedSetOperation`
    - `ResolvedSegment(population: str, root: ResolvedSetExpression)`
  - `resolver.resolve_segment(spec: SegmentSpec, model: SemanticModel, graph: ReachGraph) -> ResolvedSegment`

Stage 2 の要点。起点は `attribute_subsegment` では `population`、`aggregate_subsegment` では `dataset` である。集合式を前順に辿り、述語ごとに検査を番号順に当てる。`path` は `SegmentSpec` の各ノードの `path` に、`.field` などを足して作る。

| # | 実装の要点 |
| --- | --- |
| 5 | `population` が `population_key` を持つデータセットの `id` |
| 6 / 8 / 9 | `resolve_reference` が `None` を返さない。述語エスケープハッチのタグ、having エスケープハッチのタグ（検査8）にも当てる |
| 7 | `dataset` が宣言済み。**加えて**、`dataset` から population への経路が、1本以上の一側へのホップだけで構成される（仕様に無い判断）。この経路を `key_path` にする |
| 10 | `name` が宣言済みメトリック。**加えて**、メトリックの `dataset` がサブセグメントの `dataset` と一致する（仕様に無い判断） |
| 11 | `PREDICATE_OPS[op]` が `None` か、左辺の datatype を含む |
| 12 | スカラー（タプルなら各要素）が `scalar_compatible`。`RelativeDate` は左辺が `Date` / `DateTime` / `DateTimeTz` のときだけ互換 |
| 13 | `fields_compatible(左辺, 右辺)` |
| 14 | 述語が名指しする全データセット（エスケープハッチではタグの全データセット）の `leading_to_many_hops(path)` が、2つずつ見て一方が他方の先頭部分 |
| 15 | 名指しした全データセットの経路が `is_valid_shape` |

メトリック式の列は `inspect_metric_expression` で取り出し、`resolve_reference(f"{table}.{column}", metric.dataset, ...)` で `metric_references` にする。

名前が見つからないことを見る検査では、`message` の末尾に `difflib.get_close_matches(name, 範囲, n=3)` の候補を `候補: <名前1>, <名前2>` の形で足す。並びは `get_close_matches` が返す近い順のままにする。候補が無ければ足さない。

| 検査 | 候補を選ぶ範囲 |
| --- | --- |
| 5 | `population_key` を持つデータセットの `id` |
| 6・8・9 | `reachable_field_names(起点)` |
| 7 | 宣言済みデータセットの `id` |
| 10 | 宣言済みメトリックの名前 |

- [ ] **Step 1: テストを書く**

```python
# tests/test_resolver.py
import pytest
from conftest import load_test_model, segment
from pickset.errors import ValidationError
from pickset.resolver import ResolvedAggregateSubsegment, resolve_segment
from pickset.segment_spec_parser import parse_segment
from pickset.semantic_model_parser import parse_semantic_model

def _p(field, op, **kw): return {"kind": "predicate", "field": field, "op": op, **kw}
def _attr(where): return {"kind": "attribute_subsegment", "where": where}
def _agg(dataset, where=None, metric="rental_count"):
    n = {"kind": "aggregate_subsegment", "dataset": dataset,
         "having": {"kind": "metric", "name": metric, "op": "gte", "value": 1}}
    if where: n["where"] = where
    return n
def _f(name): return {"kind": "field", "name": name}

def _resolve(doc):
    model, graph = parse_semantic_model(load_test_model())
    return resolve_segment(parse_segment(doc), model, graph)

CASES = [
    ("N5a", segment(_attr(_p("AGE_GROUP", "eq", value="x")), population="no_such"), 5),
    ("N5b", segment(_attr(_p("REGION", "eq", value="x")), population="dim_prefecture"), 5),
    ("N6", segment(_attr(_p("NO_SUCH", "eq", value="x"))), 6),
    ("N7", segment(_agg("no_such")), 7),
    ("N7up", segment(_agg("dim_prefecture", metric="rental_count")), 7),
    ("N8", segment(_agg("fact_rental_progress", _p("NO_SUCH", "eq", value="x"))), 8),
    ("N9", segment(_agg("fact_rental_progress", _p("RETURN_DATE", "gt", value=_f("NO_SUCH")))), 9),
    ("N10", segment({**_agg("fact_rental_progress"), "having": {"kind": "metric", "name": "no_such", "op": "gte", "value": 1}}), 10),
    ("N10ds", segment(_agg("fact_rental_lines", metric="rental_count")), 10),
    ("N11", segment(_agg("fact_rental_progress", _p("DVD_BLURAY_ITEMS", "like", value="%1%"))), 11),
    ("N12", segment(_agg("fact_rental_progress", _p("DVD_BLURAY_ITEMS", "eq", value="abc"))), 12),
    ("N12rd", segment(_attr(_p("AGE_GROUP", "gt", value={"kind": "relative_date", "offset": -1, "unit": "day"}))), 12),
    ("N13", segment(_agg("fact_rental_progress", _p("RETURN_DATE", "gt", value=_f("MEMBER_ID")))), 13),
    ("N14", segment(_agg("fact_rental_progress", _p("fact_rental_lines.TITLE_ID", "eq", value=_f("fact_rental_shipments.STATUS")))), 14),
    ("N14t", segment(_agg("fact_rental_progress", {"kind": "sql", "expression":
        "{{ fact_rental_lines.TITLE_ID }} = {{ fact_rental_shipments.STATUS }}"})), 14),
    ("N15", segment(_agg("fact_rental_progress", _p("fact_payments.AMOUNT", "gt", value=50000))), 15),
    ("N33", segment(_agg("fact_rental_lines", _p("fact_rental_shipments.STATUS", "eq", value="delivered"), metric="rental_line_count")), 15),
]

@pytest.mark.parametrize("cid,doc,check", CASES, ids=[c[0] for c in CASES])
def test_negative(cid, doc, check):
    with pytest.raises(ValidationError) as e:
        _resolve(doc)
    assert (e.value.doc, e.value.check) == ("segment-spec", check)

def test_missing_field_has_path_and_suggestion():
    with pytest.raises(ValidationError) as e:
        _resolve(segment(_attr(_p("MEMBERSHP_TIER", "eq", value="GOLD"))))
    assert e.value.path == "set_expression.where.field"
    assert "候補: MEMBERSHIP_TIER" in e.value.message

def test_type_mismatch_has_no_suggestion():
    with pytest.raises(ValidationError) as e:
        _resolve(segment(_agg("fact_rental_progress", _p("DVD_BLURAY_ITEMS", "eq", value="abc"))))
    assert "候補" not in e.value.message

def test_key_path_is_resolved():
    resolved = _resolve(segment(_agg("fact_rental_lines", metric="rental_line_count")))
    assert isinstance(resolved.root, ResolvedAggregateSubsegment)
    assert [h.relationship.name for h in resolved.root.key_path] == ["lines_to_progress", "rental_to_member"]

def test_golden_inputs_pass(golden_docs):
    for doc in golden_docs:
        _resolve(doc)
```

テスト用 model に合わせて、`test-cases.md` の例から次の3件を置き換えた。

| ケース | 文書の例 | テストの入力 | 理由 |
| --- | --- | --- | --- |
| N11 | `Boolean` の field に `like` | `Integer` の field に `like` | テスト用 model に `Boolean` の field が無い |
| N14 | 起点 `fact_orders` で明細と配送 | 起点 `fact_rental_progress` で明細と配送 | `fact_orders` が無い。経路が分かれる形は同じ |
| N32 | `dim_products.CATEGORY` | `dim_titles.CATEGORY`（Task 6） | `dim_products` が無い |

- [ ] **Step 2: テストが失敗することを確かめる**

Run: `uv run pytest tests/test_resolver.py -v`
Expected: FAIL（`resolve_segment` が無い）

- [ ] **Step 3: `resolve_segment`・`FieldReference`・`fields_compatible` を実装する**

- [ ] **Step 4: テストが通ることを確かめる**

Run: `uv run pytest tests/test_resolver.py tests/test_architecture.py -v && uv run ty check src && uv run ruff check --fix`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/pickset tests/test_resolver.py
git commit -m "セグメント仕様の解決（Stage 2）を実装する

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: NNF と EXISTS 境界

参照を解決した述語式から、EXISTS の境界を決める。sqlglot の式も識別子も作らない（import-linter の契約）。

**Files:**
- Modify: `src/pickset/exists_boundaries.py`
- Test: `tests/test_exists_boundaries.py`

**Interfaces:**
- Consumes: `ResolvedPredicateExpression` とその型（Task 7）、`Hop`・`leading_to_many_hops`（Task 3）
- Produces（すべて frozen dataclass）:
  - `FromScope(root: str, to_one_hops: tuple[Hop, ...])`。1つの `FROM` の起点データセットと、そこに並べる一側へのホップ（登録順、到達先1つにつき1本）
  - `PredicateAtom(op: str, value: Value, references: tuple[FieldReference, ...], negated: bool)`
  - `EscapeHatchAtom(expression: str, tags: tuple[tuple[str, FieldReference], ...], negated: bool)`
  - `BooleanNode(op: Literal["and", "or"], children: tuple[PredicateNode, ...])`
  - `ExistsNode(hop: Hop, scope: FromScope, body: PredicateNode)`
  - `PredicateNode = PredicateAtom | EscapeHatchAtom | BooleanNode | ExistsNode`
  - `to_negation_normal_form(expression: ResolvedPredicateExpression) -> ResolvedPredicateExpression`。`not(and)` / `not(or)` を De Morgan で押し下げ、`not(not(x))` を `x` にする。`op` は反転しない
  - `place_exists_boundaries(expression: ResolvedPredicateExpression, origin: str) -> tuple[PredicateNode, tuple[Hop, ...]]`。2つ目の戻り値は、境界の外側の `FROM` に置く一側へのホップ（登録順）

境界の決め方。原子の「EXISTS の段 `d` の鍵」を、原子が名指しするデータセットのうち `leading_to_many_hops` が最も長いものの `leading_to_many_hops[d]`（無ければ `None`）と定める。部分木の鍵の集合を `K` とする。

1. `K == {None}`: そのまま置く
2. `K == {k}`（`k` は `None` でない）: `ExistsNode(k, <k の到達先を root にした FromScope>, <段 d+1 で部分木を再帰したもの>)` で包む
3. それ以外: `BooleanNode` の子に降りて、段 `d` のまま1に戻る

`FromScope.to_one_hops` には、その段で参照される一側へのホップを、原子の宣言順に登録する。

- [ ] **Step 1: テストを書く**

```python
# tests/test_exists_boundaries.py
from conftest import load_test_model, segment
from pickset.exists_boundaries import BooleanNode, ExistsNode, PredicateAtom, place_exists_boundaries
from pickset.resolver import resolve_segment
from pickset.segment_spec_parser import parse_segment
from pickset.semantic_model_parser import parse_semantic_model

def _p(f, op="eq", v="x"): return {"kind": "predicate", "field": f, "op": op, "value": v}

def _place(where, origin):
    model, graph = parse_semantic_model(load_test_model())
    if origin == "dim_members":
        node = {"kind": "attribute_subsegment", "where": where}
    else:
        node = {"kind": "aggregate_subsegment", "dataset": origin, "where": where,
                "having": {"kind": "metric", "name": "rental_count", "op": "gte", "value": 1}}
    resolved = resolve_segment(parse_segment(segment(node)), model, graph)
    return place_exists_boundaries(resolved.root.where, origin)

def test_mixed_tree_splits_into_exists_and_base():
    # sql-generation.md「EXISTS境界」の例を本 model の名前に置き換えたもの
    t, _ = _place({"kind": "not", "node": {"kind": "and", "nodes": [
        _p("fact_rental_lines.TITLE_ID"), _p("TITLE")]}}, "fact_rental_progress")
    assert isinstance(t, BooleanNode) and t.op == "or"
    assert isinstance(t.children[0], ExistsNode) and t.children[0].hop.target == "fact_rental_lines"
    assert isinstance(t.children[0].body, PredicateAtom) and t.children[0].body.negated
    assert isinstance(t.children[1], PredicateAtom) and t.children[1].negated

def test_same_target_atoms_share_one_exists():
    t, _ = _place({"kind": "and", "nodes": [_p("fact_rental_lines.TITLE_ID"), _p("fact_rental_lines.LINE_ID")]},
                  "fact_rental_progress")
    assert isinstance(t, ExistsNode) and isinstance(t.body, BooleanNode)

def test_two_to_many_hops_nest_exists():
    t, _ = _place(_p("fact_rental_line_events.EVENT_TYPE"), "fact_rental_progress")
    assert isinstance(t, ExistsNode) and isinstance(t.body, ExistsNode)
    assert t.body.scope.root == "fact_rental_line_events"

def test_to_one_inside_exists_goes_to_inner_scope():
    t, outer_to_one_hops = _place(_p("dim_titles.CATEGORY", v="DVD"), "fact_rental_progress")
    assert isinstance(t, ExistsNode) and outer_to_one_hops == ()
    assert [h.relationship.name for h in t.scope.to_one_hops] == ["lines_to_title"]

def test_to_one_only_is_not_wrapped():
    t, outer_to_one_hops = _place(_p("dim_prefecture.REGION"), "dim_members")
    assert isinstance(t, PredicateAtom)
    assert [h.relationship.name for h in outer_to_one_hops] == ["members_to_prefecture"]
```

- [ ] **Step 2: テストが失敗することを確かめる**

Run: `uv run pytest tests/test_exists_boundaries.py -v`
Expected: FAIL（`place_exists_boundaries` が無い）

- [ ] **Step 3: `exists_boundaries.py` を実装する**

- [ ] **Step 4: テストが通ることを確かめる**

Run: `uv run pytest tests/test_exists_boundaries.py tests/test_architecture.py -v && uv run ty check src && uv run ruff check --fix`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/pickset/exists_boundaries.py tests/test_exists_boundaries.py
git commit -m "NNF正規化とEXISTS境界の導出を実装する

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 9: 論理プランと描画の骨格（到達なしの属性サブセグメント）

**Files:**
- Modify: `src/pickset/planner.py`, `src/pickset/renderer.py`, `src/pickset/sql_expressions.py`, `src/pickset/compiler.py`, `tests/test_golden.py`（`PENDING` から G1〜G4・G20〜G25 を消す）
- Test: `tests/test_renderer.py`

**Interfaces:**
- Consumes: `parse_semantic_model`（Task 4）、`identifiers`（Task 5）、`parse_segment`（Task 6）、`resolve_segment`（Task 7）、`place_exists_boundaries`・`FromScope`（Task 8）
- Produces:
  - `planner.AttributeSubsegmentNode(hash_input: str, scope: FromScope, where: PredicateNode)`
  - `planner.AggregateSubsegmentNode(hash_input: str, dataset: str, scope: FromScope, key_path: ReachPath, key_column: Field, where: PredicateNode | None, having: ResolvedMetricHaving | ResolvedSqlHaving)`。having は解決の型をそのまま使い、新しい型を作らない
  - `planner.SetOperationNode(op: Literal["union", "intersect", "except"], nodes: tuple[LogicalNode, ...])`
  - `planner.LogicalNode = AttributeSubsegmentNode | AggregateSubsegmentNode | SetOperationNode`（型エイリアス。ノードは基底クラスも `accept()` も持たない）
  - `planner.LogicalPlan(population: str, root: LogicalNode)`
  - `planner.plan_segment(resolved: ResolvedSegment) -> LogicalPlan`
  - `sql_expressions` に値と op の描画を足す: `literal(value: Value, left_datatype: str) -> exp.Expression`、`predicate_condition(op: str, left: exp.Expression, right: exp.Expression | tuple[exp.Expression, ...] | None) -> exp.Expression`、`and_all(conditions: Sequence[exp.Expression]) -> exp.Expression`、`or_all(conditions: Sequence[exp.Expression]) -> exp.Expression`、`column(alias: str, physical_column: str) -> exp.Column`
  - `renderer.render_sql(plan: LogicalPlan, model: SemanticModel) -> str`
  - `compiler.compile_segment(model_doc, segment_doc, optimize=False) -> str`。`parse_semantic_model` → `parse_segment` → `resolve_segment` → `plan_segment` → `render_sql` の順に呼ぶ。`optimize` は 0.0.1 では出力を変えない

`renderer.py` の中で、ノードの種類ごとの分岐は `_render_node(node: LogicalNode, context: RenderContext) -> str` の `match` 文1か所に集める。`_render_node` は、そのノードの CTE を `context` に登録して CTE 名を返す。最後の分岐は `case _: assert_never(node)`。このタスクでは、集約と集合式の `case` は `NotImplementedError` を投げてよい。

描画の規則（`sql-generation.md`「4. 属性サブセグメント」「7. 述語とopの対応表」「8. 時点式と絶対日付」）。

| 入力 | 描画 |
| --- | --- |
| サブセグメント | `WITH <cte> AS (SELECT p.<pk> FROM <source> AS p WHERE <述語>) SELECT <pk> FROM <cte>` |
| `ne` / `is_empty` / `is_not_empty` | `x <> v` / `x = ''` / `x <> ''` |
| `not_in` / `is_not_null` | `exp.Not(this=<In>)` / `exp.Not(this=<Is>)`（括弧なし） |
| `negated` の原子 | `exp.Not(this=exp.Paren(this=<原子>))` |
| `and` | `exp.And` を左から組む。子が `exp.Or` なら `exp.Paren` で包む |
| `or` | `exp.Or` を左から組む。子は包まない |
| `str` / `int` / `float` / `bool` | 文字列・数値・真偽値のリテラル |
| `date`、または日付系の左辺に対する `YYYY-MM-DD` の `str` | `CAST('<iso>' AS DATE)` |
| `datetime` | `CAST('<iso>' AS TIMESTAMP)` |
| `RelativeDate`（`offset` が0か省略） | `CURRENT_DATE` |
| `RelativeDate`（`offset` が負 / 正） | `CURRENT_DATE - INTERVAL '<絶対値>' DAY` / `CURRENT_DATE + INTERVAL '<n>' DAY` |
| `FieldValue` | 右辺の field の列 |

`exp.or_` / `exp.and_` は使わない。余分な括弧を足すためである。

- [ ] **Step 1: golden で検出できない描画規則のテストを書く**

```python
# tests/test_renderer.py
import datetime
from conftest import load_test_model, normalize, segment
from pickset import compile_segment

def _attr_sql(where):
    return compile_segment(load_test_model(), segment({"kind": "attribute_subsegment", "where": where}))

def _p(f, op, v): return {"kind": "predicate", "field": f, "op": op, "value": v}

def test_single_quote_is_escaped():
    assert "= 'O''Neil'" in _attr_sql(_p("AGE_GROUP", "eq", "O'Neil"))

def test_no_and_on_stay_strings():
    sql = _attr_sql({"kind": "or", "nodes": [_p("AGE_GROUP", "eq", "no"), _p("AGE_GROUP", "eq", "on")]})
    assert "'no'" in sql and "'on'" in sql

def test_or_inside_and_is_parenthesized():
    a, b, c = (_p("AGE_GROUP", "eq", v) for v in ("A", "B", "C"))
    sql = normalize(_attr_sql({"kind": "and", "nodes": [{"kind": "or", "nodes": [a, b]}, c]}))
    assert "(\n" in sql.split("WHERE")[1]

def test_and_inside_or_is_not_parenthesized():
    a, b, c = (_p("AGE_GROUP", "eq", v) for v in ("A", "B", "C"))
    sql = normalize(_attr_sql({"kind": "or", "nodes": [{"kind": "and", "nodes": [a, b]}, c]}))
    assert "(" not in sql.split("WHERE")[1].split(")\nSELECT")[0]

def test_iso_string_on_string_field_is_not_cast():
    assert "CAST" not in _attr_sql(_p("AGE_GROUP", "eq", "2026-08-13"))

def test_datetime_value_is_cast_to_timestamp():
    assert "CAST('2026-08-13T10:00:00' AS TIMESTAMP)" in _attr_sql(
        _p("LAST_LOGIN_AT", "gte", datetime.datetime(2026, 8, 13, 10)))

def test_output_keeps_physical_case_and_quotes():
    assert '"p"."AGE_GROUP"' in _attr_sql(_p("AGE_GROUP", "eq", "40代"))

def test_caller_dict_is_not_mutated():
    model = load_test_model()
    doc = segment({"kind": "attribute_subsegment", "where": _p("AGE_GROUP", "in", ["40代"])})
    before = repr((model, doc))
    compile_segment(model, doc)
    assert repr((model, doc)) == before
```

- [ ] **Step 2: テストが失敗することを確かめる**

Run: `uv run pytest tests/test_renderer.py -v`
Expected: FAIL（`compile_segment` が `NotImplementedError`）

- [ ] **Step 3: `planner.py`・`renderer.py`・`sql_expressions.py` の描画関数を実装し、`compile_segment` をつなぐ**

- [ ] **Step 4: `tests/test_golden.py` の `PENDING` から G1〜G4・G20〜G25 を消す**

- [ ] **Step 5: テストが通ることを確かめる**

Run: `uv run pytest -v && uv run ty check src && uv run ruff check --fix`
Expected: `test_renderer.py` は全件 PASS。`test_golden` は G1〜G4・G20〜G25 の10件が PASS、残り27件が XFAIL

- [ ] **Step 6: Commit**

```bash
git add src/pickset tests
git commit -m "論理プランと描画の骨格を作り、到達なしの属性サブセグメントを描画する

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 10: 到達なしの集約サブセグメント

**Files:**
- Modify: `src/pickset/planner.py`, `src/pickset/renderer.py`, `src/pickset/sql_expressions.py`, `tests/test_golden.py`（`PENDING` から G6・G7・G12〜G17・G15b・G32 を消す）
- Test: `tests/test_renderer.py`

**Interfaces:**
- Consumes: Task 9 の `render_sql` と `plan_segment`
- Produces:
  - `_render_node` の `case AggregateSubsegmentNode()` の実装（1ホップのキー解決まで）
  - `sql_expressions.metric_aggregate(expression: str, column_for: Callable[[str | None, str], exp.Column]) -> tuple[exp.Expression, str, bool, str | None]`。メトリック式をパースし、列を `column_for(テーブル修飾, 列名)` で置き換えた式と、最初の集約関数の名前（小文字）・`DISTINCT` の有無・その中の最初の列の物理名を返す。`identifiers.metric_column_name` に渡す値である

描画の規則（`sql-generation.md`「5. 集約サブセグメント」）。

| 部分 | 描画 |
| --- | --- |
| CTE | `SELECT p.<pk> FROM <population source> AS p LEFT JOIN (<事前集約>) AS a_<h> ON p.<pk> = a_<h>.key_<キー列> WHERE <判定>` |
| 事前集約 | `SELECT <キー列> AS key_<キー列>, <メトリック式> AS <メトリック列名> FROM <dataset source> AS <cte>_main [WHERE <述語>] GROUP BY <キー列>` |
| キー列 | `key_path` の最後のホップの `on` のうち、population 側の列が `population_key` を指す条件の、反対側の列。`planner` が `key_column` に入れる |
| メトリック式 | `exp.Column` のうち `table` がデータセット id のものを `<別名>.<物理列名>` に置き換える。`COUNT(*)` はそのまま |
| メトリック列名 | 式を前順に辿って最初の集約関数と、その中の最初の列から `metric_column_name` で作る |
| 判定 | `default_value` があれば `COALESCE(a_<h>.<列>, <既定値>) <op> <値>`、無ければ `a_<h>.<列> <op> <値>`。値と既定値の描画は Task 9 と同じ規則で、左辺の型にメトリックの `datatype` を使う |

- [ ] **Step 1: 物理列名のテストを書く（Review Focus 5）**

```python
# tests/test_renderer.py に追加
def test_physical_column_names_are_used_everywhere():
    m = load_test_model()
    sm = m["semantic_model"][0]
    progress = next(d for d in sm["datasets"] if d["id"] == "fact_rental_progress")
    for f in progress["fields"]:
        if f["name"] in ("MEMBER_ID", "RENTAL_ID", "RENTAL_DATE"):
            f["expression"] = f["name"] + "_COL"
    sql = compile_segment(m, segment({
        "kind": "aggregate_subsegment", "dataset": "fact_rental_progress",
        "where": _p("RENTAL_DATE", "gt", "2026-01-01"),
        "having": {"kind": "metric", "name": "rental_count", "op": "gte", "value": 1}}))
    for s in ('"key_MEMBER_ID_COL"', '"count_RENTAL_ID_COL"', '_main"."RENTAL_DATE_COL"', 'GROUP BY'):
        assert s in sql
    assert '"RENTAL_ID"' not in sql

def test_metric_without_default_has_no_coalesce():
    sql = compile_segment(load_test_model(), segment({
        "kind": "aggregate_subsegment", "dataset": "fact_rental_progress",
        "having": {"kind": "metric", "name": "last_rental_date", "op": "lt",
                   "value": {"kind": "relative_date", "offset": -365, "unit": "day"}}}))
    assert "COALESCE" not in sql and "INTERVAL '365' DAY" in sql
```

- [ ] **Step 2: テストが失敗することを確かめる**

Run: `uv run pytest tests/test_renderer.py -v`
Expected: 追加の2件が FAIL（`NotImplementedError`）

- [ ] **Step 3: 集約サブセグメントの `case` を実装し、`PENDING` から担当分を消す**

- [ ] **Step 4: テストが通ることを確かめる**

Run: `uv run pytest -v && uv run ty check src && uv run ruff check --fix`
Expected: `test_renderer.py` は全件 PASS。`test_golden` は20件 PASS、17件 XFAIL

- [ ] **Step 5: Commit**

```bash
git add src/pickset tests
git commit -m "到達なしの集約サブセグメントを描画する

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 11: 集合式と CTE の重複排除

**Files:**
- Modify: `src/pickset/renderer.py`, `tests/test_golden.py`（`PENDING` から G8〜G11 を消す）
- Test: `tests/test_renderer.py`

**Interfaces:**
- Consumes: Task 9・10 の `render_sql`
- Produces: `_render_node` の `case SetOperationNode()` の実装。演算子の違いは `op` の値だけで扱う

規則（`sql-generation.md`「2. 3層構造」「9. 集合式」）。

- CTE は子を先に定義する（後順）。同じ名前の CTE は最初の1回だけ定義する
- 内部ノードの CTE は `SELECT <pk> FROM <子1> <演算子> SELECT <pk> FROM <子2> ...` を左結合で連ねる。`UNION` は `exp.union(..., distinct=True)`
- 子の並び順は書かれた順のまま。可換な演算子でも並べ替えない

- [ ] **Step 1: 重複排除のテストを書く**

```python
# tests/test_renderer.py に追加
def test_duplicate_subsegment_is_defined_once():
    g1 = {"kind": "attribute_subsegment", "where": _p("AGE_GROUP", "eq", "40代")}
    gold = {"kind": "attribute_subsegment", "where": _p("MEMBERSHIP_TIER", "eq", "GOLD")}
    sql = compile_segment(load_test_model(), segment({"kind": "union", "nodes": [
        {"kind": "intersect", "nodes": [g1, gold]}, {"kind": "except", "nodes": [g1, gold]}]}))
    assert sql.count('"s_attr_39abe67f" AS (') == 1
    assert sql.count('FROM "s_attr_39abe67f"') == 2
```

- [ ] **Step 2: テストが失敗することを確かめる**

Run: `uv run pytest tests/test_renderer.py::test_duplicate_subsegment_is_defined_once -v`
Expected: FAIL（`NotImplementedError`）

- [ ] **Step 3: 集合式の `case` を実装し、`PENDING` から担当分を消す**

- [ ] **Step 4: テストが通ることを確かめる**

Run: `uv run pytest -v && uv run ty check src && uv run ruff check --fix`
Expected: `test_golden` は24件 PASS、13件 XFAIL。他は全件 PASS

- [ ] **Step 5: Commit**

```bash
git add src/pickset tests
git commit -m "集合式とCTEの重複排除を描画する

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 12: 一側への到達・多段キー解決・時点解決・メトリック式の到達

**Files:**
- Modify: `src/pickset/planner.py`, `src/pickset/renderer.py`, `tests/test_golden.py`（`PENDING` から G26・G29〜G31・G33・G34 を消す）
- Test: `tests/test_renderer.py`

**Interfaces:**
- Consumes: `chain_alias`（Task 5）、`FieldReference.path`（Task 7）、`FromScope`（Task 8）
- Produces:
  - `planner` がサブセグメント直下の `FromScope` を組み立てる。一側へのホップの登録順は、キー解決の経路（最後のホップを除く）→ 述語の参照（宣言順。`place_exists_boundaries` の2つ目の戻り値）→ メトリック式の参照
  - `renderer` の内部の `ScopeAliases`。1つの `FromScope` の別名を引く。`alias_for(to_one_hops: tuple[Hop, ...]) -> str` は、一側へのホップの並びを先頭から辿り、最後に着いたデータセットの別名を返す。空なら起点の別名を返す。`joins() -> list[exp.Join]` は `FromScope.to_one_hops` の順の `LEFT JOIN` を返す

規則（`sql-generation.md`「5. 集約サブセグメント」の多段キー解決、「6. 到達グラフとJOIN導出」の「一側へのホップ」と時点解決）。

- 一側へのホップは `LEFT JOIN <source> AS <chain_alias> ON <on の全条件を AND>` で描く。別名の種は前のホップの別名
- 到達先データセット1つにつき JOIN は1本にし、キー解決・述語・メトリック式で共有する
- JOIN の並び順は `FromScope.to_one_hops` の順である。G30 / G31 / G33 / G34 がこの順である
- `GROUP BY` とキー列は、キー解決の最後のホップの出発側の別名に置く
- 起点自身を修飾した参照（`dim_members.AGE_GROUP`）は起点の列として扱い、JOIN しない
- 集約から population への到達（G31）は、`p` を使わず、別名を付けた JOIN を足す

- [ ] **Step 1: JOIN の並び順のテストを書く**

```python
# tests/test_renderer.py に追加
def test_join_order_is_key_path_then_where_then_metric():
    sql = compile_segment(load_test_model(), segment({
        "kind": "aggregate_subsegment", "dataset": "fact_rental_lines",
        "where": _p("dim_titles.CATEGORY", "eq", "DVD"),
        "having": {"kind": "metric", "name": "rental_line_price_total", "op": "gte", "value": 1}}))
    i_key = sql.index('"warehouse"."fact_rental_progress" AS')
    i_where = sql.index('"warehouse"."dim_titles" AS')
    i_metric = sql.index('"warehouse"."dim_titles_history" AS')
    assert i_key < i_where < i_metric
```

- [ ] **Step 2: テストが失敗することを確かめる**

Run: `uv run pytest tests/test_renderer.py::test_join_order_is_key_path_then_where_then_metric -v`
Expected: FAIL

- [ ] **Step 3: `FromScope` の組み立てと一側への JOIN の描画を実装し、`PENDING` から担当分を消す**

- [ ] **Step 4: テストが通ることを確かめる**

Run: `uv run pytest -v && uv run ty check src && uv run ruff check --fix`
Expected: `test_golden` は30件 PASS、7件 XFAIL。他は全件 PASS

- [ ] **Step 5: Commit**

```bash
git add src/pickset tests
git commit -m "一側への到達と多段キー解決、時点解決を描画する

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 13: 多側への到達と EXISTS

**Files:**
- Modify: `src/pickset/renderer.py`, `tests/test_golden.py`（`PENDING` から G27・G28・G35・G36 を消す）
- Test: `tests/test_renderer.py`

**Interfaces:**
- Consumes: `ExistsNode`（Task 8）、`ScopeAliases`（Task 12）
- Produces: `ExistsNode` の描画。多側への到達のコードパスは `exp.Exists` だけを返す（`why-this-structure.md`「重複なし集合をどう守るか」）

規則（`sql-generation.md`「6. 到達グラフとJOIN導出」）。

- `ExistsNode` は `EXISTS (SELECT 1 FROM <source> AS <chain_alias> [一側への JOIN] WHERE <相関条件> AND <本体>)` で描く。別名の種は外側の `FromScope` の起点の別名
- EXISTS ごとに、`ExistsNode.scope` から新しい `ScopeAliases` を作る。EXISTS の中の別名は、この `ScopeAliases` で引く
- 原子が参照するデータセットの別名は、そのデータセットへの経路の多側へのホップの数で引く先が決まる。多側へのホップが `n` 本なら、`n` 段目に入れ子になった EXISTS の `ScopeAliases` で引く。`n` が0なら、サブセグメント直下の `ScopeAliases` で引く
- EXISTS の外側のデータセットの列は、外側の `ScopeAliases` の別名で参照する
- 相関条件と本体の結合は Task 9 の `and` の規則に従う。本体が `or` なら括弧で包む

- [ ] **Step 1: 外側の列を参照する原子のテストを書く**

`sql-generation.md` の「述語が2つのデータセットを名指しする場合の制約」の例（`AMOUNT < dim_products.PRICE`）を本 model に置き換えたもの。

```python
# tests/test_renderer.py に追加
def test_atom_mixing_base_and_to_many_goes_inside_exists():
    sql = normalize(compile_segment(load_test_model(), segment({
        "kind": "aggregate_subsegment", "dataset": "fact_rental_progress",
        "where": {"kind": "predicate", "field": "RENTAL_DATE", "op": "lt",
                  "value": {"kind": "field", "name": "dim_titles_history.VALID_TO"}},
        "having": {"kind": "metric", "name": "rental_count", "op": "gte", "value": 1}})))
    inner = sql.split("EXISTS(")[1]
    assert '_main"."rental_date" < "dim_titles_history_' in inner
    assert 'LEFT JOIN "warehouse"."dim_titles_history"' in inner
```

- [ ] **Step 2: テストが失敗することを確かめる**

Run: `uv run pytest tests/test_renderer.py::test_atom_mixing_base_and_to_many_goes_inside_exists -v`
Expected: FAIL

- [ ] **Step 3: `ExistsNode` の描画を実装し、`PENDING` から担当分を消す**

- [ ] **Step 4: テストが通ることを確かめる**

Run: `uv run pytest -v && uv run ty check src && uv run ruff check --fix`
Expected: `test_golden` は34件 PASS、3件 XFAIL。他は全件 PASS

- [ ] **Step 5: Commit**

```bash
git add src/pickset tests
git commit -m "多側への到達をEXISTSの半結合で描画する

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 14: エスケープハッチの描画

構文の検査は Task 6 で済んでいる。このタスクは描画だけを行う。

**Files:**
- Modify: `src/pickset/planner.py`, `src/pickset/renderer.py`, `src/pickset/sql_expressions.py`, `tests/test_golden.py`（`PENDING` を空にする）
- Test: `tests/test_renderer.py`

**Interfaces:**
- Consumes: `EscapeHatchAtom`（Task 8）、`replace_tags`（Task 6）、`flag_column_name`（Task 5）
- Produces:
  - 述語と having のエスケープハッチの描画
  - `sql_expressions.parse_condition(expression: str) -> exp.Expression`。`parse_one(expression, into=exp.Condition, dialect=DIALECT)`

規則（`sql-generation.md`「10. エスケープハッチの挿入位置」）。

- タグを `"<別名>"."<物理列名>"` に置き換えてから `parse_condition` でパースする
- 述語のエスケープハッチは1つの原子として扱う。`negated` なら `NOT (...)` で包む
- having のエスケープハッチは、事前集約の中で `(<式>) AS <flag列名>` を選択する。外側の判定は `a_<h>.<flag列名>`。`default_value` があれば `COALESCE(a_<h>.<flag列名>, TRUE|FALSE)`
- タグの外側の文字列は書き換えない

- [ ] **Step 1: テストを書く**

```python
# tests/test_renderer.py に追加
def test_escape_hatch_text_outside_tags_is_kept():
    assert "CURRENT_DATE - 90" in _attr_sql({"kind": "sql", "expression": "{{ LAST_LOGIN_AT }} >= CURRENT_DATE - 90"})

def test_having_sql_without_tags_uses_flag():
    sql = compile_segment(load_test_model(), segment({
        "kind": "aggregate_subsegment", "dataset": "fact_rental_progress",
        "having": {"kind": "sql", "expression": "COUNT(*) >= 3"}}))
    assert 'AS "flag"' in sql
```

- [ ] **Step 2: テストが失敗することを確かめる**

Run: `uv run pytest tests/test_renderer.py -v -k "escape or flag"`
Expected: FAIL

- [ ] **Step 3: エスケープハッチの描画を実装し、`PENDING` を空にする**

- [ ] **Step 4: テストが通ることを確かめる**

Run: `uv run pytest -v && uv run ty check src && uv run ruff check --fix`
Expected: `test_golden` は37件すべて PASS。XFAIL は0件。他も全件 PASS

- [ ] **Step 5: Commit**

```bash
git add src/pickset tests
git commit -m "述語とhavingのエスケープハッチを描画する

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 15: アプリケーション層・CLI・DuckDB での実行確認

**Files:**
- Modify: `src/pickset/usecases.py`, `src/pickset/cli.py`
- Test: `tests/test_cli.py`, `tests/test_duckdb.py`

**Interfaces:**
- Consumes: `compile_segment`（Task 9）、`load_yaml_file`（Task 2）
- Produces:
  - `usecases.compile_files(model_path: str | Path, segment_path: str | Path) -> str`。2つのファイルを `load_yaml_file` で読み、`compile_segment` を呼ぶ
  - `cli.main(argv: list[str] | None = None) -> int`。argparse のサブコマンドで組む。使い方は `pickset compile --model <path> --segment <path>` と `pickset --version`

| 結果 | 標準出力 | 標準エラー | 終了コード |
| --- | --- | --- | --- |
| 成功 | SQL 文字列と改行 | なし | 0 |
| `ValidationError` | なし | `str(e)`（例: `segment-spec 検査6: set_expression.where.field`） | 1 |
| `EscapeHatchSyntaxError` | なし | `str(e)` | 1 |
| `InputFileError` | なし | `str(e)` | 1 |
| 想定外の例外 | なし | Python の traceback。`cli.py` は捕まえない | 1 |
| 引数の誤り | なし | argparse の使い方 | 2 |
| `--version` | `pickset 0.1.0 (sqlglot 30.19.0)` | なし | 0 |

`cli.py` は sqlglot を import しない（import-linter の契約）。sqlglot のバージョンは `importlib.metadata.version("sqlglot")` で取る。ログのハンドラーは `cli.py` だけが設定する。標準出力は `sys.stdout.reconfigure(encoding="utf-8")` で UTF-8 にする。

- [ ] **Step 1: テストを書く**

```python
# tests/test_cli.py
import pytest
from conftest import FIXTURES, GOLDEN_DIR
from pickset.cli import main

MODEL = str(FIXTURES / "semantic_model.yaml")

def test_success_prints_sql(capsys):
    assert main(["compile", "--model", MODEL, "--segment", str(GOLDEN_DIR / "G1.yaml")]) == 0
    assert capsys.readouterr().out.startswith("WITH")

def test_validation_error_exit_1_with_path(tmp_path, capsys):
    seg = tmp_path / "s.yaml"
    seg.write_text((GOLDEN_DIR / "G1.yaml").read_text(encoding="utf-8").replace("AGE_GROUP", "AGE_GROUPS"), encoding="utf-8")
    assert main(["compile", "--model", MODEL, "--segment", str(seg)]) == 1
    err = capsys.readouterr().err
    assert "segment-spec 検査6: set_expression.where.field" in err
    assert "候補: AGE_GROUP" in err

def test_missing_file_exit_1(tmp_path, capsys):
    assert main(["compile", "--model", str(tmp_path / "none.yaml"), "--segment", str(GOLDEN_DIR / "G1.yaml")]) == 1
    assert "none.yaml" in capsys.readouterr().err

def test_bad_arguments_exit_2():
    with pytest.raises(SystemExit) as e:
        main(["compile", "--model", MODEL])
    assert e.value.code == 2

def test_version(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--version"])
    assert e.value.code == 0
    assert capsys.readouterr().out.strip() == "pickset 0.1.0 (sqlglot 30.19.0)"
```

```python
# tests/test_duckdb.py
import duckdb
import pytest
from conftest import FIXTURES, golden_ids, load_golden, load_test_model
from pickset import compile_segment

@pytest.fixture(scope="module")
def connection():
    c = duckdb.connect(":memory:")
    c.execute((FIXTURES / "duckdb/schema.sql").read_text(encoding="utf-8"))
    c.execute((FIXTURES / "duckdb/data-common.sql").read_text(encoding="utf-8"))
    return c

@pytest.mark.parametrize("gid", golden_ids())
def test_generated_sql_runs(connection, gid):
    sql = compile_segment(load_test_model(), load_golden(gid))
    rows = connection.execute(sql).fetchall()
    assert len(rows) == len(set(rows))  # population_key の重複なし集合
```

- [ ] **Step 2: テストが失敗することを確かめる**

Run: `uv run pytest tests/test_cli.py tests/test_duckdb.py -v`
Expected: `test_cli.py` は FAIL（`main` が無い）。`test_duckdb.py` は PASS

- [ ] **Step 3: `usecases.py` と `cli.py` を実装する**

- [ ] **Step 4: 全テストと CLI を実際に動かす**

Run: `uv run pytest -v && uv run ty check src && uv run ruff check --fix && uv run pickset compile --model tests/fixtures/semantic_model.yaml --segment tests/golden/G8.yaml && uv run pickset --version`
Expected: 全件 PASS。続いて `WITH` から始まる G8 の SQL が標準出力に出て、最後に `pickset 0.1.0 (sqlglot 30.19.0)` が出る

- [ ] **Step 5: Commit**

```bash
git add src/pickset tests/test_cli.py tests/test_duckdb.py
git commit -m "アプリケーション層とCLI、DuckDBでの実行確認を追加する

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```
