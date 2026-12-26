---
updated_date: '2026-12-26T18:38:46Z'
id: decision-164
title: T57 スコープは resolver ではなく planner が作る
date: '2026-12-26T18:37:30Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-59（T57）

決定1は `FromScope.of` を resolver が作るものに数えていた。コードでは resolver は `FromScope` を import していない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
記述をコードに合わせる。`exists_boundaries.py` の2か所と、`planner.py` の `_plan_aggregate_subsegment` がスコープを作る。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
resolver と planner の境界は変えない。resolver が `FromScope` を使わないことの検査は無い。

### 決定の関係

- この決定は decision-162（T57 resolver は事実を作り、planner は SQL の形だけを決める）を一部を更新する。スコープを resolver 側から planner 側に訂正した
<!-- SECTION:CONSEQUENCES:END -->

