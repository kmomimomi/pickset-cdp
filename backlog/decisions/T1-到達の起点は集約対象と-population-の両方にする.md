---
updated_date: '2026-12-26T18:37:33Z'
id: decision-7
title: T1 到達の起点は集約対象と population の両方にする
date: '2026-12-26T18:35:50Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-7（T1）

population から多側へ辿る到達は、集約サブセグメントと同じ集合を返す。書き方が 2 通りになる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
集約サブセグメントの `dataset` からも population からも到達できる。一側へも多側へも辿れる。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
どちらかの書き方に正規化するかは T14 が判断する。

### 決定の関係

- この決定は decision-17（T2 修飾を省略できるのは起点のデータセットの列だけにする）に前提にされた。到達の起点が集約対象と population の両方であることに依拠
- この決定は decision-20（T2 集約サブセグメントの述語から population への一側への到達を許す）に前提にされた。population への到達を前提にする
- この決定は decision-108（T24 T2 決定 5 の 2 通りの書き方は条件付きで案内する）に前提にされた。2 通りの書き方の 1 組目に使った
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
起点を限る案は採らない。起点で規則を分けないほうが仕様が短い。集約サブセグメントで書くには `order_count` のようなメトリックの宣言が要り、利用者が詰まる。
<!-- SECTION:ALTERNATIVES:END -->

