---
updated_date: '2026-12-26T18:38:10Z'
id: decision-90
title: T15 期待SQLはパース、EXPLAIN、実行結果の3段階で検算する
date: '2026-12-26T18:36:42Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-13（T15）

実装がない。EXPLAIN では JOIN種別や演算子の向きの誤りを検出できない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
全Golden caseをDuckDBのローカルファイルで検算する。fixtures は schema.sql、data-common.sql、日付境界ケース専用ファイルを置く。.duckdb は commit しない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
fixtures の日付専用ファイルはT19で作らないことにした。

### 決定の関係

- この決定は decision-40（T6 正規形の dialect は ANSI (sqlglot の中立 dialect) にする）を前提にする。投入先未定でANSIを選んだ判断に揃え、DuckDBだけを使う
- この決定は decision-97（T19 DuckDB fixtures の共有データを1ファイルにする）に一部を更新された。日付境界ケース専用のデータファイルを作らないことにした
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Snowflake での検算。dialect 固有の描画に結果が引きずられる。
<!-- SECTION:ALTERNATIVES:END -->

