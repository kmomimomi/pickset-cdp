---
updated_date: '2026-12-26T18:37:54Z'
id: decision-55
title: T9 Having のタグは起点の列に限る
date: '2026-12-26T18:36:20Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-64（T9）

到達 JOIN の導出は where 側にある。having は集約結果の判定だけを持つ。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Having では {{ id.field }} を書けない。到達列での絞り込みは where に書く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
where と having でタグに書ける範囲が異なる。

### 決定の関係

- この決定は decision-47（T8 エスケープハッチの列参照は {{ }} タグで書く）を前提にする。タグ記法を使うが、到達列は Having では認めない
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
到達列を許す: 行の絞り込みは where の責務なので採らない。
<!-- SECTION:ALTERNATIVES:END -->

