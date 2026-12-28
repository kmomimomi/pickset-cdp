---
updated_date: '2026-12-26T18:38:22Z'
id: decision-116
title: T26 dialect はファイル単位で宣言し、override は持たない
date: '2026-12-26T18:36:59Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-25（T26）

dialect 固有になり得るのは `fields[].expression` とエスケープハッチの 2 箇所だけである。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
semantic model とセグメント仕様はファイル全体を 1 つの dialect とする。別 dialect はファイルを複製して 2 箇所を書き直す。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
移行は機械的な複製と書き直しになる。

### 決定の関係

- この決定は decision-40（T6 正規形の dialect は ANSI (sqlglot の中立 dialect) にする）を前提にする。0.0.1 は ANSI だけという前提に依拠する
- この決定は decision-62（T10 population はCTEに抽象化せず直書きする）を前提にする。先に抽象化しない方針に合わせた
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
ノード単位の override 構文: 分岐が少なく、複雑さに見合わない。
<!-- SECTION:ALTERNATIVES:END -->

