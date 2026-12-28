---
id: TASK-13
title: T15 golden 比較の手順を決める
status: Done
assignee:
  - '@t.kodama@datumstudio.jp'
created_date: '2026-12-26T18:16:18Z'
updated_date: '2026-12-26T18:42:29Z'
field_updated_at:
  labels: '2026-12-26T18:38:55.216Z'
  content: '2026-12-26T18:42:05.644Z'
  assignee: '2026-12-26T18:42:29.665Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-5
  - TASK-61
references:
  - テストケースと-golden
decisions:
  - decision-86
  - decision-87
  - decision-88
  - decision-89
  - decision-90
ordinal: 13000
workflow_history:
  - at: '2026-12-26T18:16:19Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`test-cases.md` の「golden file の比較は sqlglot で正規化してから行う」を、実行できる手順まで具体化する。

決めること:

- 正規化と比較の手順。R3 sqlglot による正規化と golden 比較の実際を調べる（TASK-5） が推奨案を検証済みである（`parse_one` → `qualify` → 再生成 → 文字列一致）。この案を採るか、AST 比較にするか
- 何を無視して何を差分とみなすか。R3 の推奨案では、識別子の大小・引用・`AS` の補完・`INTERVAL` 表記・インデントが吸収され、述語の左右入れ替えと `AND` / `OR` 項の順序は吸収されない。後者を吸収しないなら、正規形の側で項の順序を決める必要がある
- 期待 SQL を `test-cases.md` の表セルに書くか、別ファイルに置いてリンクするか。表セルに長い SQL は入らない
- sqlglot のバージョンをどう固定するか。R3 は 30.18.0 で検証しており、`qualify` の出力形はバージョンで変わりうる
- 実装がまだ無い状態で期待 SQL の妥当性をどう検算するか。sqlglot でパースが通ることの確認と、DuckDB の `EXPLAIN` で構文と名前解決を確認する方法がある

---
元ファイル: `docs/wayfinder/tickets/T15-golden-comparison.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 文字列一致とAST比較のどちらで golden を比較するかと、その手順を決める
- [x] #2 無視する差分と検出する差分を決め、AND / OR の項の順序を決める
- [x] #3 期待SQLの置き場所を決める
- [x] #4 sqlglot のバージョンの固定方法を決める
- [x] #5 実装がない状態で期待SQLを検算する方法を決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

golden比較は sqlglot の parse_one、qualify、再生成の後の文字列一致にする。

- simplify は使わない。WHERE節を削除するなど破壊的な書き換えがある。
- AST比較は採らない。判定が同じで、文字列のほうが差分を読める。
- AND / OR は YAML の宣言順で描く。
- 期待SQLは表セルに収まらないので、別ファイルに置く。
- 検算は sqlglot のパース、DuckDB の EXPLAIN、実行結果の3段階にする。Snowflake は使わない。

### Resolution

**golden 比較は `parse_one` → `qualify(dialect="", validate_qualify_columns=False, quote_identifiers=True)` → `.sql(dialect="", pretty=True, comments=False, normalize_functions="upper")` による文字列一致とする。** `simplify` や AST 比較は採用しない。

#### 決定1: 正規化・比較の方式

| 決定 | 結論 | 理由 |
| --- | --- | --- |
| 比較方式 | 文字列一致（`qualify` のみ） | AST 一致（`==`）と全実測ケースで同じ判定になる（R3 実測）。文字列一致は失敗時に `difflib.unified_diff` で読める差分を出せる |
| `simplify` の使用 | 使わない | `a OR TRUE` で `WHERE` 節を丸ごと削除するなど、破壊的な書き換えを伴う（R3 実測） |
| 正規化 dialect | ANSI（`dialect=""`） | T6 が正規形の dialect を ANSI に確定済み。golden 比較の dialect も同じに揃える。二つの dialect を使い分ける理由が無い |
| `quote_identifiers` | `True` | T7 が「識別子は常に二重引用符で引用する」と確定済み。golden file の見た目を実際の生成 SQL と一致させる |

ANSI dialect の識別子正規化戦略は `LOWERCASE` である（本チケットで sqlglot 30.18.0 により実測）。そのため golden file 上の識別子は、物理名の大小文字（`MEMBER_ID` 等）に関わらず全部小文字で描画される。この見た目の変化は、この決定の直接の結果として受け入れる。

#### 決定2: 吸収しない差分と `AND` / `OR` 項の順序

`qualify` のみの正規化は、次を吸収しない。

- 述語の左右入れ替え（`x = 1` と `1 = x`）
- `AND` / `OR` 項の順序
- 余分な括弧
- CTE 名・内部エイリアス名の違い

これらは意図的に不一致として検出したい対象である（R3 実測）。

`AND` / `OR` 項の順序は、生成 SQL 側で「YAML の宣言順のまま描画する」を採用する。T10 が集合式の内部ノードに採用した「書かれた順のまま連結し、正規化しない」という原則を、述語の `and` / `or` にも適用するだけである。sqlglot の `qualify` と `exp.and_` による AST 合成は、どちらも入力の順序をそのまま保持して出力することを実測で確認した（下記「実測結果」）。

この規則は T16（`sql-generation.md` 執筆）への申し送り事項とする。

#### 決定3: 期待 SQL の置き場所

表セルには置かず、別ファイルに置く。qualify 後の SQL は複数行になり（決定1）、G8・G10 のような複雑なケースは表セルに収まらない。

```
docs/test-plan/
  golden/
    G1.sql ... G24.sql, G19b.sql   # ケースIDそのままのファイル名。qualify 後の正規化済み文字列をそのまま置く（冪等なので再正規化しても変わらない）
