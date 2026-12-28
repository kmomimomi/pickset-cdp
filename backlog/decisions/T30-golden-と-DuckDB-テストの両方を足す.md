---
updated_date: '2026-12-26T18:38:30Z'
id: decision-133
title: T30 golden と DuckDB テストの両方を足す
date: '2026-12-26T18:37:10Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-30（T30）

golden のモデルは全 field で name と expression が同じである。golden だけでは名前の違いを確かめられない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
生成 SQL の形を G18b と G19c で固定する。name と expression の違いは tests/test_duckdb.py の 6 ケースで確かめる。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
タグの外側が書き換わらないことと、name を書くと実行で落ちることが検査される。確認は DuckDB だけである。

### 決定の関係

- この決定は decision-129（T30 直書きを想定しない対象を、コンパイラが組み立てた FROM / JOIN の列に限る）を前提にする。書き分けた規則をテストで固定した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
golden だけを足す。名前の違いを確かめられないため採らない。
<!-- SECTION:ALTERNATIVES:END -->

