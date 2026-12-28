---
updated_date: '2026-12-26T18:38:04Z'
id: decision-77
title: T13 relative_date は segment-spec.md の3パターンで描画する
date: '2026-12-26T18:36:34Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-11（T13）

既存の記述はANSI相当である。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
CURRENT_DATE、CURRENT_DATE - INTERVAL 'N' DAY、CURRENT_DATE + INTERVAL 'N' DAY を使う。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
書き換えは発生しない。

### 決定の関係

- この決定は decision-40（T6 正規形の dialect は ANSI (sqlglot の中立 dialect) にする）を前提にする。ANSIを正規形にする決定を前提にした
<!-- SECTION:CONSEQUENCES:END -->

