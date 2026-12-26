---
updated_date: '2026-12-26T18:38:03Z'
id: decision-75
title: T12 Opaque 型の値も YAML の value の型で描画する
date: '2026-12-26T18:36:33Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-10（T12）

Opaque は型が不明という宣言で、キャスト先の情報がない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
field の宣言型ではなく value の型に従う。CAST は付けない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
全型で描画規則が同じになる。
<!-- SECTION:CONSEQUENCES:END -->

