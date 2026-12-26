---
id: TASK-23
title: T24 セグメントを書く人向けの利用ガイドを執筆する
status: Done
assignee: []
created_date: '2026-12-26T18:16:25Z'
updated_date: '2026-12-26T18:42:09Z'
field_updated_at:
  content: '2026-12-26T18:42:09.087Z'
labels: []
milestone: m-3
dependencies:
  - TASK-14
references:
  - 利用ガイド
decisions:
  - decision-107
  - decision-108
  - decision-109
  - decision-110
  - decision-111
ordinal: 23000
workflow_history:
  - at: '2026-12-26T18:16:26Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`docs/guide/authoring.md` を新設する。読み手はセグメント仕様を書く人（マーケター）である。

このガイドが要るのは、**問いからどのデータセットを起点に選ぶかが、仕様書を読んでも分からない**ためである。似た問いでも起点が変わる。

| 問い | 起点 |
| --- | --- |
| 過去 90 日に DVD カテゴリの商品を 3 点以上買った会員 | `fact_order_lines` |
| 過去 90 日に 1 万円超の注文を 3 件した会員 | `fact_orders` |

仕様書はこの選び分けを書いていない。`segment-spec.md` は `aggregate_subsegment.dataset` を「宣言済みデータセットの `id`」とだけ定義している。

### 書く内容

決定は要らない。既存の Resolution を読み手向けに組み直す作業である。

#### 1. 起点の選び方

T1 決定 7 の規則がそのまま核になる。**集約対象を、メトリックが参照する最も細かい粒度に置く。** そうすれば必要な到達はすべて一側へのホップになる。

T1 決定 7 の 5 行の表をそのまま使う。

| 問い | 集約対象 | メトリック | 到達 |
| --- | --- | --- | --- |
| DVD カテゴリの購入金額が 5 万円超 | 明細 | `SUM(明細.AMOUNT)` | 一側へ（商品） |
| 商品単価 × 数量の合計が 5 万円超 | 明細 | `SUM(商品.PRICE * 明細.QTY)` | 一側へ（商品） |
| 明細の数量合計が 3 以上 | 明細 | `SUM(明細.QTY)` | 一側へ（注文 → 会員） |
| DVD を含む注文の合計金額が 10 万円超 | 注文 | `SUM(注文.AMOUNT)` | 多側へは述語だけ |
| Web 注文での DVD 購入金額が 5 万円超 | 明細 | `SUM(明細.AMOUNT)` | 一側へ 2 本（注文・商品） |

#### 2. 同じ集合を 2 通りに書ける場面

どちらでもよいことを明示する。迷わせないためである。

- 属性サブセグメントから多側へ到達する形と、集約サブセグメント＋`COUNT >= 1` の形（T1 決定 2 の A / B）
- 集約サブセグメントの述語から population まで一側へ辿る形と、`intersect` で属性サブセグメントを並べる形（T2 決定 5 の A / B）

どちらかに正規化されるなら T14（TASK-12） の判断を反映する。

#### 3. 書けない形と逃がし方

T1 決定 7 が挙げた 2 種類。どちらも述語のエスケープハッチに逃がす。

- **二段集約。** 「3 品以上入っている注文を 5 件以上した会員」。注文ごとに `SUM(明細.QTY) >= 3` を判定し、その注文を数える形。`GROUP BY` が 1 段しかないので解けない
- **メトリックと述語が別々の子を要る形。** 「配送済みの注文について、明細の数量合計が 3 以上の会員」

加えて T2 決定 4 の「経路が分かれた先の 2 つの到達先」も同じ逃がし方になる。

#### 4. 到達列の書き方

`segment-spec.md` の Reachable Fields 節を、問いの側から引ける形に組み直す。仕様書は構文から説明しているが、ガイドは「別のテーブルの列で絞りたい」から入る。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 集約対象をメトリックの最も細かい粒度に置けば到達はすべて一側へのホップになる | T1（TASK-7） 決定 7 | **未検査。** 仕様上の決定であり、検査は無い |
| 書けない形は二段集約とメトリック・述語が別々の子を要る形の 2 種類 | T1（TASK-7） 決定 7 | **未検査。** 網羅性を確かめていない |
| 同じ集合を返す 2 通りの書き方がある | T1（TASK-7） 決定 2、T2（TASK-18） 決定 5 | **未検査。** 実 DB で突き合わせていない |
| `docs/guide/` は存在しない | リポジトリの `docs/` 配下（`adr` / `spec` / `test-plan` / `wayfinder`） | **未検査。** 本セッションで `docs/` 配下を目視した。新設が要る |

