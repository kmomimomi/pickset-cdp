---
updated_date: '2026-12-26T18:38:29Z'
id: decision-131
title: T30 having のサブクエリにも同じ規則を適用する
date: '2026-12-26T18:37:09Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-30（T30）

segment-spec.md の注記は having にもかかる。sql-generation.md の注記は「述語エスケープハッチ」節にしか無かった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
sql-generation.md の注記を「エスケープハッチの挿入位置」の節の冒頭へ移し、述語と Having の両方に適用すると書く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
### 決定の関係

- この決定は decision-129（T30 直書きを想定しない対象を、コンパイラが組み立てた FROM / JOIN の列に限る）を前提にする。書き分けた規則の適用範囲を定めた
<!-- SECTION:CONSEQUENCES:END -->

