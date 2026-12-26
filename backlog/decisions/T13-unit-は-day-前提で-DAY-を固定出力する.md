---
updated_date: '2026-12-26T18:38:05Z'
id: decision-81
title: T13 unit は day 前提で DAY を固定出力する
date: '2026-12-26T18:36:36Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-11（T13）

unit の列挙値は day だけである。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
単位の変換テーブルを作らず、DAY を固定で出力する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
unit の追加や relative_timestamp の追加時に汎用化を検討する。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
汎用の単位変換テーブル。現時点では用意しない。
<!-- SECTION:ALTERNATIVES:END -->

