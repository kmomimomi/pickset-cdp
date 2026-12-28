---
updated_date: '2026-12-26T18:37:35Z'
id: decision-11
title: T1 一側へのホップは LEFT JOIN にする
date: '2026-12-26T18:35:53Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-7（T1）

JOIN の種別によって、到達先が無い行を含む述語の意味が変わる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
一側へのホップは `LEFT JOIN` にする。行を落とす判断は述語だけに持たせる。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
到達先が無い行も残る。落ちた場合は普通の 0 行キーとして C2 の既定値規則が効く。キー解決のホップが外れると NULL のグループが 1 つできる。消すかは T14 が判断する。

### 決定の関係

- この決定は decision-2（C2 集約サブセグメントは LEFT JOIN の 1 テンプレートにし、0 行キーは default_value の宣言で扱う）を前提にする。到達先が無いキーは、C2 の 0 行キーの既定値規則でそのまま扱える。
- この決定は decision-24（T3 中間ホップは LEFT JOIN にする）に前提にされた。一側へのホップは LEFT JOIN という決定を当てはめた
- この決定は decision-85（T14 他チケットからの申し送り3件を判断する）に前提にされた。一側へのホップで生じる NULL グループの扱いを決めた
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
`INNER` は採らない。カタログに無い商品を 3 点以上買った会員を問えなくなる。商品を参照する述語があると `COUNT(*)` も数え落とす。
<!-- SECTION:ALTERNATIVES:END -->

