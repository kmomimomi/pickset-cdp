---
updated_date: '2026-12-26T18:38:27Z'
id: decision-126
title: T28 メトリックの dataset とサブセグメントの dataset の一致を仕様の規則にする
date: '2026-12-26T18:37:05Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-27（T28）

実装は、2 つの dataset が違うと検査 10 で落としていた。仕様の検査 10 は、name が宣言済みメトリック名であることだけを書いていた。ガイドはこの一致を前提にしていた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
segment-spec.md の検査 10 に「メトリックの dataset が aggregate_subsegment の dataset と一致する」を足す。Having の Important Notes にも同じ規則を足す。検査の番号は変えない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
起点はメトリックで決まる。sql-generation.md の例のメトリックは order_count_by_lines に替えた。test-cases.md に N10ds の行を足した。集約する行の判定と祖先の判定の書き分けは、T58 の計算列で扱う。

### 決定の関係

- この決定は decision-12（T1 メトリック式は多側の列を参照できない）を前提にする。集約対象をメトリックの最も細かい粒度に置く規則と、fan-out の表に基づく
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
一致を求めない。起点がメトリックより細かい形は二重計上になり、書ける問いも増えない。起点がメトリックより粗い形は、明細の述語が C1（明細を絞る）と C2（注文を絞る）の 2 通りに読める。
<!-- SECTION:ALTERNATIVES:END -->

