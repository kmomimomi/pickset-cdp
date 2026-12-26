---
updated_date: '2026-12-26T18:37:59Z'
id: decision-68
title: T12 ne は <> で描画する
date: '2026-12-26T18:36:28Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-10（T12）

sqlglot の中立 dialect は != を <> に正規化する。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
<> を使う。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
golden比較の正規化結果と揃う。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
!= を使う案。sqlglot の出力と食い違う。
<!-- SECTION:ALTERNATIVES:END -->

