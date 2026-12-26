---
updated_date: '2026-12-26T18:38:21Z'
id: decision-115
title: T25 tutorial は 1 データセットずつ足して作る
date: '2026-12-26T18:36:58Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-24（T25）

how-to と別に tutorial を新設した。T24 の 2 本と同じ通販モデルを使う。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
会員だけのモデルから始め、5 手順で足す。足すたびにセグメントを 1 つ実行し、途中で 2 回わざと失敗させる。最終形は `authoring-tutorial.md` のモデルとバイト単位で一致させる。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
全手順は実行して確かめたが、継続的なテストには入れていない。
<!-- SECTION:CONSEQUENCES:END -->

