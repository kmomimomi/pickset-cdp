# テストの構成

**Version:** 0.0.1

pickset のテストが何を確かめ、入力をどこに置き、どのコマンドで流すかを示す。テストを足すときに引く。変更の後に、どのテストがどの性質を守っているかを確かめるときにも使う。

この構成を選んだ理由は [`why-this-test-structure.md`](./why-this-test-structure.md) を参照。テストケースの一覧（入力と、落ちる検査番号）は [`test-cases.md`](../test-plan/test-cases.md) を、コードの構成は [`code-structure.md`](./code-structure.md) を参照。

この文書の「検査」は、仕様が番号を振った入力の検査（semantic model の検査1〜13、セグメント仕様の検査1〜18）を指す。ty と ruff による確かめは「型検査」「lint」と呼ぶ。

## Table of Contents

- [全体像](#全体像)
  - [合格の条件](#合格の条件)
  - [実行環境](#実行環境)
  - [テストの種類](#テストの種類)
  - [テストが入る位置](#テストが入る位置)
  - [品質の目標とテスト](#品質の目標とテスト)
- [種類ごとの中身](#種類ごとの中身)
  - [golden](#golden)
  - [Negative](#negative)
  - [実行](#実行)
  - [部品](#部品)
  - [ガイドの例](#ガイドの例)
  - [CLI](#cli)
  - [依存の向き](#依存の向き)
  - [型検査と lint](#型検査と-lint)
- [テストの入力](#テストの入力)
- [ケースの足し方](#ケースの足し方)
  - [golden を足す](#golden-を足す)
  - [Negative を足す](#negative-を足す)
- [変更したときに確かめること](#変更したときに確かめること)
- [確かめていないこと](#確かめていないこと)
- [前提](#前提)

---

## 全体像

### 合格の条件

変更を終えたら、次の4つのコマンドがすべて成功することを確かめる。CI（`.github/workflows/ci.yml`）も、push と pull request のたびに同じ4つを流す。CI は `uv sync --locked` で依存を入れ、Python 3.12 を使う。

| コマンド | 確かめること |
| --- | --- |
| `uv run pytest` | テスト482件。import-linter の契約も、この中で確かめる |
| `uv run ty check` | リポジトリの Python ファイルの型検査。`match` 文の分岐の漏れも見つける |
| `uv run lint-imports` | import-linter の9つの契約 |
| `uv run ruff check` | リポジトリの Python ファイルすべての lint。`src/` と `tests/` のほかに、`.claude/hooks/` のスクリプトも含む |

`uv run pytest` は全件で約17秒かかる。変更した箇所に関わるテストだけを選ばず、毎回全件を流す。

### 実行環境

| 項目 | 中身 |
| --- | --- |
| Python | 3.12 以上（`pyproject.toml` の `requires-python`） |
| 依存の入れ方 | `uv sync`。開発用の依存（pytest・DuckDB・ty・ruff・import-linter）も入る |
| バージョンの固定 | sqlglot は `30.19.0`、ty は `0.0.90`。DuckDB は固定しない |
| コマンドの起動 | `uv run` を付ける。`test_architecture.py` は `lint-imports` を `PATH` から起動するので、仮想環境の外で pytest を流すと失敗する |

### テストの種類

テストは9種類に分かれる。件数は `uv run pytest --co -q` で数えたテストの数である。パラメーター化したテストは、入力ごとに1件と数える。

| 種類 | ファイル | 件数 | 判定 |
| --- | --- | --- | --- |
| golden | `test_golden.py` | 43 | 出力を正規化した SQL が、期待 SQL と一致する |
| Negative | `test_semantic_model_parser.py`・`test_segment_spec_parser.py`・`test_resolver.py` の `test_negative` | 75 | 期待した文書と検査番号の `ValidationError` が出る |
| 実行 | `test_duckdb.py` | 48 | 出力の SQL が DuckDB で実行できる。golden は結果に重複行が無いことも確かめる |
| 同じ集合 | `test_same_set.py` | 189 | 2通りの書き方の実行結果が、仕様の条件どおりに一致するか、決まった差になる |
| 部品 | 上の3ファイルの残りと、`test_yaml_loader.py`・`test_reach_graph.py`・`test_identifiers.py`・`test_exists_boundaries.py`・`test_renderer.py` | 94 | 1つの段階の入力と出力を確かめる |
| ガイドの例 | `test_guide_examples.py` | 25 | `docs/guide/` の例が compile と実行を通り、本文の結果やエラー文と一致する |
| CLI | `test_cli.py` | 7 | 終了コードと、標準出力・標準エラーの中身 |
| 依存の向き | `test_architecture.py` | 1 | import-linter の9つの契約を満たす |
| 型検査と lint | ― | ― | ty と ruff が成功する |

golden の43件は、42件の入力と、件数を固定する1件である。Negative の75件の内訳は、semantic model 単体が31件、Stage 1 が23件、Stage 2 が21件である。実行の48件は、golden の入力が42件、エスケープハッチが6件である。

### テストが入る位置

各テストは、処理の流れのどこかの関数を入口にする。図の実線は処理の流れ、点線はテストが呼ぶ関数である。

```mermaid
flowchart LR
  file[YAML ファイル] --> load[load_yaml_file]
  load --> psm[parse_semantic_model]
  load --> pss[parse_segment]
  psm --> res[resolve_segment]
  pss --> res
  res --> plan[plan_segment]
  plan --> ren[render_sql]
  ren --> sql[SQL 文字列]
  sql --> db[(DuckDB)]

  t_cli[CLI] -.-> cmd[cli.cli]
  cmd -.-> load
  t_yaml[部品: test_yaml_loader] -.-> load
  t_neg_sm[Negative: semantic model 単体] -.-> psm
  t_neg_s1[Negative: Stage 1] -.-> pss
  t_neg_s2[Negative: Stage 2] -.-> res
  t_exists[部品: test_exists_boundaries] -.-> peb[place_exists_boundaries]
  peb --- plan
  t_golden[golden・部品: test_renderer] -.-> cs[tasks.compile]
  cs --- psm
  cs --- ren
  t_db[実行] -.-> db
  t_guide[ガイドの例] -.-> cs
  t_guide -.-> db
```

`tasks.compile` は、`parse_semantic_model` から `render_sql` までを順に呼ぶ関数である。`place_exists_boundaries` は、`plan_segment` が内部で呼ぶ。

図に無い部品のテストが2つある。`test_reach_graph.py` は、`parse_semantic_model` で作った値から `ReachGraph` を作る。`test_identifiers.py` は、`identifiers` の関数を直接呼ぶ。

### 品質の目標とテスト

[`why-this-structure.md`](./why-this-structure.md) の「判断の拠り所」が定める3つの目標を、どのテストが確かめるかを示す。

| 目標 | 確かめるテスト | 確かめていないこと |
| --- | --- | --- |
| 正しさ | golden 42件、Negative 75件、実行48件、同じ集合189件、ガイドの例25件 | golden の出力の SQL を実行した結果が、期待した配信対象と一致すること。自動のテストは無い。手で確かめた記録は一部のケースだけである（[前提](#前提)を参照） |
| 再現性 | `test_identifiers.py` が、golden の入力から作った識別子を具体的な値で固定する | 同じ入力から同じバイト列の SQL が出ること。golden は正規化してから比べるので、大小文字・引用符・空白の違いを見落とす |
| エラーの分かりやすさ | エラーの位置（`path`）を確かめる部品のテスト（`test_error_has_path` など）、候補の有無を確かめる `test_resolver.py` の2件、標準エラーを確かめる CLI の4件、ガイドに載せたエラー文を全文で比べるテスト | ガイドに無いエラーの文言。位置と候補を確かめるのは、代表の入力だけである |

---

## 種類ごとの中身

### golden

`tests/golden/` の42件の入力について、出力の SQL を期待 SQL と比べる。入力は `<ID>.yaml`、期待 SQL は `<ID>.sql` に置く。semantic model は、すべてのケースで `tests/fixtures/semantic_model.yaml` を使う。

比べる前に、出力の SQL を `conftest.normalize` で正規化する。期待 SQL のファイルは、正規化した後の形で置く。

1. 出力から `"` を取り除く
2. `sqlglot.parse_one(sql, dialect="")` でパースする
3. `qualify(expression, dialect="", validate_qualify_columns=False, quote_identifiers=True)` にかける
4. `.sql(dialect="", pretty=True, comments=False, normalize_functions="upper")` で文字列に戻す

1で `"` を取り除くのは、出力の識別子が、大小文字を残したまま引用符で囲まれているからである。`qualify` は、引用符付きの識別子を小文字にしない。

正規化で吸収する差分と、吸収しない差分は次のとおりである。

| 吸収する | 吸収しない |
| --- | --- |
| 識別子の大小文字と引用符 | 比較の左右の入れ替え（`x = 1` と `1 = x`） |
| `AS` の有無 | `AND` / `OR` の項の順序 |
| `INTERVAL` の表記 | 余分な括弧 |
| 字下げと改行 | CTE 名と内部の別名 |

`test_all_golden_files_are_listed` は、golden が42件あることを固定する。ファイルを消したときに、テストが黙って減るのを防ぐ。

`test_golden.py` の `PENDING` は、まだ実装していない golden の ID を入れる集合である。`PENDING` に入れた ID のテストは、`xfail(strict=True)` になる。通るようになったのに `PENDING` に残っていると、テストが失敗する。今は空である。

### Negative

[`test-cases.md`](../test-plan/test-cases.md) の「4. Negative cases」の各行を、テストのデータとして書いたものである。1件ずつ、入力が期待した文書の期待した検査番号で落ちることを確かめる。

| 対象 | ファイル | 呼ぶ関数 | 入力の作り方 |
| --- | --- | --- | --- |
| semantic model 単体 | `test_semantic_model_parser.py` | `parse_semantic_model` | テスト用 semantic model を読み、1か所だけ書き換える |
| Stage 1 | `test_segment_spec_parser.py` | `parse_segment` | 小さなセグメント仕様の dict を組み立てる |
| Stage 2 | `test_resolver.py` | `parse_segment` の後に `resolve_segment` | 同上 |

判定するのは、`ValidationError` の `doc`（`"semantic-model"` か `"segment-spec"`）と `check`（検査番号）の2つである。エラーの文言は比べない。

テストの ID は、`test-cases.md` の ID に小文字の接尾辞を付けて分ける。たとえば `test-cases.md` の `N29` の1行は、テストでは `N29`・`N29p`・`N29t` など8件になる。

`test-cases.md` の表と `CASES` が対応していることは、テストでは確かめない。今は次の食い違いがある。

- `C18`（検査18）と `N9hv`（having の値に field を書く入力）は、`CASES` にだけある
- `test-cases.md` の「5. 空けたままにするセル」の2行が、今の実装と合わない（[`why-this-test-structure.md`](./why-this-test-structure.md) の「決めていないこと」を参照）

各ファイルには、Negative と逆向きの確かめもある。`test_test_model_passes` はテスト用 semantic model が検査を通ることを、`test_golden_inputs_pass` は golden の42件の入力が検査を通ることを確かめる。

### 実行

golden の42件の入力から作った SQL を、DuckDB のメモリー上のデータベースで実行する。テーブルとデータは、`tests/fixtures/duckdb/schema.sql` と `data-common.sql` から作る。

golden の入力の判定は2つある。1つ目は、実行がエラー無く終わることである。2つ目は、結果の行に重複が無いことである。

仕様は、どのノードも `population_key` の重複なし集合を表すと定めている。重複行が無いことの判定は、この性質を最終の出力についてだけ確かめる。

結果の行が、期待した配信対象と一致するかは比べない。

エスケープハッチの6件は、タグの外に列の物理名を書くと実行でき、field の `name` を書くと実行時に失敗することを確かめる。

`data-common.sql` の日付の多くは、`CURRENT_DATE` からの相対で作る。golden の期待 SQL のうち13件も `CURRENT_DATE` を含む。そのため、結果の行は実行した日によって変わりうる。

### 同じ集合

`test_same_set.py` は、集約の `where` から一側へ辿る書き方と、`intersect` で分ける書き方の SQL を DuckDB で実行し、結果を比べる。`having` が0行のキーで真にならなければ、2つは同じ集合になる。真になる場合は、差が仕様の定める会員と一致する。semantic model は `tests/fixtures/same_set/semantic_model.yaml` を使い、データは乱数の種を固定して作る。

### 部品

1つの段階の関数を呼び、その入力と出力を確かめる。

| ファイル | 呼ぶ関数 | 主に確かめること |
| --- | --- | --- |
| `test_yaml_loader.py` | `load_yaml_text`・`load_yaml_file` | YAML 1.2 の読み方（`on` と `no` は文字列、日付は `datetime.date`）、`InputFileError`、UTF-8 |
| `test_reach_graph.py` | `ReachGraph` | 経路と各ホップの向き、経路の形の規則、物理テーブル名 |
| `test_semantic_model_parser.py` | `parse_semantic_model` | エラーの位置、Ossie 由来のフィールドを無視すること |
| `test_segment_spec_parser.py` | `parse_segment` | エラーの位置、エスケープハッチの構文エラー、型付きの値 |
| `test_resolver.py` | `resolve_segment` | エラーの位置と候補、キー解決の経路、検査7・12の追加分 |
| `test_identifiers.py` | `identifiers` の関数 | CTE 名・別名・列名を、golden の入力から作った具体的な値で固定する |
| `test_exists_boundaries.py` | `place_exists_boundaries` | EXISTS 境界の位置と入れ子 |
| `test_renderer.py` | `tasks.compile` | 描画の個別の規則（引用符、括弧、`CAST`、JOIN の順、CTE を1回だけ定義すること） |

`test_renderer.py` は、出力の SQL に特定の文字列が含まれるかで判定する。正規化はしない。

### ガイドの例

`test_guide_examples.py` は、`docs/guide/` の4本の Markdown から YAML、データ、結果の表、エラー文を直接読む。例を compile して DuckDB で実行し、本文の記述と比べる。YAML ブロックの数は `YAML_BLOCK_COUNTS` で固定する。

### CLI

Click の `CliRunner` で `cli.cli` を呼び、終了コードと出力を確かめる。

| テスト | 確かめること |
| --- | --- |
| `test_success_prints_sql` | 成功すると終了コード0で、SQL を標準出力に書く |
| `test_validation_error_exit_1_with_path` | 検査で落ちると終了コード1で、標準エラーに検査番号・位置・候補を書く |
| `test_unhashable_declaration_exit_1_without_traceback` | ハッシュできない宣言は終了コード1で、標準エラーに検査番号と位置を書く |
| `test_missing_file_exit_1` | ファイルが無いと終了コード1で、標準エラーにファイル名を書く |
| `test_bad_arguments_exit_2` | 引数が足りないと、Click が終了コード2で終わる |
| `test_main_attaches_handler_to_pickset_only` | `cli.main` が `pickset` のロガーにだけハンドラーを付け、`sqlglot` とルートロガーのハンドラーを変えない。終了コードは0 |

### 依存の向き

`test_architecture.py` は、`lint-imports` をサブプロセスで動かし、終了コードが0であることを確かめる。契約は `pyproject.toml` の `[tool.importlinter]` に9つある。契約の中身は [`code-structure.md`](./code-structure.md) の「依存の向き」を参照。

### 型検査と lint

型検査の合格条件は、範囲を指定しない `uv run ty check` の指摘が0件であることである。

ruff の規則は `E`・`F`・`I` で、1行は120字までである。`tests/` では `E501`（行の長さ）・`E701`・`E702`（1行に複数の文）を外している。

---

## テストの入力

テストの入力と期待値は `tests/` に置く。例外は `test_guide_examples.py` で、`docs/guide/` の Markdown を読む。`test-cases.md` からは、`tests/` のファイルをリンクで指す。

```text
tests/
├── conftest.py                  共通の読み込みと正規化
├── golden/
│   ├── G<n>.yaml                golden の入力（42件）
│   └── G<n>.sql                 正規化した期待 SQL
└── fixtures/
    ├── semantic_model.yaml      主なテストが使う semantic model
    ├── same_set/
    │   └── semantic_model.yaml  同じ集合とエスケープハッチの semantic model
    └── duckdb/
        ├── schema.sql           テーブルの定義
        └── data-common.sql      全ケースが共有するデータ
```

golden の ID は、`G1`〜`G40` から `G5` と `G37` を除いた38件と、`G15b`・`G18b`・`G19b`・`G19c` の4件である。`G5` は `G11` に含まれるので、ファイルを持たない。

`conftest.py` の関数は次のとおりである。

| 名前 | 中身 |
| --- | --- |
| `load_test_model()` | テスト用 semantic model を dict で返す。呼ぶたびに新しく読むので、書き換えてもほかのテストに影響しない |
| `golden_ids()` | golden の ID を、文字数の順、同じ文字数なら文字列の順で返す。`G1`〜`G9`、`G10`〜`G40`、`G15b`・`G18b`・`G19b`・`G19c` の順になる |
| `load_golden(gid)` | golden の入力を dict で返す |
| `normalize(sql)` | golden の比較に使う正規化 |
| `segment(set_expression, population)` | 集合式を包んで、セグメント仕様の dict を作る |
| `golden_docs`（フィクスチャー） | golden の42件の入力のリスト |

---

## ケースの足し方

### golden を足す

1. `test-cases.md` の「3. Golden cases」の表に行を足す。ID、観点の軸、概要を書く
2. 入力を `tests/golden/<ID>.yaml` に書く
3. 期待 SQL を、仕様の規則から手で書く。実装の出力をそのまま期待 SQL にしない
4. 期待 SQL を DuckDB のフィクスチャーで実行し、意図した `population_key` が選ばれることを確かめる。データが足りなければ `data-common.sql` に足す

   ```bash
   uv run python -c '
   import sys, duckdb
   c = duckdb.connect()
   for f in ["tests/fixtures/duckdb/schema.sql", "tests/fixtures/duckdb/data-common.sql"]:
       c.execute(open(f, encoding="utf-8").read())
   print(c.execute(open(sys.argv[1], encoding="utf-8").read()).fetchall())
   ' 期待SQLのファイル
   ```

5. 期待 SQL を正規化して、`tests/golden/<ID>.sql` に置く

   ```bash
   PYTHONPATH=tests uv run python -c 'import sys; from conftest import normalize; print(normalize(sys.stdin.read()))' < 期待SQLのファイル > tests/golden/<ID>.sql
   ```

6. `test_all_golden_files_are_listed` の件数を1つ上げる
7. まだ実装していなければ、ID を `PENDING` に入れる。実装して通ったら消す
8. この文書の件数（42件、43件、48件、482件）を直す

`test_duckdb.py` は golden のファイルを数えて流すので、足した golden も実行のテストに入る。

### Negative を足す

1. `test-cases.md` の「4. Negative cases」の表に行を足す。ID、検査、概要を書く
2. 対象のファイルの `CASES` に、`(ID, 入力, 検査番号)` を足す
   - semantic model 単体なら、入力はテスト用 semantic model を1か所だけ書き換える関数にする。`_ds`・`_rel`・`_met` で、書き換える要素を名前で引く
   - Stage 1 と Stage 2 なら、入力は `segment` で包んだ dict にする。述語は `_p`、属性サブセグメントは `_attr` で組み立てる。集約サブセグメントは、`test_resolver.py` では `_agg`、`test_segment_spec_parser.py` では `_agg_sql_having` で組み立てる
3. 同じ行の別の入力を足すときは、ID に小文字の接尾辞を付ける
4. この文書の件数（75件、482件）を直す

---

## 変更したときに確かめること

| 変更 | 影響を受けるテスト | 追加ですること |
| --- | --- | --- |
| sqlglot のバージョンを上げる | golden 全件、`test_renderer.py` | `test-cases.md` 冒頭の注記どおり、`qualify` の出力の形が変わっていないか確かめる。期待 SQL を作り直すときは、差分を1件ずつ読む |
| 検査を足す、検査番号を変える | Negative | `test-cases.md` の表と `CASES` を同じ変更で直す |
| op を足す | golden、`test_renderer.py`、Negative（検査3・11） | golden を1件以上足す |
| テスト用 semantic model の関係を変える | golden、`test_identifiers.py` | 一側への JOIN の別名が変わるので、golden の期待 SQL を作り直す |
| テスト用 semantic model のデータセットや列の名前を変える | すべて | golden の入力と期待 SQL、`CASES` を直す |
| ty のバージョンを上げる | 型検査 | 新しく出た指摘が誤検出か確かめる |
| `docs/guide/` の例を変える | ガイドの例 | YAML ブロックの数が変わるなら `YAML_BLOCK_COUNTS` を直す |
| dialect を足す | golden | golden は ANSI だけを比べる。dialect ごとの期待 SQL の置き方は決めていない |

一側への JOIN の別名は、1つ前の別名、関係の `on`、到達先の物理テーブル名から作る。サブセグメントの CTE 名は、セグメント仕様の宣言だけから作る。

---

## 確かめていないこと

仕様が検査しないと定めたことは、`test-cases.md` の「5. 空けたままにするセル」に書く。この節には、確かめるべきなのにテストが無いことを書く。

| 確かめていないこと | 起きうること |
| --- | --- |
| 出力の SQL を実行した結果が、期待した配信対象と一致すること | 描画の規則を変えて期待 SQL を作り直すと、誤った SQL を期待 SQL にしても気づかない |
| 同じ入力から、同じバイト列の SQL が出ること | 大小文字や引用符だけが揺れても、golden は通る |
| `test-cases.md` の表と、`CASES` や golden のファイルが対応していること | 表とテストの片方だけを直しても気づかない |
| EXISTS 境界の4つの規則を、1つずつ確かめること | `test_exists_boundaries.py` の9件と golden に無い組み合わせで、境界が誤った位置に置かれても気づかない |
| 否定を原子の `negated` に移す変換（NNF）を、直接確かめること | 同上 |
| `EscapeHatchSyntaxError` で、CLI が終了コード1を返すこと | 終了コードが変わっても気づかない |
| 想定外の例外のとき、CLI がスタックトレースを出して終了コード1で終わること | `cli.cli` は `PicksetError` だけを捕まえ、ほかの例外は Python が終了コード1で終える。この動きが変わっても気づかない |
| 形の崩れた semantic model（必須キーの欠け、型の違い、`on` の不正な op） | 検査のエラーではなく、Python の例外がそのまま出る。どの検査番号で落とすかは未定である |
| `UPDATE` や `DELETE` の文をメトリック式に書くこと | 検査12を通り、実行できない SQL を返す |
| `Float` と `Decimal` のメトリックの `default_value` に、NaN や無限大を書くこと | 今は検査13で落ちる。テストが無いので、変更で落ちなくなっても気づかない |
| 大きな浮動小数の値（`1e+20` など） | 指数の表記で描画され、データベースによっては受け付けない |
| 述語式の深い入れ子（数千段） | `RecursionError` がそのまま出る |
| 代表の入力に無い検査で、エラーの位置が正しいこと | 位置は検査ごとに組み立てるので、1つの検査で誤った位置を出しても気づかない |
| 検査7と検査10の一部で、候補を出さないこと | 的外れな候補が出ても気づかない |
| ガイドに載せていないエラーの文言 | 文言が変わっても気づかない |

---

## 前提

この文書が根拠に使った主張と、その保証の強度。

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| テストは482件で、全件が約17秒で終わる | 2026-12-28 に `uv run pytest` で数えた | **未検査。** テストを足せば変わる |
| golden の期待 SQL の一部は、作ったときに DuckDB で実行し、選ばれた行を手で確かめた | [T19](../wayfinder/tickets/T19-fill-expected-sql.md) の「検算」。確かめたのは、全件が空でも全件でもない部分集合を返すことと、`G29`・`G8` などの個別の行である。`G19`・`G19b` は両方0件だった | **未検査。** 手作業の記録である。その後、コミット `af1c6e9` で一部の期待 SQL を直した。2026-10-22 に `G29` を実行すると `M0001000` と `M0000200` が返った。T19 の記録には `M0001000` だけとある。期待 SQL を使わない集計でも、明細を3件持つ会員はこの2人なので、記録の書き漏らしである |
| 正規化は、比較の左右・`AND` と `OR` の項の順序・余分な括弧・CTE 名の違いを吸収しない | [T15](../wayfinder/tickets/T15-golden-comparison.md) の決定2。sqlglot 30.18.0 で実測 | **未検査。** sqlglot 30.19.0 で吸収しないことを確かめるテストは無い |
| 一側への JOIN の別名は、1つ前の別名・関係の `on`・到達先の物理テーブル名から作り、CTE 名はセグメント仕様の宣言だけから作る | [`sql-generation.md`](../spec/sql-generation.md)「3. 識別子」。`src/pickset/identifiers.py` の `chain_alias` と `subsegment_hash_input` | **未検査。** `test_identifiers.py` は具体的な値を固定するだけで、何が入力かは確かめない |
| `data-common.sql` の日付の多くは `CURRENT_DATE` からの相対で、golden の期待 SQL のうち13件が `CURRENT_DATE` を含む | 2026-12-27 に `grep` で数えた | **未検査。** データや golden を変えれば変わる |
| ty は `match` 文の分岐の漏れを `assert_never` で見つける | 2026-10-22 に ty 0.0.90 で、手元で確かめた | **未検査。** バージョンを上げると崩れうる |
| CI は「合格の条件」と同じ4つのコマンドを流す | `.github/workflows/ci.yml` | **未検査。** この文書の更新では CI の実行結果を確かめていない |
