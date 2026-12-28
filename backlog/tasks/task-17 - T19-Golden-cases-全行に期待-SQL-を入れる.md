---
id: TASK-17
title: T19 Golden cases 全行に期待 SQL を入れる
status: Done
assignee:
  - '@t.kodama@datumstudio.jp'
created_date: '2026-12-26T18:16:21Z'
updated_date: '2026-12-26T18:42:30Z'
field_updated_at:
  labels: '2026-12-26T18:38:56.802Z'
  content: '2026-12-26T18:42:07.183Z'
  assignee: '2026-12-26T18:42:30.765Z'
labels:
  - wayfinder:task`（HITL）
milestone: m-3
dependencies:
  - TASK-14
  - TASK-16
  - TASK-13
references:
  - テストケースと-golden
decisions:
  - decision-94
  - decision-95
  - decision-96
  - decision-97
ordinal: 17000
workflow_history:
  - at: '2026-12-26T18:16:22Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`test-cases.md` の Golden cases 全行に期待 SQL を入れる。このマップの目的地である。

やること:

- 各 Golden ケースの入力 YAML を完全な形で書く。現行は「要点のみ記載」になっている
- `sql-generation.md` の正規形に従って期待 SQL を書く
- 期待 SQL の置き場所は T15 golden 比較の手順を決める（TASK-13） の決定に従う（表セルか別ファイルか）
- 期待 SQL が sqlglot でパースできることを、使い捨てスクリプトで検算する。可能なら DuckDB でも実行する
- `test-cases.md` 冒頭の但し書きを書き換える。現在は「期待する生成 SQL 文字列は `sql-generation.md` と `output-contract.md` が未執筆のため、まだ書けない」と書かれている。`output-contract.md` は Out of scope なので、出力列の最終形が未確定であることだけを残す

---
元ファイル: `docs/wayfinder/tickets/T19-fill-expected-sql.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 各 Golden ケースの入力YAMLを完全な形で書く
- [x] #2 sql-generation.md の正規形に従って期待SQLを書く
- [x] #3 期待SQLをT15の決定した場所に置く
- [x] #4 期待SQLを sqlglot でパースし、DuckDB でも実行して検算する
- [x] #5 test-cases.md 冒頭の但し書きを書き換える
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

全 Golden case に入力YAMLと期待SQLを入れた。

- G15b を追加した。G5 はG11に含まれるので単独ファイルを持たない。
- 識別子ハッシュは使い捨てスクリプトで計算した。スクリプトは commit していない。
- qualify に渡す直前に引用符を外すと、識別子が小文字になる。
- 37件がDuckDB 1.5.5でエラーなく実行できた。
- 日付境界専用の fixtures は作らず、1ファイルにした。

### Resolution

**Golden case 36行（`G1`〜`G36`。実ファイルは37件、`G15`を`offset:0`/`offset:7`の2パターンに分けて`G15b`を追加し、`G5`は`G11`に内包されるため単独ファイルを持たない）全てに、完全な入力YAMLと期待SQLを入れた。**

- 入力YAML: `docs/test-plan/golden/<ID>.yaml`
- 期待SQL: `docs/test-plan/golden/<ID>.sql`（T15（TASK-13）決定3の配置）
- `test-cases.md`の「3. Golden cases」表を、`set_expression`要点の直書きから上記2ファイルへのリンクに差し替えた
- `test-cases.md`冒頭の但し書きを、Golden caseが期待SQLを持つことを前提にした文言に書き換えた。`output-contract.md`がOut of scopeで出力列の最終形が未確定である点だけを残した

#### 1. 識別子ハッシュは使い捨てスクリプトで計算した

T7（TASK-62）の命名規則は`sha256`ベースの内容決定的ハッシュを要求するが、手計算では正しい値を出せない。スクラッチパッドにPythonスクリプト（`naming.py` / `build.py`）を作り、36件分のSQLを組み立てて検算した。このスクリプトはリポジトリにコミットしていない（マップのNotesが実装コードをスコープ外としているため。使い捨てのテスト構築ツールであり、コンパイラそのものではない）。

作業中に`sql-generation.md`の「識別子」節の欠け（ハッシュ入力の正規化が書かれていない）を見つけた。T16（TASK-14）をreopenし、`key_<物理列名>_<hash6>`と`<集約関数>_<物理列名>_<hash6>`の正規化（本文の例`key_MEMBER_ID_281814`・`count_RENTAL_ID_616e21`が実際にこの正規化から計算された値と一致することを確認した）を正典として書き足し、再度closeした。`a_<hash8>`・`s_<attr|agg>_<hash8>`の正規化は規範化できず、欠けとして残した（T16 Addendum参照）。

#### 2. `qualify`に渡す前に識別子を引用しないことが必須だった

T15（TASK-13）は「ANSI dialectの識別子正規化戦略はLOWERCASEなので、golden file上の識別子は全部小文字で描画される」と決定していたが、本チケットの検算で、**渡すSQL文字列側で識別子を二重引用符で引用していると、この小文字化が働かない**ことを実測した。SQL標準の「引用済み識別子は大小文字を区別し、正規化の対象にならない」という一般的な挙動どおりである。

