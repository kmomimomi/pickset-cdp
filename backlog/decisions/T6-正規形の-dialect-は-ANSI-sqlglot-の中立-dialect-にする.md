---
updated_date: '2026-12-26T18:37:47Z'
id: decision-40
title: T6 正規形の dialect は ANSI (sqlglot の中立 dialect) にする
date: '2026-12-26T18:36:11Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-61（T6）

実際の投入先 warehouse は決まっていない。dialect によって INTERVAL、INTERSECT、ILIKE、識別子の大小の描画が変わる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
0.0.1 の正規形は ANSI で書く。sqlglot には "ansi" という dialect が無いので、コードでは dialect="" を指定する。sql-generation.md にこの対応を注記する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
segment-spec の `CURRENT_DATE - INTERVAL '90' DAY` はそのまま使える。複数 dialect 対応は T26 で扱う。識別子の大小は T7 に委ねる。

### 決定の関係

- この決定は decision-72（T12 String の順序比較に COLLATE を付けない）に前提にされた。投入先 warehouse が未定であることを前提にした
- この決定は decision-74（T12 ilike は ILIKE のまま描画する）に前提にされた。ANSI中立の正規形を前提にした
- この決定は decision-77（T13 relative_date は segment-spec.md の3パターンで描画する）に前提にされた。ANSIを正規形にする決定を前提にした
- この決定は decision-86（T15 golden比較は qualify 後の文字列一致にする）に前提にされた。比較の dialect をANSIに揃えた
- この決定は decision-90（T15 期待SQLはパース、EXPLAIN、実行結果の3段階で検算する）に前提にされた。投入先未定でANSIを選んだ判断に揃え、DuckDBだけを使う
- この決定は decision-116（T26 dialect はファイル単位で宣言し、override は持たない）に前提にされた。0.0.1 は ANSI だけという前提に依拠する
- この決定は decision-120（T26 移行時の書き直し手順を 2 つのガイドに明記する）に前提にされた。2 箇所が dialect 固有という結論に依拠する
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
DuckDB や Snowflake: 今回必要な構文では ANSI と実質的な差が無く、特定の製品を選ぶ根拠が無い。
BigQuery: INTERSECT DISTINCT の明記と ILIKE の書き換えが要る。
<!-- SECTION:ALTERNATIVES:END -->

