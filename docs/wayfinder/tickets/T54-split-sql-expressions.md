# T54 sql_expressions を、式を調べる処理と組み立てる処理に分ける

- label: `wayfinder:grilling`
- parent: [実装レビューで決める構成と命名](../map-implementation-review.md)
- status: **closed**
- blocked-by: —

## Question

`sql_expressions.py` は、なぜ `segment_spec` に依存するのか。役割が混ざっていないか。

## 背景

ディレクトリ構成の検討で、パッケージの循環が出ると見込んだ。`semantic_model_checks.py` が `sql_expressions.py` を使い、`sql_expressions.py` が `segment_spec.py` を使い、`references.py` が `semantic_model.py` を使うため、`semantic_model` から `semantic_model` に戻る輪ができる。

`sql_expressions.py` の関数を、入力と呼び出し元で分けた。

| 役割 | 関数 | 入力 | `segment_spec` に依存 | 呼ぶ側 |
| --- | --- | --- | --- | --- |
| 利用者が書いた式を調べる | `inspect_metric_expression`、`check_condition_syntax` | 式の文字列 | しない | `semantic_model_checks`、`resolver`、`segment_spec_parser` |
| sqlglot の式を組み立てる | `literal`、`predicate_condition`、`column`、`and_all`、`or_all` | 値、op、式 | する（`literal` が `RelativeDate`・`FieldValue`・`Value` を `match` する） | `renderer` |
| 文字列を解析して式を作り変える | `parse_condition`、`metric_aggregate` | 式の文字列 | しない | `renderer` |

## 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `segment_spec` に依存するのは `literal` だけ | `sql_expressions.py` を全文読んだ | 検査で保証される（直接読んで確認） |
| 分けると、実行時の import に循環が無くなる | 分割後に、型検査専用の import を除いた import の関係を `graphlib` で並べられた | 検査で保証される（自動テストは無い） |

## Resolution

**`sql_inspection.py` と `sql_builder.py` に分ける。**

| モジュール | 中身 | 依存 |
| --- | --- | --- |
| `sql_inspection.py` | `inspect_metric_expression`、`check_condition_syntax`、`ExpressionParseError`、`MetricExpressionInfo`、`DIALECT` | sqlglot だけ。他の pickset のモジュールに依存しない |
| `sql_builder.py` | `literal`、`predicate_condition`、`column`、`and_all`、`or_all`、`parse_condition`、`metric_aggregate` | sqlglot、`segment_spec`、`datatypes`、`sql_inspection`（`DIALECT`） |

`parse_condition` と `metric_aggregate` は、`renderer` だけが呼ぶので、組み立て側に置いた。dialect の指定は `sql_inspection.py` の1か所のままである。

import-linter の契約「sqlglot を import するのは sql_expressions と renderer だけ」を、`sql_inspection`・`sql_builder`・`renderer` に直した。

### 確認結果

- `uv run pytest` が 226 件すべて通った。
- `lint-imports` は 5 契約すべて維持された。`ruff` は通った。`ty` の診断は 6 件で、分割前と同じ。
- 型検査専用の import（`if TYPE_CHECKING:`）を除くと、モジュールの import に循環が無い。

### 残っていること

型検査専用の import による双方向の依存が 2 組残る（`semantic_model` と `semantic_model_checks`、`semantic_model` と `reach_graph`）。ディレクトリ構成のチケットで、置き場所を決める。
