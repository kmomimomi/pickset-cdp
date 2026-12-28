---
id: TASK-19
title: T20 エスケープハッチ断片の構文検査の範囲を決める
status: Done
assignee: []
created_date: '2026-12-26T18:16:22Z'
updated_date: '2026-12-26T18:42:07Z'
field_updated_at:
  labels: '2026-12-26T18:38:57.192Z'
  content: '2026-12-26T18:42:07.570Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-5
references:
  - 仕様書
  - sql-inspection
decisions:
  - decision-98
ordinal: 19000
workflow_history:
  - at: '2026-12-26T18:16:23Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

エスケープハッチの式に対して、どこまで構文検査を行うかを決める。

`segment-spec.md` の Escape Hatches は「構文エラーはコンパイル時に出る（断片も sqlglot でパースされる）。意味・型・名前解決は検査しない」と書いている。R3 sqlglot による正規化と golden 比較の実際を調べる（TASK-5） の検証で、この 1 文だけでは実装すべき検査が一意に決まらないことが分かった。

`sqlglot.parse_one(expr, into=exp.Condition)` の挙動は次のとおり。

| 入力 | 結果 |
| --- | --- |
| `SELECT 1` | `ParseError` で落ちる |
| `AGE_GROUP = 'x'; DROP TABLE t` | `ParseError` で落ちる |
| `AGE_GROUP`、`1`（真偽値でない式） | **通る** |
| `MEMBER_ID IN (SELECT MEMBER_ID FROM other_table)` | **通る** |

決めること:

- 「真偽値であること」を検査するか。検査するなら、どう近似するか。根ノードの型で判定すると、`CASE WHEN ... THEN TRUE ELSE FALSE END` のような真偽値を返す式まで弾かれる
- サブクエリを許すか。`segment-spec.md` は「サブセグメント全体・セグメント全体を生 SQL にする形は持たない」としか書いていないため、述語の中のサブクエリが意図的に許されているのか、単に書かれていないだけなのかが読み取れない。許すと「`population_key` の集合を返す」という不変条件の外側で任意の集合演算ができてしまう
- DDL / DML（`DROP`、`INSERT`）や関数呼び出しに制限を設けるか
- `having: {kind: sql}` が集約関数を含むことを検査するか
- 検査を `segment-spec.md` の Validation に番号付きで足すか、Escape Hatches 節の Important Notes に留めるか

### 前提

- `test-cases.md` の「空けたままにするセル」は「Escape Hatch 内の式の意味・型・名前解決」をテストしないと明記している。ここで決めるのは構文レベルの検査の範囲であり、線を引く位置によって「空けたままにするセル」の文言も変わる。

---
元ファイル: `docs/wayfinder/tickets/T20-escape-hatch-parse-scope.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 エスケープハッチの式が真偽値であることを検査するか決める
- [x] #2 エスケープハッチの述語の中でサブクエリを許すか決める
- [x] #3 DDL / DML や関数呼び出しに制限を設けるか決める
- [x] #4 `having: {kind: sql}` が集約関数を含むことを検査するか決める
- [x] #5 検査を Validation に番号付きで足すか、Escape Hatches の Important Notes に留めるか決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

- 既存の sqlglot パース以外の構文検査は追加しない。
- 真偽値の検査は「意味・型は検査しない」という仕様の記述と矛盾するので採らない。
- サブクエリは許容する。任意テーブルを読めるが、利用者は生 SQL を書ける権限を持つ前提である。
- DDL / DML と複数文は `parse_one` がすでに拒否する。関数呼び出しの制限は実害が見つからず足さない。
- `having` の集約漏れは DB のコンパイルエラーに委ねる。
- 記載は Important Notes の追記だけにし、Validation の番号は付けない。

### Resolution

「決めること」の5項目全てが「既存の sqlglot パース以外、追加の構文検査は行わない」に収束した。

| 決定 | 結論 |
| --- | --- |
| 真偽値であることの検査 | しない |
| サブクエリの許可 | 許容する |
| DDL / DML・関数呼び出しの制限 | 追加しない |
| `having: {kind: sql}` の集約関数検査 | 追加しない |
| 検査の記載場所 | `segment-spec.md` の Escape Hatches Important Notes に要点のみ追記する。Validation への番号付与はしない |

理由は次のとおりである。

1. 真偽値検査を追加すると、`segment-spec.md` の Escape Hatches が明記する「意味・型は検査しない」と矛盾する。文言は変えないため、検査も追加しない。
2. 「サブクエリを許すと `population_key` の不変条件の外側で集合演算ができる」というチケット冒頭の懸念は誤りだった。`MEMBER_ID IN (SELECT MEMBER_ID FROM other_table)` は `in` 演算であり、`population_key` の不変条件（等値比較と `in` 以外の演算を受けない）に違反しない。
3. サブクエリの実害は別にある。サブクエリは新しい `FROM` 句を持てるため、semantic model が宣言していない任意テーブルを読み取れる。地の文直書きの誤用（T8 述語エスケープハッチの名前解決を決める（TASK-63） が実行時エラーに委ねた）と違い、構文的にも実行時にも成功してしまう。それでも、エスケープハッチの利用者はすでに生 SQL を書ける前提であるため、この読み取りも利用者の権限の内と見なし、許容する。
4. DDL / DML・複数文は `parse_one(expr, into=exp.Condition)` がすでに `ParseError` で拒否する。関数呼び出しを追加で制限すべき具体的な実害は見つからなかった。
5. `having: {kind: sql}` は集約完了後の `GROUP BY` を伴う `SELECT` の内側で評価される（T9 Having エスケープハッチの評価位置を決める（TASK-64） の決定）。集約されていない列を参照すると `GROUP BY` 違反になり、DB のコンパイルエラーに委ねられる。

前提の一覧は次のとおりである。

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `population_key` は等値比較と `in` 以外の演算を受けない | `semantic-model.md` の Population key 節 | 未検査。仕様文書の記述のみ |
| `parse_one(expr, into=exp.Condition)` は `SELECT` 文・複数文を `ParseError` で落とす | R3 sqlglot による正規化と golden 比較の実際を調べる（TASK-5） の Resolution。sqlglot 30.18.0 で実測 | 未検査。pickset-cdp 自身の継続的な検査ではなく、単発の実測である |
| 地の文直書きの誤用は実行時エラーに委ねる | `segment-spec.md` の Escape Hatches Important Notes | 検証しないと明記されている |
| `GROUP BY` されていない列の参照はコンパイルエラーになる | どの文書にも書かれていない | 未検査。SQL標準の一般知識による推論 |
<!-- SECTION:FINAL_SUMMARY:END -->
