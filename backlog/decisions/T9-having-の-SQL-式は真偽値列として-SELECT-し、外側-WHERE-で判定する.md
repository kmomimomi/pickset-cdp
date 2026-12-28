---
updated_date: '2026-12-26T18:37:53Z'
id: decision-53
title: T9 having の SQL 式は真偽値列として SELECT し、外側 WHERE で判定する
date: '2026-12-26T18:36:19Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-64（T9）

正規形は事前集約、LEFT JOIN、外側 WHERE の順である。内側の HAVING では 0 行キーが除外される。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
式全体を事前集約サブクエリの 1 列にする。外側 WHERE でその列を見る。T8 の {{ }} タグを Having にも使う。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
default_value が無ければ、内側の HAVING と同じ結果になる。0 行キーは NULL になり除外される。

### 決定の関係

- この決定は decision-2（C2 集約サブセグメントは LEFT JOIN の 1 テンプレートにし、0 行キーは default_value の宣言で扱う）を前提にする。事前集約と LEFT JOIN の正規形に合わせる
- この決定は decision-47（T8 エスケープハッチの列参照は {{ }} タグで書く）を前提にする。タグ記法を Having に適用
- この決定は decision-98（T20 エスケープハッチの構文検査は sqlglot のパースだけにする）に前提にされた。`having` が `GROUP BY` を伴う `SELECT` の内側で評価されることに依拠する
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
内側の HAVING: default_value を足しても 0 行キーを残せない。
外側 WHERE に式を書く: 集約関数を書けない。
式を書き換えて COALESCE を当てる: 真偽値を受け取る契約と矛盾する。
<!-- SECTION:ALTERNATIVES:END -->

