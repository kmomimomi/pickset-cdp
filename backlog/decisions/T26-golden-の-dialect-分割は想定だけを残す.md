---
updated_date: '2026-12-26T18:38:23Z'
id: decision-119
title: T26 golden の dialect 分割は想定だけを残す
date: '2026-12-26T18:37:01Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-25（T26）

T15 は単一 dialect 前提で golden file の配置を決めた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
配置は変えない。`cases/<case>/expected.<dialect>.sql` のように分ける想定を `sql-generation.md` に 1 行書く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
T19 は単一ファイルで埋めてよい。

### 決定の関係

- この決定は decision-88（T15 期待SQLはケースIDごとの別ファイルに置く）を前提にする。現行の配置を維持した
<!-- SECTION:CONSEQUENCES:END -->

