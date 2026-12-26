---
updated_date: '2026-12-26T18:37:32Z'
id: decision-3
title: 'R1 調査結論: 到達列の参照は Ossie に無い拡張になり、2 部ドット記法と経路一意性の検査を推奨する'
date: '2026-12-26T18:35:47Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-3（R1）

述語から N:1 で到達した別データセットの列を参照する構文を、8 件の製品と仕様で調べた。一次情報だけを根拠にした。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
推奨は `field: "dim_products.CATEGORY"` の 2 部ドット記法である。あわせて経路一意性を検査に昇格させる。将来拡張として `via` を予約する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
到達列参照は `segment-spec.md` 側の構文なので、semantic model の宣言形式は変わらない。述語の到達を N:1 に限り、1:N を集約サブセグメントに寄せる現行構造は、先行事例に広く支持される。T2 の入力になる。

### 決定の関係

- この決定は decision-6（T1 1:N 到達を許し、半結合（EXISTS）で描く）に前提にされた。R1 が調べた各製品の 1:N 到達の扱いを比較の根拠にした。
- この決定は decision-13（T1 関係に cardinality を必須で宣言させる）に前提にされた。先行事例の cardinality 宣言の比較を根拠にした。
- この決定は decision-15（T1 経路は自動導出し、一意性を検査に昇格させる）に前提にされた。R1 が推奨した経路一意性の検査への昇格を採った。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
案 2 は構造化参照 `{dataset:, field:}`、案 3 は path か `via` で経路を明示する形である。どちらも推奨しなかった。案 3 の `via` は将来のために予約する。
<!-- SECTION:ALTERNATIVES:END -->

