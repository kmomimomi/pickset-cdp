---
updated_date: '2026-12-26T18:37:53Z'
id: decision-54
title: 'T9 kind: sql の having に boolean の default_value を追加する'
date: '2026-12-26T18:36:19Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-64（T9）

kind: metric は default_value を宣言すれば 0 行キーを候補に残せる。kind: sql には同じ手段が無かった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
default_value を追加し、型は boolean に固定する。宣言時は外側で COALESCE(列, 値) とする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
segment-spec に検査 16 / 17、test-cases.md に N31・N32 と G19b を追加した。

### 決定の関係

- この決定は decision-2（C2 集約サブセグメントは LEFT JOIN の 1 テンプレートにし、0 行キーは default_value の宣言で扱う）を前提にする。宣言駆動の COALESCE を式全体に適用
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
非対称を残して spec に書き方を説明する: 仕組みを揃えれば非対称が無くなるので採らない。
<!-- SECTION:ALTERNATIVES:END -->

