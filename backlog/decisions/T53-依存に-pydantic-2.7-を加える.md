---
updated_date: '2026-12-26T18:38:39Z'
id: decision-151
title: T53 依存に pydantic>=2.7 を加える
date: '2026-12-26T18:37:22Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-55（T53）

検査を pydantic のモデルに載せる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`pydantic>=2.7` を依存に加える。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
pickset の実行時の依存が1つ増える。
<!-- SECTION:CONSEQUENCES:END -->

