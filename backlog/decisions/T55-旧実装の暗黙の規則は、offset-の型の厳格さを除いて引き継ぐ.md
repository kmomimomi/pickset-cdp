---
updated_date: '2026-12-26T18:38:41Z'
id: decision-155
title: T55 旧実装の暗黙の規則は、offset の型の厳格さを除いて引き継ぐ
date: '2026-12-26T18:37:24Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-57（T55）

手書きの検査が、暗黙の規則を持っていた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
次を引き継ぐ。`offset` があれば `unit` が必須。値が要る op の `value: null` は検査3。`where: null` の明示は検査2。`having.value` のリストは検査3。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
`offset: true` などは pydantic の既定の変換で通る。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
`offset: "1"` や `offset: true` を弾く規則の引き継ぎ: 実用上の問題が無いので不採用。
<!-- SECTION:ALTERNATIVES:END -->

