---
updated_date: '2026-12-26T18:38:45Z'
id: decision-163
title: T57 同じ and の中の同じ展開先の条件は、同じ行で判定する
date: '2026-12-26T18:37:29Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-59（T57）

仕様の規則2・3は、同じ展開先の兄弟も別々の `EXISTS` に包んだ。別々のレンタルで条件を満たす会員が選ばれ、`LEFT JOIN` の基準と食い違った。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
必須の到達先を持つ兄弟と、その到達先と基底側の列だけを参照する兄弟を、1つの `EXISTS` に入れる。入れ子の `and` は平らにしてから判定する。`or` は変えない。別々の行で満たしたい条件は `intersect` で書く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
多側へのホップ2本を含む1,306式の食い違いは、250件から80件に減った。逆向きの食い違いは0件である。既存の golden 37件は出力が変わらず、G38〜G40 を追加した。`not` と NULL に影響される op は基準の対象外で、性質テストは repo に入れていない。

### 決定の関係

- この決定は decision-9（T1 EXISTS の境界は到達先だけを参照する最大の部分木にする）を一部を更新する。LEFT JOIN と同じ集合という基準は残し、境界の規則を直した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
試作 b: 1,306式で140件残るので不採用。完全な b' と DNF、基準を `LEFT JOIN` で描く案は、実装しておらず未決。
<!-- SECTION:ALTERNATIVES:END -->

