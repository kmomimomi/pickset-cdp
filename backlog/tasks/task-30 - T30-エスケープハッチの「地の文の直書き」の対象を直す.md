---
id: TASK-30
title: T30 エスケープハッチの「地の文の直書き」の対象を直す
status: Done
assignee:
  - '@t.kodama@datumstudio.jp'
created_date: '2026-12-26T18:16:30Z'
updated_date: '2026-12-26T18:42:35Z'
field_updated_at:
  labels: '2026-12-26T18:39:01.104Z'
  content: '2026-12-26T18:42:11.388Z'
  assignee: '2026-12-26T18:42:35.090Z'
labels:
  - wayfinder:task`（HITL。文言をユーザーに確かめる）
milestone: m-1
dependencies: []
references:
  - 仕様書
  - テストケースと-golden
  - renderer
decisions:
  - decision-129
  - decision-130
  - decision-131
  - decision-132
  - decision-133
ordinal: 30000
workflow_history:
  - at: '2026-12-26T18:16:31Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`segment-spec.md` の Escape Hatches は「地の文で列名を直書きすることは想定しない」と書いている。`sql-generation.md` の「述語エスケープハッチ」節も同じである。ところが、書けない形を逃がす正規の方法は、自前の `FROM` を持つサブクエリの中で列名を直書きする。この注記の対象から、サブクエリの中の列をどう外すか。

### 背景

`docs/guide/authoring.md` の「書けない形と逃がし方」は、3 つの逃がし方を載せている。どれもサブクエリの中で列名を直書きする。

```yaml
# 3 品以上入っている注文を 5 件以上した会員（二段集約）
kind: aggregate_subsegment
dataset: fact_orders
where:
  kind: sql
  expression: >-
    (SELECT SUM(l.QTY) FROM warehouse.fact_order_lines AS l
     WHERE l.ORDER_ID = {{ ORDER_ID }}) >= 3
having: {kind: metric, name: order_count, op: gte, value: 5}
```

```yaml
# 配送済みの注文について、買った点数の合計が 3 以上の会員（メトリックと述語が別々の子を要る形）
kind: aggregate_subsegment
dataset: fact_order_lines
where:
  kind: sql
  expression: >-
    EXISTS (SELECT 1 FROM warehouse.fact_shipments AS s
            WHERE s.ORDER_ID = {{ ORDER_ID }} AND s.STATUS = 'delivered')
having: {kind: metric, name: item_count, op: gte, value: 3}
```

```yaml
# 配送日より後に追加された明細を含む注文をした会員（経路が分かれた先の 2 つのデータセット）
kind: aggregate_subsegment
dataset: fact_orders
where:
  kind: sql
  expression: >-
    EXISTS (SELECT 1 FROM warehouse.fact_order_lines AS l
            JOIN warehouse.fact_shipments AS s ON s.ORDER_ID = l.ORDER_ID
            WHERE l.ORDER_ID = {{ ORDER_ID }} AND l.SALES_DATE > s.SHIPPED_DATE)
having: {kind: metric, name: order_count, op: gte, value: 1}
```

サブクエリの中で使う名前は、`FROM` のテーブルが `source`、列が `expression`（物理列名）である。field の `name` ではない。`name: QUANTITY`、`expression: QTY` のモデルでは、サブクエリに `l.QUANTITY` と書くと compile は通る。DuckDB の実行で `Binder Error` になる。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 地の文の直書きは想定しない | `segment-spec.md` Escape Hatches、`sql-generation.md` 述語エスケープハッチ | **検証しないと明記されている** |
| サブクエリに field の `name` を書くと compile は通り、実行で落ちる | T24（TASK-23） の Resolution 4。DuckDB で実行した | **未検査。** DuckDB でだけ確かめた |

### やること

1. 2 つの仕様書の注記を直す。直書きを想定しないのは「外側のクエリの列」であり、自前の `FROM` を持つサブクエリの中の物理名は対象外、と書き分ける。
2. サブクエリの中では `source` と `expression` を使う、と仕様に書くかを決める。同じ Important Notes の先頭には、既に「中身は物理名であり dialect 固有である」（`segment-spec.md` 388 行目）がある。この行を詳しくするか、別の行を足すかを決める。
3. `having: {kind: sql}` の中のサブクエリも対象にするかを決める。`segment-spec.md` の注記は having にもかかる。`sql-generation.md` の注記は「述語エスケープハッチ」節にしか無い。
4. `docs/guide/authoring.md` の名前の出どころの表と食い違わないことを確かめる。

---
元ファイル: `docs/wayfinder/tickets/T30-escape-hatch-subquery-columns.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 2 つの仕様書の注記を直し、直書きを想定しない対象（外側のクエリの列）とサブクエリ内の物理名を書き分ける
- [x] #2 サブクエリの中では source と expression を使うと仕様に書くか決める（既存の行を詳しくする / 別の行を足す）
- [x] #3 having: {kind: sql} の中のサブクエリも対象にするか決める
- [x] #4 authoring.md の名前の出どころの表と食い違わないことを確かめる
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

直書きを想定しないのは、コンパイラが組み立てた `FROM` / `JOIN` の列だけにした。

- 自前の `FROM` を持つサブクエリの中は、物理名（`source` と `expression`）で書く。
- where と having の両方に適用する。
- `source` と `expression` は別の行にした。「物理名であり dialect 固有」の行は、式全体の話だからである。
- golden（G18b、G19c）と DuckDB のテストを足した。

ガイドは変更していない。

### Resolution

**直書きを想定しないのは、コンパイラが組み立てた `FROM` / `JOIN` の列だけにした。** 自前の `FROM` を持つサブクエリの中は物理名で書く。where と having の両方に適用する。

