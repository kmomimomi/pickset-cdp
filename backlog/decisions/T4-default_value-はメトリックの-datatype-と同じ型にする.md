---
updated_date: '2026-12-26T18:37:44Z'
id: decision-32
title: T4 default_value はメトリックの datatype と同じ型にする
date: '2026-12-26T18:36:06Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-40（T4）

Schema は `default_value` を `string` 固定としていたが、Complete Example は整数を書いていた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
型定義を「メトリックの `datatype` と同じ型」にする。型の互換を検査する項目を新設する。描画は `segment-spec.md` の Values 節と同じ考え方にする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
`datatype: date` に `default_value: abc` のような宣言を読み込み時に弾ける。描画規則の文書化は T16、検査番号は T5 が担当する。

### 決定の関係

- この決定は decision-2（C2 集約サブセグメントは LEFT JOIN の 1 テンプレートにし、0 行キーは default_value の宣言で扱う）を前提にする。C2 で COALESCE に使う default_value の型を定めた。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
`string` 固定のままにする案は、Schema と例が食い違うので採らない。
<!-- SECTION:ALTERNATIVES:END -->

