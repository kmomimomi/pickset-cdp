---
updated_date: '2026-12-26T18:37:51Z'
id: decision-50
title: T8 エスケープハッチの式は sqlglot の AST で合成する
date: '2026-12-26T18:36:17Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-63（T8）

式がトップレベルの OR を含むと、文字列連結では括弧の管理が要る。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
タグ展開後の文字列を sqlglot でパースし、述語木の AST と exp.and_ / exp.or_ で合成する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
括弧は sqlglot の出力に任せる。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
文字列連結: 採らない。
<!-- SECTION:ALTERNATIVES:END -->

