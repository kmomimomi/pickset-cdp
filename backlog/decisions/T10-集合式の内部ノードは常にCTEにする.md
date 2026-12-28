---
updated_date: '2026-12-26T18:37:55Z'
id: decision-58
title: T10 集合式の内部ノードは常にCTEにする
date: '2026-12-26T18:36:22Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-8（T10）

SQLでは INTERSECT が UNION / EXCEPT より強く結合する。異なる演算子が混在すると誤解釈が起きる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
内部ノードは2項でも必ず独立したCTEにする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
1つのCTE本体には1種類の演算子しか現れない。

### 決定の関係

- この決定は decision-1（C1 生成 SQL は SQL テキストの正規形まで規範にする）を前提にする。3層構造を規範にする決定を前提に、内部ノードのCTEの形を決めた
- この決定は decision-83（T14 最適化は実行計画への効果で候補ごとに判断する）に前提にされた。内部ノードを常にCTEにする正規形の上で判断した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
2項なら最終SELECTに直接書く案。正規形の対象外とし、最適化の検討（T14）に回した。
<!-- SECTION:ALTERNATIVES:END -->

