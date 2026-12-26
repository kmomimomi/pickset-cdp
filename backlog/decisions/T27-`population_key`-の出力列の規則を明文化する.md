---
updated_date: '2026-12-26T18:38:26Z'
id: decision-125
title: T27 `population_key` の出力列の規則を明文化する
date: '2026-12-26T18:37:05Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-26（T27）

出力列名の規則がどこにも書かれていなかった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`population_key` の物理列名をそのまま使い、全 CTE で統一すると `sql-generation.md` に書く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
もともとハッシュを使わないので、命名の結果は変わらない。
<!-- SECTION:CONSEQUENCES:END -->

