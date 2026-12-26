---
updated_date: '2026-12-26T18:37:32Z'
id: decision-5
title: 'R3 調査結論: golden 比較は sqlglot で正規化した文字列の一致にする'
date: '2026-12-26T18:35:49Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-5（R3）

`test-cases.md` は sqlglot で正規化して比較すると書いていたが、手順が決まっていなかった。sqlglot 30.18.0 / duckdb 1.5.5 / Python 3.14.4 で実際に動かして調べた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`parse_one(read=D)` → `qualify(validate_qualify_columns=False, quote_identifiers=False)` → `.sql(dialect=D, pretty=True, comments=False, normalize_functions="upper")` の文字列一致を推奨する。`optimizer.simplify` は使わない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
golden file には正規化後の出力を保存できる。述語の左右の入れ替え、`AND` / `OR` の項の順序、余分な括弧、CTE 名の違いは吸収されない。バージョン固定の粒度は T15、エスケープハッチの構文検査の範囲は T20 で決める。

### 決定の関係

- この決定は decision-98（T20 エスケープハッチの構文検査は sqlglot のパースだけにする）に前提にされた。`parse_one(into=exp.Condition)` の実測結果に依拠する
- この決定は decision-118（T26 op の対応表は 1 列のままにし、dialect 依存の論点を注記する）に前提にされた。dialect ごとの描画差の実測に依拠する
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
`optimizer.simplify` は述語の順序まで正規化するが、`WHERE` 節を削除する書き換えもするので使わない。
<!-- SECTION:ALTERNATIVES:END -->