#### 決定 1: 注記の対象を書き分ける

`segment-spec.md` の Escape Hatches の Important Notes を、1 行から 2 行にした。

```markdown
<!-- before -->
- **地の文で列名を直書きすることは想定しない。** 直書きした列がその時点の `FROM` / `JOIN` に存在しなければ実行時エラーになる。誤用として扱い、検査は追加しない
```

```markdown
<!-- after -->
- **コンパイラが組み立てた `FROM` / `JOIN` の列は、タグで書く。** タグを使わずに直書きすることは想定しない。直書きした列がその時点の `FROM` / `JOIN` に存在しなければ実行時エラーになる。誤用として扱い、検査は追加しない
- **自前の `FROM` を持つサブクエリの中は、物理名で書く。** テーブルはデータセットの `source`、列は field の `expression` である。field の `name` ではない。サブクエリから外側の列を参照するときはタグで書く
```

「地の文」という語は外した。タグの外側すべてを指すので、サブクエリの中も含んでしまう。

#### 決定 2: `source` と `expression` は新しい 2 行目に書く

「中身は物理名であり dialect 固有である」の行には足さない。この行は、関数名や型名も含めた式全体の話である。

#### 決定 3: having のサブクエリも対象にする

`sql-generation.md` の注記を「述語エスケープハッチ」の小節から、「エスケープハッチの挿入位置」の節の冒頭へ移した。冒頭に「この節の規則は、述語エスケープハッチとHavingエスケープハッチの両方に適用する」と書いた。`segment-spec.md` の Important Notes は、もとから両方の位置にかかる。

#### 決定 4: `sql-generation.md` の `JOIN` の文は残す

「タグを経由しない列参照は、コンパイラがその存在を認識できないため、必要な`JOIN`/`EXISTS`が導出されない」は、コンパイラの振る舞いの記述として残した。対象の書き分けだけを決定 1 に揃えた。

#### 決定 5: golden とテストの両方を足す

golden は生成 SQL の形を固定する。テストは `name` と `expression` の違いが実行に効くことを確かめる。golden のモデル（`tests/fixtures/semantic_model.yaml`）は全 field で `name` と `expression` が同じなので、golden だけでは名前の違いを確かめられない。

| 追加したもの | 入力 | 固定したこと |
| --- | --- | --- |
| G18b（`tests/golden/G18b.yaml`） | where に `(SELECT COUNT(l.LINE_ID) FROM warehouse.fact_rental_lines AS l WHERE l.RENTAL_ID = {{ RENTAL_ID }}) >= 3`、having に `rental_count >= 2` | タグだけが `"s_agg_6d628804_main"."RENTAL_ID"` に展開され、サブクエリの中は書き換わらない |
| G19c（`tests/golden/G19c.yaml`） | having に `COUNT(DISTINCT {{ TITLE_ID }}) >= (SELECT COUNT(t.TITLE_ID) FROM warehouse.dim_titles AS t WHERE t.CATEGORY = 'DVD')` | 同上。サブクエリは `flag_TITLE_ID` 列の式の中に残る |
| `tests/test_duckdb.py` の 6 ケース | 通販モデルの `fact_order_lines.QTY` を `name: QUANTITY`、`expression: QTY` にしたモデル | 下の表 |

テストの 6 ケースは、本セッションで HEAD 1e87ed9 を DuckDB で実行した結果をそのまま固定した。

| 書いた場所 | 書いた名前 | compile | DuckDB で実行 |
| --- | --- | --- | --- |
| where のサブクエリの中 | `l.QUANTITY`（`name`） | 通る | `Binder Error: Referenced table "l" not found!` |
| where のサブクエリの中 | `l.QTY`（`expression`） | 通る | 通る |
| having のサブクエリの中 | `l.QUANTITY`（`name`） | 通る | `Binder Error: Referenced table "l" not found!` |
| having のサブクエリの中 | `l.QTY`（`expression`） | 通る | 通る |
| 外側の列、タグなし | `QUANTITY`（`name`） | 通る | `Binder Error: Referenced column "QUANTITY" not found in FROM clause!` |
| 外側の列、タグなし | `QTY`（`expression`） | 通る | 通る |

サブクエリに `name` を書いたときのエラーは「テーブル `l` が無い」であり、列名は出ない。外側の列をタグなしで `QTY` と書いた形は、生成 SQL が `WHERE "QTY" >= 2` になり、別名が付かない。`QTY` を持つテーブルが `FROM` / `JOIN` に 1 つしか無いので解決できた。決定 1 の「想定しない」はこの形を指す。テストは、タグの外側が書き換わらないことを確かめるために置いた。

#### ガイドとの照合

`docs/guide/authoring.md`「書けない形と逃がし方」の名前の出どころの表（3 行）は、決定 1 の 2 行目と一致する。ガイドは変更していない。

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| タグの外側の文字列は書き換えない | `src/pickset/compile/renderer.py` の `_expand_tags`。G18b・G19c | **検査で保証される。** golden の比較で固定した |
| サブクエリに field の `name` を書くと compile は通り、実行で落ちる。where と having の両方で同じ | `tests/test_duckdb.py` の `test_escape_hatch_outside_tags_fails_at_run_time_with_field_name` | **検査で保証される。** ただし DuckDB でだけ確かめている |
| field の `expression` は物理列名、データセットの `source` は物理テーブル | `semantic-model.md` の Datasets 節と Fields 節 | **未検査。** 物理名であることを確かめる検査は無い |
<!-- SECTION:FINAL_SUMMARY:END -->
