---
updated_date: '2026-12-26T18:37:42Z'
id: decision-28
title: T4 メトリック式の右側は field の name にする
date: '2026-12-26T18:36:03Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-40（T4）

物理列名は field の `expression` にしか現れないという不変条件がある。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
右側は field の `name` を書く。SQL 生成時に `<id>.<name>` を `<エイリアス>.<物理列>` に書き換える。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
書き換え処理が必要になる。規則の記述は T16 が担当する。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
物理列名を書く案は、不変条件に反するので採らない。
<!-- SECTION:ALTERNATIVES:END -->

