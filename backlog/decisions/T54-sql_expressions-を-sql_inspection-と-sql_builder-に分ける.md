---
updated_date: '2026-12-26T18:38:40Z'
id: decision-152
title: T54 sql_expressions を sql_inspection と sql_builder に分ける
date: '2026-12-26T18:37:22Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-56（T54）

式を調べる処理と組み立てる処理が1つのモジュールにあった。ディレクトリで分けると、パッケージの循環が出る見込みだった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`sql_inspection.py` に `inspect_metric_expression`、`check_condition_syntax`、`ExpressionParseError`、`MetricExpressionInfo`、`DIALECT` を置く。`sql_builder.py` に `literal`、`predicate_condition`、`column`、`and_all`、`or_all`、`parse_condition`、`metric_aggregate` を置く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
sqlglot の import の契約を `sql_inspection`・`sql_builder`・`renderer` に直した。dialect の指定は `sql_inspection.py` の1か所のままである。型検査専用の import による双方向の依存が2組残る。

### 決定の関係

- この決定は decision-147（T52 import-linter の契約を tasks に合わせて直す）を一部を更新する。sqlglot を import できるモジュールの契約を変えた
- この決定は decision-158（T56 コアを処理の段階ごとに3パッケージに分ける）に一部を更新された。sql_builder を compile/ に移した
<!-- SECTION:CONSEQUENCES:END -->

