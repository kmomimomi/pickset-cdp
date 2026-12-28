---
updated_date: '2026-12-26T18:37:36Z'
id: decision-13
title: T1 関係に cardinality を必須で宣言させる
date: '2026-12-26T18:35:54Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-7（T1）

1:N 到達を許すと、`from` / `to` の順序だけでは宣言の向きと多側の両方を表せない。`from` が多側という規約はどの文書にも書かれていなかった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`relationships[]` に `cardinality` を必須で足す。値は `many_to_one` / `one_to_many` / `one_to_one` の 3 つ。一側へ・多側への向きはこの宣言で定義する。検査は足さない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
向きは `from` / `to` の順序と無関係になる。`CONTEXT.md` の用語を書き直した。`semantic-model.md` の改修は T23 が担当する。

### 決定の関係

- この決定は decision-3（R1 調査結論: 到達列の参照は Ossie に無い拡張になり、2 部ドット記法と経路一意性の検査を推奨する）を前提にする。先行事例の cardinality 宣言の比較を根拠にした。
- この決定は decision-31（T4 メトリック式の経路は一側へのホップに限り、検査で落とす）に前提にされた。判定に cardinality の宣言を使う。
- この決定は decision-33（T5 population への関係の cardinality 整合を検査する）に前提にされた。関係に cardinality を宣言する決定に依拠
- この決定は decision-34（T5 cardinality の enum は検査 3 の拡張で見る）に前提にされた。cardinality の値域に依拠
- この決定は decision-66（T11 属性サブセグメントに DISTINCT を付けない）に前提にされた。cardinality: many_to_one の宣言を前提にする
- この決定は decision-100（T21 重複期間の影響は 3 場面で整理する）に一部を更新された。T1 が用意した場面の分け方と文言を 3 場面に統合した
- この決定は decision-102（T21 `sql-generation.md` に宣言側の責任を 3 場面で明記する）に一部を更新された。申し送り文言を 3 場面の文言に統合した
- この決定は decision-106（T23 `many_to_many` は検査 3 で弾き、専用検査を足さない）に前提にされた。`cardinality` の必須化と値域に依拠する
- この決定は decision-113（T25 既存の制約をガイドに集め、4 項目を足す）に前提にされた。`cardinality` と N:N 分解の制約を載せた
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
順序だけで表す案は 1:1 と N:N を表せないので採らない。`many_to_many` は値を供給できないので入れず、ブリッジ表で `many_to_one` 2 本に分ける。検査は、`to` 側の一意性を宣言する場所が `population_key` しか無く部分検査になるので足さない。
<!-- SECTION:ALTERNATIVES:END -->

