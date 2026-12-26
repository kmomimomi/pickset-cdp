---
updated_date: '2026-12-26T18:37:42Z'
id: decision-27
title: T4 メトリック式の左側はデータセットの id にする
date: '2026-12-26T18:36:03Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-40（T4）

データセットの `id` と `name` は独立に宣言できる。`semantic-model.md` は参照をすべて `id` で行うと定めている。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
左側は `id` を書く。`<テーブル名>` という表記は `<データセット id>` に統一する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
`name`（例: 顧客）は式に書けない。既存の規約に従うだけで、新しい決定ではない。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
`name` で書く案は、既存の規約に合わないので採らない。
<!-- SECTION:ALTERNATIVES:END -->

