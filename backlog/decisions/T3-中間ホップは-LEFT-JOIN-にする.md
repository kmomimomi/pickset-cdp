---
updated_date: '2026-12-26T18:37:40Z'
id: decision-24
title: T3 中間ホップは LEFT JOIN にする
date: '2026-12-26T18:36:00Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-29（T3）

事前集約の内側で、中間テーブルを結合する種別を決める必要があった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
中間ホップは LEFT JOIN にする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
対応行が無いと NULL グループが 1 つ増える。population との結合で落ちるため、結果は変わらない。

### 決定の関係

- この決定は decision-11（T1 一側へのホップは LEFT JOIN にする）を前提にする。一側へのホップは LEFT JOIN という決定を当てはめた
<!-- SECTION:CONSEQUENCES:END -->

