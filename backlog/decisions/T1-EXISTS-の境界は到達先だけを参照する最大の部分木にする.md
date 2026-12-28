---
updated_date: '2026-12-26T18:37:34Z'
id: decision-9
title: T1 EXISTS の境界は到達先だけを参照する最大の部分木にする
date: '2026-12-26T18:35:51Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-7（T1）

述語木のどこを `EXISTS` で包むかで結果が変わる。基底側の列を中に入れると、明細が 0 本の注文が `or` の条件で落ちる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
到達先 1 つだけを参照する部分木を `EXISTS` で包む。基底側の列を含むか、到達先を 2 つ以上参照する部分木は子に降りる。到達先を参照しない部分木は `WHERE` にそのまま置く。粒度を跨ぐ述語は `EXISTS` に入れ、基底側の列を相関参照にする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
多側へのホップを `LEFT JOIN` で描いた場合と同じ集合を返すことを基準にする。2026-11-09 の Addendum（T57 の実装レビュー）で規則を直した。同じ `and` の中の同じ展開先の条件は、同じ行で判定する。入れ子の `and` は平らにしてから判定する。`or` は変えない。別々の行で満たしたいときは集合式の `intersect` を使う。直した規則でも 1,306 式中 80 件は一致せず、仕様の「一致しない式の形」に列挙した。現在の規則は `sql-generation.md`「EXISTS境界」にある。

### 決定の関係

- この決定は decision-18（T2 述語の右辺 {kind: field} でも到達を許す）に前提にされた。粒度を跨ぐ述語を EXISTS に入れる規則を右辺にも使う
- この決定は decision-19（T2 述語が指す 2 データセットは多側へのホップの並びが入れ子であること）に一部を更新された。原子述語が 2 つの到達先を指す場合の穴を埋めた
- この決定は decision-65（T11 多側への到達は一側と混在しても独立した EXISTS にする）に前提にされた。EXISTS境界の判定規則をそのまま使う
- この決定は decision-163（T57 同じ and の中の同じ展開先の条件は、同じ行で判定する）に一部を更新された。LEFT JOIN と同じ集合という基準は残し、境界の規則を直した
<!-- SECTION:CONSEQUENCES:END -->

