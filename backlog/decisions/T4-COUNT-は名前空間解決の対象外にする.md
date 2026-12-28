---
updated_date: '2026-12-26T18:37:43Z'
id: decision-30
title: T4 COUNT(*) は名前空間解決の対象外にする
date: '2026-12-26T18:36:05Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-40（T4）

`*` はデータセット参照を持たない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`COUNT(*)` は書き換えず、そのまま SQL に出力する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
決定 1 と決定 2 の規則は `*` に適用されない。
<!-- SECTION:CONSEQUENCES:END -->

