---
updated_date: '2026-12-26T18:37:45Z'
id: decision-36
title: T5 経路の形の存在は Stage 2 で検査する
date: '2026-12-26T18:36:08Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-51（T5）

どの 2 つのデータセットが指定されたかは、セグメント仕様を見ないと分からない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
起点と到達先の間に、形 (1:N)* → (N:1)* を満たす経路があることを segment-spec の検査 15 にする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
検査 8 で経路が木であることを前提にする。

### 決定の関係

- この決定は decision-8（T1 経路の形は (1:N を 0 回以上) → (N:1 を 0 回以上) にする）を前提にする。経路の形の規則を検査にした
- この決定は decision-15（T1 経路は自動導出し、一意性を検査に昇格させる）を前提にする。経路の自動導出に依拠
<!-- SECTION:CONSEQUENCES:END -->

