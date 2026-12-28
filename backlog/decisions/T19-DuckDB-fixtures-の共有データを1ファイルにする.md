---
updated_date: '2026-12-26T18:38:13Z'
id: decision-97
title: T19 DuckDB fixtures の共有データを1ファイルにする
date: '2026-12-26T18:36:47Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-17（T19）

T15は日付境界ケース専用のデータファイルを想定していた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
schema.sql と data-common.sql を作る。日付は CURRENT_DATE 相対の式で表し、実データが要る値は絶対日付にする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
37件がDuckDB 1.5.5で実行できた。G19 / G19b はフィクスチャ上どちらも0件になる。現在の fixtures は tests/fixtures/duckdb/ にある。

### 決定の関係

- この決定は decision-90（T15 期待SQLはパース、EXPLAIN、実行結果の3段階で検算する）を一部を更新する。日付境界ケース専用のデータファイルを作らないことにした
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
data-g14.sql などケース専用ファイルを作る案。1ファイルに統一した。
<!-- SECTION:ALTERNATIVES:END -->

