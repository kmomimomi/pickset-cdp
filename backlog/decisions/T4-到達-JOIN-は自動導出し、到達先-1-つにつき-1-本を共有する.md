---
updated_date: '2026-12-26T18:37:42Z'
id: decision-29
title: T4 到達 JOIN は自動導出し、到達先 1 つにつき 1 本を共有する
date: '2026-12-26T18:36:04Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-40（T4）

同じ到達先が、キー解決、属性到達、メトリックの列供給で同時に必要になる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
JOIN は `relationships` から自動導出する。目的ごとに分けず、到達先データセット 1 つにつき 1 本を共有する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
共有規則の文書化は T16 が担当する。

### 決定の関係

- この決定は decision-15（T1 経路は自動導出し、一意性を検査に昇格させる）を前提にする。経路の自動導出を前提にした。
<!-- SECTION:CONSEQUENCES:END -->

