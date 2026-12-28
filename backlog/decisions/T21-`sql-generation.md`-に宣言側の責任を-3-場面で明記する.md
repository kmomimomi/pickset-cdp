---
updated_date: '2026-12-26T18:38:15Z'
id: decision-102
title: T21 `sql-generation.md` に宣言側の責任を 3 場面で明記する
date: '2026-12-26T18:36:50Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-20（T21）

Malloy のような無警告の fan-out を、仕様の穴として繰り返さない。T1 決定8と T11 決定4が別々に文言を用意していた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
「`relationships[].on` が結合相手を1行に定めることを前提にする」と書く。破れた場合の結果を 3 場面で示し、責任は宣言側にあるとする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
反映は T16 の執筆時に行う。

### 決定の関係

- この決定は decision-66（T11 属性サブセグメントに DISTINCT を付けない）を一部を更新する。申し送り文言を 3 場面の文言に統合した
- この決定は decision-13（T1 関係に cardinality を必須で宣言させる）を一部を更新する。申し送り文言を 3 場面の文言に統合した
<!-- SECTION:CONSEQUENCES:END -->

