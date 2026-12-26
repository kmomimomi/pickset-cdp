---
updated_date: '2026-12-26T18:37:55Z'
id: decision-59
title: T10 1つのYAMLノードは1つのCTEにし、項数で分解しない
date: '2026-12-26T18:36:22Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-8（T10）

except などの nodes は3個以上になる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
3項以上でもCTEは1個にする。nodes の順に演算子を連ねる。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
CTEの数はYAMLの集合式ノードの数と一致する。except は先頭から順に後続を除く意味になる。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
ペアごとに中間CTEへ分解する案。同じ演算子の連続は曖昧にならないため採らない。
<!-- SECTION:ALTERNATIVES:END -->

