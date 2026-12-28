---
updated_date: '2026-12-26T18:38:18Z'
id: decision-107
title: T24 起点は `having` のメトリックの `dataset` と案内する
date: '2026-12-26T18:36:53Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-23（T24）

T1 決定7の「最も細かい粒度に置く」はメトリックを宣言する側の規則である。セグメントを書く人はメトリック式を書かない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
ガイドでは「`dataset` には `having` で使うメトリックの `dataset` を書く」とする。用語は「起点」に統一する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
実装は不一致を検査 10 で落とすが、`segment-spec.md` の検査 10 はこの一致を書いていない。

### 決定の関係

- この決定は decision-12（T1 メトリック式は多側の列を参照できない）を前提にする。起点の規則を読み手向けに言い換えた
- この決定は decision-113（T25 既存の制約をガイドに集め、4 項目を足す）に前提にされた。起点がメトリックの `dataset` で決まることに依拠する
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
T1 決定7の言い回しをそのまま核にする: 読み手がメトリック式を書かないので使えない。
<!-- SECTION:ALTERNATIVES:END -->