---
元ファイル: `docs/wayfinder/tickets/T24-authoring-guide.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 `docs/guide/authoring.md` を新設する
- [x] #2 起点にするデータセットの選び方を書く
- [x] #3 同じ集合を 2 通りに書ける場面を書く
- [x] #4 書けない形とエスケープハッチへの逃がし方を書く
- [x] #5 到達列の書き方を、問いの側から引ける形で書く
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

- `docs/guide/authoring.md` を新設した。節は書く人の作業の順に並べた。
- 起点の規則は「`dataset` には `having` で使うメトリックの `dataset` を書く」とした。
- T2 決定 5 の 2 通りの書き方は、`having` が 0 行キーを落とすときだけ同じ集合になる。
- 多側への到達を `not` で包む形の注意と、dialect 移行の手順を載せた。
- 仕様書の欠けが 3 件残った。検査 10 の `dataset` 一致、「同じ集合」の条件、サブクエリ内の列名直書きの扱いである。

### Resolution

`docs/guide/authoring.md` を新設した。節の並びは「書く内容」の順ではなく、書く人の作業の順にした。

| 節 | 内容 | 素材 |
| --- | --- | --- |
| 例に使うモデル | 通販 5 データセットの図・メトリック 5 本・semantic model 全文 | 本チケットで作成 |
| 起点を選ぶ | `dataset` にはメトリックの `dataset` を書く。問いの 2 行と 5 行の表に、すべて YAML を付けた | T1 決定 7 |
| 別のデータセットの列で絞る | 記法、一側へ・多側への意味の違い、`not` の注意、右辺、検査で落ちる書き方 | `segment-spec.md` Reachable Fields |
| 書けない形と逃がし方 | 3 つの問いと、それぞれのエスケープハッチ | T1 決定 7、T2 決定 4 |
| 同じ集合を 2 通りに書ける場面 | 2 組。2 組目は同じ集合になる条件を付けた | T1 決定 2、T2 決定 5、T14 決定 3 |
| dialect を移すとき | 5 段の手順 | T26 決定 5 |

用語は「起点」に統一した。T1 の「集約対象」と、表の「明細／注文／商品」は使っていない。

#### 1. 起点の規則を、メトリックから引く形に言い換えた

チケットは T1 決定 7 の「集約対象を、メトリックが参照する最も細かい粒度に置く」を核にしていた。この規則はメトリックを宣言する側の規則である。セグメントを書く人はメトリック式を書かない。

実装は、`having` のメトリックの `dataset` とサブセグメントの `dataset` が違うと検査 10 で落とす。そのためガイドでは「`dataset` には `having` で使うメトリックの `dataset` を書く」とした。

```text
segment-spec 検査10: set_expression.having.name
  メトリック item_count の dataset fact_order_lines が、サブセグメントの dataset fact_orders と一致しません
