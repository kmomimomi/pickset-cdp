---
updated_date: '2026-12-26T18:37:57Z'
id: decision-62
title: T10 population はCTEに抽象化せず直書きする
date: '2026-12-26T18:36:24Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-8（T10）

population がSCD管理になった場合の差し替え点を1箇所にする案があった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
各サブセグメントで FROM warehouse.dim_members AS p と書く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
SCD対応が必要になったら FROM population AS p へ機械的に置き換える。

### 決定の関係

- この決定は decision-116（T26 dialect はファイル単位で宣言し、override は持たない）に前提にされた。先に抽象化しない方針に合わせた
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
WITH population AS (...) を置く案。SCD管理は0.0.1の対象外で、期待SQL全件が変わる代償だけが先に出る。
<!-- SECTION:ALTERNATIVES:END -->

