---
updated_date: '2026-12-26T18:37:45Z'
id: decision-35
title: T5 経路が 1 本だけであることを semantic model の検査にする
date: '2026-12-26T18:36:08Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-51（T5）

既存の検査 7 は有向グラフの閉路しか見ない。2 つの経路が同じデータセットを共有しても通ってしまう。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
「各データセットから、population_key を持つ全データセットへの単純路の本数の合計が、ちょうど 1 本であること」を検査 8 にする。relationships は向きを無視して見る。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
到達不能と複数経路を 1 つの検査で落とす。test-cases.md の「空けたままにするセル」から 1 行削除した。

### 決定の関係

- この決定は decision-15（T1 経路は自動導出し、一意性を検査に昇格させる）を前提にする。経路の一意性の不変条件を検査に昇格
- この決定は decision-113（T25 既存の制約をガイドに集め、4 項目を足す）に前提にされた。経路の一意性の検査に依拠する
<!-- SECTION:CONSEQUENCES:END -->

