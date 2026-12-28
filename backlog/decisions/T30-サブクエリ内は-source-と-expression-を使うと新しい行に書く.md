---
updated_date: '2026-12-26T18:38:29Z'
id: decision-130
title: T30 サブクエリ内は source と expression を使うと新しい行に書く
date: '2026-12-26T18:37:08Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-30（T30）

サブクエリに field の name を書くと、compile は通り、DuckDB の実行で落ちる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
「テーブルはデータセットの source、列は field の expression」を、新しい 2 行目に書く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
### 決定の関係

- この決定は decision-129（T30 直書きを想定しない対象を、コンパイラが組み立てた FROM / JOIN の列に限る）を前提にする。書き分けた 2 行目の内容を定めた
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
「中身は物理名であり dialect 固有である」の行に足す。この行は関数名や型名を含む式全体の話なので採らない。
<!-- SECTION:ALTERNATIVES:END -->