```

G5 のように単独の SQL を持たず他ケース（G11）に内包されるケースは、ファイルを作らず `test-cases.md` 側の注記のみとする。

#### 決定4: sqlglot のバージョン固定

このマップは実装コード（Python / sqlglot のコンパイラ）をスコープに含まない。リポジトリを確認したところ、Python の依存を固定する仕組み（`pyproject.toml` / `requirements.txt` / `uv.lock`）はどこにも無い。バージョン固定は、実行可能な固定ファイルを作らず、文書内の注記に留める。

`test-cases.md` 冒頭の golden 比較に関する記述に「sqlglot 30.18.0 で検証済み。マイナーバージョンが変わったら `qualify` の出力形を再確認すること」を追記する。

R3 は sqlglot 30.18.0 で検証した。本チケットの作業時点で `work/.venv` には 30.19.0 が入っており、ピン留めなしで版ズレが既に起きていることを確認した。同一の題材 SQL で両バージョンの `qualify` 出力を比較したが、差は見られなかった（実害は今回未観測。ただし出力形が版に依存し得ることの傍証として、注記の必要性は変わらない）。

#### 決定5: 実装が無い状態での期待 SQL の検算

sqlglot パース・DuckDB `EXPLAIN`・実データを使った実行結果確認の3段階を、全 Golden case に必須とする。

| 段階 | 確認すること |
| --- | --- |
| sqlglot パース | 構文として正しいか |
| DuckDB `EXPLAIN` | 名前解決まで通るか |
| 実行結果 | 意図した行（`population_key` の集合）が選ばれるか。JOIN 種別の誤り・演算子の向きの誤りなど、`EXPLAIN` では検出できないロジックの誤りを検出する |

実行環境は DuckDB のみとする（ローカルファイル、`:memory:` ではない）。Snowflake は使わない。T6 が「実在する投入先 warehouse は未定」として ANSI dialect を選んだ判断と揃えるためであり、特定 dialect で検算すると dialect 固有の描画に検算結果が引きずられる。

テストデータの配置:

```
docs/test-plan/
  fixtures/
    schema.sql              # semantic model から書き起こした DDL
    data-common.sql         # 大半のケースが共有するテストデータ
    data-g14.sql, data-g21.sql, ...  # CURRENT_DATE 相対の日付境界を持つケース専用データ
```

`.duckdb` バイナリファイルは commit しない。T19 が検算のたびにローカルで作る使い捨て成果物とする。

fan-out 非検知（T21）とエスケープハッチの意味検査対象外（`segment-spec.md`）は、いずれも既存の設計判断である。このテストデータの限界として `test-cases.md` に書き足すことは検討したが、やめた。層が違う話を同じ注記に混ぜると、既存の設計判断がテスト手法の欠陥であるかのように読めてしまうためである。

#### 実測結果

sqlglot 30.18.0 / 30.19.0、duckdb 1.5.5、Python 3.14.4（`<scratchpad>/ansi_check.py`）と Python 3.12（`work/.venv`）で確認した。

- ANSI dialect（`dialect=""`）の `NORMALIZATION_STRATEGY` は `LOWERCASE`
- `qualify(dialect="", quote_identifiers=False)` に掛けると、`MEMBER_ID` と `member_id` は同一の正規化結果になる（case の吸収は機能する）
- `WHERE x = 1 AND y = 2` を `qualify` に掛けても項の順序は変わらない。`exp.and_(a, b, c)` と `exp.and_(c, a, b)` は、それぞれ渡した順序のまま `.sql()` に反映される
- sqlglot 30.18.0 と 30.19.0 で、R3 の題材 SQL に対する `qualify` 出力に差は見られなかった

#### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| ANSI dialect の識別子正規化戦略は `LOWERCASE` | 本チケットの実測（sqlglot 30.18.0） | 未検査。単発の実測。sqlglot のバージョンが変わると変わりうる |
| `qualify` は `AND` / `OR` 項の順序を並べ替えない | R3 実測 + 本チケットの `exp.and_` 実測 | 未検査。単発の実測。sqlglot の内部実装に依存し、将来のバージョンで変わりうる |
| リポジトリに Python の依存を固定するファイルが無い | 本チケットで `find` により確認 | **未検査。** 継続的な検査機構ではなく、本チケット作業時点の一度限りの手動確認。ファイルが後から追加されても検知する仕組みは無い |
| `work/.venv` の sqlglot は 30.19.0 である | 本チケットで `pip list` 相当の確認により確認 | **未検査。** 同上。一度限りの手動確認であり、`work/.venv` はいつでも変わりうる |

#### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| T16 | golden 比較の正規化関数（決定1）、`AND` / `OR` 項の宣言順描画規則（決定2）、期待 SQL のファイル配置（決定3）、sqlglot バージョン注記の文言（決定4）を `sql-generation.md` に反映する |
| T19 | 期待 SQL のファイル配置規則（決定3）、検算3段階と DuckDB fixtures の配置（決定5）に従って作業する |
<!-- SECTION:FINAL_SUMMARY:END -->
