---
updated_date: '2026-12-26T18:38:13Z'
id: decision-98
title: T20 エスケープハッチの構文検査は sqlglot のパースだけにする
date: '2026-12-26T18:36:48Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-19（T20）

`segment-spec.md` の「断片も sqlglot でパースされる」だけでは、実装する検査が一意に決まらなかった。`into=exp.Condition` は非真偽値の式もサブクエリも通す。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
追加の構文検査はしない。真偽値の検査、DDL / DML・関数呼び出しの追加制限、`having` の集約関数検査はいずれも足さない。サブクエリは許容する。`segment-spec.md` の Escape Hatches の Important Notes に要点だけを追記し、Validation の番号は付けない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
サブクエリは新しい `FROM` を持てるので、semantic model が宣言していないテーブルも読める。`GROUP BY` していない列の参照は DB のコンパイルエラーになる想定で、これは未検査である。

### 決定の関係

- この決定は decision-5（R3 調査結論: golden 比較は sqlglot で正規化した文字列の一致にする）を前提にする。`parse_one(into=exp.Condition)` の実測結果に依拠する
- この決定は decision-51（T8 タグ外の列名の直書きは誤用とし、検査しない）を前提にする。地の文の直書きを実行時エラーに委ねた判断と比較した
- この決定は decision-53（T9 having の SQL 式は真偽値列として SELECT し、外側 WHERE で判定する）を前提にする。`having` が `GROUP BY` を伴う `SELECT` の内側で評価されることに依拠する
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- 真偽値の検査: 「意味・型は検査しない」と矛盾する。根ノードの型で判定すると `CASE WHEN` の式まで弾く。
- サブクエリの禁止: `IN (SELECT ...)` は `in` 演算で `population_key` の不変条件に違反しない。読み取りは利用者の権限内と見なす。
- 関数呼び出しの制限: 具体的な実害が見つからない。
<!-- SECTION:ALTERNATIVES:END -->