```

**この一致の検査は仕様に無い。** `segment-spec.md` の検査 10 は「宣言済みメトリック名である」だけを書いている。`src/pickset/resolver.py` の `metric_having` の docstring にも「dataset の一致は仕様に無い判断である」とある。

#### 2. 「同じ集合を返す」は、T2 決定 5 の組では条件付きだった

T1 決定 2 の組（属性サブセグメントから多側へ辿る形と、`order_count gte 1`）は常に同じ集合を返す。

T2 決定 5 の組（集約の `where` から population まで一側へ辿る形と、`intersect` で分ける形）は、`having` が 0 行キーを落とすときだけ同じ集合を返す。`having` が `eq 0` のとき、GOLD でない会員は `where` で注文がすべて除かれ、0 行キーになる。`default_value: 0` が当たって条件を満たし、A にだけ入る。

DuckDB で確かめたデータと結果。

```
dim_members            fact_orders
MEMBER_ID  TIER        ORDER_ID  MEMBER_ID  CHANNEL  AMOUNT
M1         GOLD        O1        M1         web      20000
M2         GOLD        O2        M1         shop      5000
M3         SILVER      O3        M2         web       3000
M4         SILVER      O4        M3         web      15000
M5         GOLD
```

| `having` | A（一側への到達） | B（`intersect`） |
| --- | --- | --- |
| `order_count gte 1` | M1 | M1 |
| `order_count eq 0` | M2, M3, M4, M5 | M2, M5 |

`segment-spec.md` の Reachable Fields の Important Notes は「`intersect` で属性サブセグメントを並べた形と同じ集合を返す」と条件なしで書いている。T2 決定 5 も同じである。どちらも直していない。

#### 3. 多側への到達を `not` で包む形の注意を足した

チケットの「書く内容」には無かったが、ガイドに 1 小節足した。NNF の後、`not(fact_orders.AMOUNT > 10000)` は `EXISTS(... NOT (AMOUNT > 10000))` になる。意味は「1 万円超でない注文を 1 件以上した会員」で、「1 万円超の注文が 1 件も無い会員」ではない。上と同じデータで、前者は M1, M2、後者（`order_count eq 0`）は M2, M4, M5 を返した。

#### 4. エスケープハッチの例を `{{ }}` タグで書き直した

T1 決定 7 の二段集約の例は、地の文に `fact_orders.ORDER_ID` を直書きしていた。現行の仕様では、起点の列は `{{ ORDER_ID }}` のタグで書く。ガイドではタグの形に直した。

「メトリックと述語が別々の子を要る形」と「経路が分かれた先の 2 つの到達先」には、逃がした後の例がどの文書にも無かった。本チケットで組んだ。経路が分かれる形は、エスケープハッチのタグで 2 つを名指ししても検査 14 で落ちる。そのため、サブクエリの中で `JOIN` を自分で書く形にした。

サブクエリの中で使う名前の出どころも書いた。タグの中は field の `name`、`FROM` のテーブルは `source`、列は `expression` である。`name: QUANTITY`、`expression: QTY` のモデルで確かめた。サブクエリに `l.QUANTITY` と書くと compile は通り、DuckDB の実行で `Binder Error` になった。

3 つの逃がし方は、どれもサブクエリの中で列名を地の文に直書きしている。`segment-spec.md` の Escape Hatches は「地の文で列名を直書きすることは想定しない」と書いている。`sql-generation.md` の「述語エスケープハッチ」節も同じである。自前の `FROM` を持つサブクエリの中の列は、この注記の対象から外れるはずだが、そう書かれていない。

#### 5. dialect 移行の手順（T26 決定 5）

T26 決定 5 の申し送りを受けて、手順を節「dialect を移すとき」に書いた。セグメント仕様を書く人の作業は、`{kind: sql}` とサブクエリ内の物理テーブル名の書き直しである。`fields[].expression` は T25 のガイドに任せた。

#### 検証

ガイド内の `set_expression` の YAML 19 個を、ガイドの semantic model 全文で `pickset compile` に通した。すべて通った。生成された SQL 19 本を DuckDB 上の小さなデータで実行し、すべてエラーなく動いた。ガイドに載せたエラー文は、検査で落ちる入力を実際に compile して得た出力である。

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| メトリックの `dataset` とサブセグメントの `dataset` が違うと検査 10 で落ちる | `src/pickset/resolver.py` の `metric_having` | **未検査。** 実装の振る舞いを compile で確かめた。仕様には書かれていない |
| ガイドの YAML 19 個が compile を通る | 本セッションで `pickset compile` を実行した | **未検査。** 継続的なテストには入れていない。仕様か実装が変わると古くなる |
| T2 決定 5 の A と B は、`having` が 0 行キーを通すと別の集合を返す | 本セッションで DuckDB で実行した（M1〜M5 のデータ） | **未検査。** 反例 1 つで確かめた。0 行キーを落とすときに常に一致することは証明していない |
| T1 決定 2 の A と B は常に同じ集合を返す | `order_count` が `COUNT(fact_orders.ORDER_ID)` であり、`gte 1` が 0 行キーを落とすこと | **未検査。** 上のデータで一致を確かめただけである |
| 書けない形は 3 種類 | T1 決定 7、T2 決定 4 | **未検査。** 網羅性を確かめていない |
| サブクエリに field の `name` を書くと compile は通り、実行で落ちる | 本セッションで DuckDB で実行した | **未検査。** DuckDB でだけ確かめた |
| エスケープハッチの式の意味は検査されない | `segment-spec.md` の Escape Hatches | **検証しないと明記されている。** |
| 0.0.1 では `dialect` に書ける値が無い | `segment-spec.md` の Dialect | **未検査。** 値の検査は無い |

#### 他チケットへの申し送り

申し送り先が無い。次の 3 件は仕様書の欠けであり、扱いを決める必要がある。

| 欠け | 対象 |
| --- | --- |
| 検査 10 が、メトリックの `dataset` とサブセグメントの `dataset` の一致を書いていない | `segment-spec.md` の検査 10 |
| 一側への到達の形と `intersect` の形が「同じ集合を返す」に条件が無い | `segment-spec.md` Reachable Fields の Important Notes、T2 決定 5 |
| 「地の文で列名を直書きすることは想定しない」が、自前の `FROM` を持つサブクエリの中の列を除いていない | `segment-spec.md` の Escape Hatches、`sql-generation.md` の述語エスケープハッチ |
<!-- SECTION:FINAL_SUMMARY:END -->
