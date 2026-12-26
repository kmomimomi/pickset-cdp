---
updated_date: '2026-12-26T18:37:54Z'
id: decision-56
title: T9 Having でも地の文の列名直書きは想定しない
date: '2026-12-26T18:36:21Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-64（T9）

T8 決定 5 と同じ問題がある。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
列参照は {{ }} タグで書く。直書きは誤用とする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
検査は追加しない。

### 決定の関係

- この決定は decision-51（T8 タグ外の列名の直書きは誤用とし、検査しない）を前提にする。同じ扱いを引き継ぐ
- この決定は decision-129（T30 直書きを想定しない対象を、コンパイラが組み立てた FROM / JOIN の列に限る）に一部を更新された。having でも、対象をサブクエリの外の列に限った
<!-- SECTION:CONSEQUENCES:END -->

