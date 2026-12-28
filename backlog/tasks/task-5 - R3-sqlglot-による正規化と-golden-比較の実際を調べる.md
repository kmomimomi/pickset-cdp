---
id: TASK-5
title: R3 sqlglot による正規化と golden 比較の実際を調べる
status: Done
assignee: []
created_date: '2026-12-26T18:16:13Z'
updated_date: '2026-12-26T18:41:59Z'
field_updated_at:
  labels: '2026-12-26T18:38:49.370Z'
  content: '2026-12-26T18:41:59.901Z'
labels:
  - wayfinder:research`（AFK）
milestone: m-3
dependencies: []
references:
  - テストケースと-golden
  - 仕様書
documentation:
  - docs/wayfinder/research/R3-sqlglot.md
decisions:
  - decision-5
ordinal: 5000
workflow_history:
  - at: '2026-12-26T18:16:13Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
- 成果物: `docs/wayfinder/research/R3-sqlglot.md`

### Question

`test-cases.md` は「golden file の比較は sqlglot で正規化してから行う」と書いている。ただし具体的な手順が決まっていない。また `segment-spec.md` は「エスケープハッチの断片も sqlglot でパースされる」と書いている。sqlglot で実際に何ができるかを確かめる。

知りたいこと:

1. パース / 生成の API と、`dialect` 指定の実際（`read` と `write` の使い分け）
2. 正規化に使える機能 ── `sqlglot.optimizer`（`qualify`、`normalize`、`canonicalize`）、`sqlglot.diff`、`expression.sql(pretty=...)`、`identify=True`
3. 識別子の大文字小文字・引用の正規化の挙動
4. 真偽値の**断片**（`WHERE` 句だけ、`HAVING` 句だけ）をパースする方法と、構文エラーの出方
5. サポートする dialect の一覧と、`ILIKE` / `INTERVAL` / `EXCEPT` の描画差
6. golden 比較に使うべき API の推奨（文字列一致か AST 一致か）

可能ならローカルに sqlglot を入れて実際に動かし、バージョンを記録する（使い捨てスクリプトはスクラッチパッドに置く）。`git` は触らない。

---
元ファイル: `docs/wayfinder/tickets/R3-sqlglot-normalization.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 パースと生成の API、dialect 指定の使い方を調べる
- [x] #2 正規化に使える sqlglot の機能を調べる
- [x] #3 識別子の大文字小文字と引用の正規化の挙動を調べる
- [x] #4 真偽値の断片をパースする方法と構文エラーの出方を調べる
- [x] #5 対応 dialect と ILIKE / INTERVAL / EXCEPT の描画差を調べる
- [x] #6 golden 比較を文字列一致と AST 一致のどちらにするか推奨を出す
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

golden 比較は、sqlglot で正規化した SQL の文字列一致を推奨する。

- 手順は `parse_one` → `qualify` → `.sql(pretty=True, ...)` である。2 回掛けても結果は変わらない。
- `optimizer.simplify` は使わない。`a OR TRUE` で `WHERE` 節が丸ごと消える。
- snowflake で正規化すると、大文字の物理名が semantic model の記述と一致する。
- `into=exp.Condition` は真偽値かどうかを検査しない。検査範囲は T20 で決める。
- DuckDB の `EXPLAIN` が通っても、他の dialect で妥当とは限らない。

### Resolution

成果物: `docs/wayfinder/research/R3-sqlglot.md`（695 行）。sqlglot **30.18.0** / duckdb 1.5.5 / Python 3.14.4 で実際に動かして検証済み。

分かったことの要点:

1. **golden 比較の手順は確定できる形になった。** `parse_one(read=D)` → `qualify(validate_qualify_columns=False, quote_identifiers=False)` → `.sql(dialect=D, pretty=True, comments=False, normalize_functions="upper")` の**文字列一致**が推奨。この変換は冪等である（2 回掛けても不変）。そのため golden file には正規化後の出力をそのまま保存できる。吸収されるのは識別子の大小・引用・`AS` の補完・`GROUP BY` 序数・`INTERVAL` 表記・関数名の大小・インデント。吸収されないのは述語の左右入れ替え・`AND` / `OR` 項の順序・余分な括弧・CTE 名。
2. **`optimizer.simplify` は使ってはいけない。** 述語の順序まで正規化してくれる点は魅力だが、`a OR TRUE` のときに `WHERE` 節をまるごと削除するところまで書き換えてしまう。
3. **正規化 dialect の選択が golden file の見た目を直接決める。** `snowflake` は識別子を `UPPERCASE` に寄せる。`duckdb` / `postgres` / `trino` は小文字に寄せる。pickset-cdp の物理名は `MEMBER_ID` のように大文字である。そのため **snowflake で正規化すると semantic model の記述と見た目が一致する**。描画差は次のとおり。

   | 構文差 | 内容 |
   | --- | --- |
   | `INTERVAL` の表記 | `INTERVAL '30' DAY`（duckdb / bigquery / trino）対 `INTERVAL '30 DAY'`（postgres / snowflake） |
   | `INTERSECT` | `INTERSECT` 対 `INTERSECT DISTINCT`（bigquery） |
   | `ILIKE` | `LOWER(x) LIKE LOWER(y)` への展開（bigquery / trino / mysql / oracle） |

4. **エスケープハッチ断片は `parse_one(expr, into=exp.Condition, read=D)` でパースできる。** ただし `into=exp.Condition` は真偽値であることを検査しない ── `AGE_GROUP` や `1` のような非真偽値も、`IN (SELECT ...)` のようなサブクエリも通る。構文エラー（`SELECT 1`、`; DROP TABLE t`）は `ParseError` で落ちる。
5. **DuckDB で `EXPLAIN` を使えば、実行せずに構文＋名前解決を検算できる。** ただし sqlglot が無警告で壊れた SQL を吐く dialect がある（`tsql` の `GETDATE() - INTERVAL '30' DAY`）。そのため DuckDB を通ったことは「その dialect で妥当」の証明にはならない。

新たに浮上した論点は T20 エスケープハッチ断片の構文検査の範囲を決める（TASK-19） に切り出した。sqlglot のバージョン pin の粒度は T15 golden 比較の手順を決める（TASK-13） で扱う。
<!-- SECTION:FINAL_SUMMARY:END -->
