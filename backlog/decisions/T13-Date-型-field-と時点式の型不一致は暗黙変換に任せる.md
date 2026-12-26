---
updated_date: '2026-12-26T18:38:04Z'
id: decision-78
title: T13 Date 型 field と時点式の型不一致は暗黙変換に任せる
date: '2026-12-26T18:36:35Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-11（T13）

offset が0でない時点式の結果は TIMESTAMP 系になる。DuckDB と Snowflake は DATE 列と直接比較できる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
CAST を挿入しない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
gt / gte / lt / lte の結果は CAST する場合と一致する。他のエンジンは未検査。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
値側を CAST(... AS DATE) にする案。動作が同じで、足す理由がない。
<!-- SECTION:ALTERNATIVES:END -->