対処: `naming.py`が返す識別子は引用しない生の文字列にし、`sql-generation.md`の正規形どおりに二重引用符を書いた中間SQLは、`qualify`に渡す直前に引用符を全て取り除いてから渡す。この2ステップ（中間SQLは引用符つきで人間が読みやすい形にする／`qualify`には引用符を剥がして渡す）を経て初めて、T15（TASK-13）が決定した「全部小文字」のgolden fileが得られる。

#### 3. モデルの穴を2つ追加で見つけ、T17をreopenして補った

- Havingエスケープハッチ（G19）を`fact_rental_lines`（多段キー解決が要るデータセット）に置く際、`sql-generation.md`の例が想定する単純な1ホップの型では書けないことが分かった。データセット自体はT17で既に用意済みだったため、モデルの追加は不要だった（既存の多段キー解決の仕組みを使うだけで済んだ）
- 述語エスケープハッチG18が参照していた`{{ RENTAL_AT }}`という field は、どのデータセットにも存在しない誤りだった（T17以前から`test-cases.md`にあった古い記述）。`{{ fact_rental_progress.RENTAL_DATE }}`（到達列タグ）に修正した。到達列タグを使うPredicate Expressionエスケープハッチの実例が無かったので、この修正はその実例にもなる

#### 4. DuckDBでの検算

`docs/test-plan/fixtures/`に`schema.sql`（semantic modelから書き起こしたDDL）と`data-common.sql`（共有テストデータ）を作った。T15（TASK-13）決定5が想定していた日付境界ケース専用ファイル（`data-g14.sql`等）は作らず、`CURRENT_DATE`相対のSQL式で1ファイルに統一した。日付境界の実データが要る値はハードコードの絶対日付（`2026-08-13`前後）で扱った。

37件全てDuckDB（`duckdb` 1.5.5、`uv pip install`で`work/.venv`に追加）で構文エラー・名前解決エラーなく実行できることを確認した。実行結果は次の観点で確認した。

- 全件が「常に空」でも「常に全件」でもない、意味のある部分集合を返すこと（フィクスチャデータをこの目的のために作った）
- 個別に手で追跡できるもの（例: `G29`は`fact_rental_lines`に3明細を持つ`M0001000`のみを返す、`G8`は365日20回以上かつ30日0回の`M0000200`のみを返す）は実際にそう返ることを確認した
- `G19`/`G19b`は、フィクスチャ上どの会員も5作品の異なるタイトルに達しないため、両方0件になる。これは`default_value`宣言時/未宣言時の**SQL文字列の違い**（`WHERE a0.flag`か`WHERE COALESCE(a0.flag, FALSE)`か）を確認するためのケースであり、結果行の違いを示すケースではない（`>=`のようなしきい値条件では、0行キーの`flag`は宣言の有無に関わらずどちらも偽になるため、行の違いは原理的に生じない）。この点は`test-cases.md`には書いていない（期待SQLの正しさの説明であり、テスト計画自体の記述ではないため）

`.duckdb`バイナリはコミットしない（T15（TASK-13）決定5どおり）。

#### 5. 文書の改修

| 文書 | 改修内容 |
| --- | --- |
| `docs/test-plan/test-cases.md` | 冒頭の但し書き、「3. Golden cases」表（リンク形式に変更、`G15b`追加）を改修 |
| `docs/test-plan/golden/*.yaml`, `*.sql` | 新設（37件×2） |
| `docs/test-plan/fixtures/schema.sql`, `data-common.sql` | 新設 |
| `docs/spec/sql-generation.md` | 「識別子」節にハッシュ入力の正規化を追記（T16（TASK-14）のAddendum） |

#### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `sha256("MEMBER_ID")`の先頭6桁は`281814`である | 本チケットでの実測（`hashlib`） | 検査で保証される（計算結果を直接確認した） |
| `sha256("COUNT(RENTAL_ID)")`の先頭6桁は`616e21`である | 本チケットでの実測 | 検査で保証される（計算結果を直接確認した） |
| 引用済み識別子はsqlglotの`qualify`による大小文字正規化の対象にならない | 本チケットでの実測（引用あり/無しの2パターンを比較） | 未検査。sqlglot 30.19.0での単発の実測。将来のバージョンで挙動が変わる可能性がある |
| `a_<hash8>`（事前集約サブクエリ）・サブセグメントのCTE名のハッシュ入力の正規化は`sql-generation.md`のどこにも定義されていない | `sql-generation.md`「識別子」節を直接確認した | 検査で保証される（本文を直接確認した） |
| DuckDB 1.5.5で37件全てが構文・名前解決エラーなく実行できる | 本チケットでの実測 | 検査で保証される（実行結果を直接確認した） |
<!-- SECTION:FINAL_SUMMARY:END -->
