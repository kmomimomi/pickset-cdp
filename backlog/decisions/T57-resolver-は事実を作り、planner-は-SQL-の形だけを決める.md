---
updated_date: '2026-12-26T18:38:45Z'
id: decision-162
title: T57 resolver は事実を作り、planner は SQL の形だけを決める
date: '2026-12-26T18:37:29Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-59（T57）

resolver と planner のどちらがどこまで担うかが、感覚的だった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
解決した参照、原子の展開の並び、スコープ、キー解決の4つを resolver 側に寄せる。`plan_segment` は `SemanticModel` を受け取らない。スコープの扱いは Addendum（T57-d3）で訂正した。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
planner は、仕様とモデルから導ける事実を resolver から受け取る。

### 決定の関係

- この決定は decision-158（T56 コアを処理の段階ごとに3パッケージに分ける）を前提にする。compile/ に分けた構成の上で境界を引いた
- この決定は decision-164（T57 スコープは resolver ではなく planner が作る）に一部を更新された。スコープを resolver 側から planner 側に訂正した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
代案は `why-this-structure.md` の「解決と計画の境界をどこに引くか」にある。
<!-- SECTION:ALTERNATIVES:END -->

