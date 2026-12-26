---
id: TASK-32
title: T32 除外を except で書く節を authoring.md に足す
status: Done
assignee:
  - '@t.kodama@datumstudio.jp'
created_date: '2026-12-26T18:16:31Z'
updated_date: '2026-12-26T18:42:36Z'
field_updated_at:
  labels: '2026-12-26T18:39:01.890Z'
  content: '2026-12-26T18:42:12.142Z'
  assignee: '2026-12-26T18:42:36.169Z'
labels:
  - wayfinder:task`（HITL。下の「ユーザーに確かめること」を聞く）
milestone: m-1
dependencies: []
references:
  - 利用ガイド
  - 仕様書
decisions:
  - decision-134
ordinal: 32000
workflow_history:
  - at: '2026-12-26T18:16:32Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`docs/guide/authoring.md` に、配信してはいけない人を `except` で外す書き方を足す。現在のガイドには、`except` で除外する例が 1 つも無い。

### 背景

一般的なユースケースでは、除外の置き方が 4 通りある。

| 置き方 | 起きていること |
| --- | --- |
| Audience の中で、別の Audience を除外として参照する | 向きは構造で決まる |
| 「除外」の名前を持つリストを、別の出力として出す。下流で差し引く | 名前に「除外」を含む出力の多くは外したい人のリストだが、残したい人のリストも混ざる。同じ「過去提案」でも、ある施策は「提案済みの人（1 件以上）」、別の施策は「提案されていない人（0 件）」を出す。名前から向きを決められない |
| 共通の母集団を先に作り、そこから外しておく | 従来の手順をそのまま再現する |
| 条件に直接書く | 除外のリストを持たない |

外す対象は、どの施策でもほぼ同じである。配信禁止の顧客、オプトアウト、年齢、災害地域、既配信の 5 種類である。

pickset の `except` は、`nodes` の先頭から残りを引く。外す向きはノードの位置で決まり、名前に頼らない。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 除外の名前と中身の向きが食い違う出力がある | どの文書にも書かれていない | **未検査。** 一般的なユースケースについての仮説 |
| `except` は左結合で、先頭から残りを引く | `segment-spec.md` Set Expressions | **未検査。** 仕様の定義で、専用の検査は無い |

### 関係するチケット

- T33 「0 件」の形を authoring.md で前に出す（TASK-33）: 外す側を「多側への到達を含む述語を `not` で包む」形で書くと、T33 の落とし穴に入る。外す側は「該当する人」を `except` で引く、と書けば避けられる。2 つの節を相互にリンクする。
- T39 セグメントから別のセグメントを参照できるようにするか決める（TASK-39）: 部品参照が入ると、外す側を部品として参照する書き方が増える。そのときはこの節を書き足す。今は待たない。

### ユーザーに確かめること

1. 除外の 5 種類（配信禁止の顧客、オプトアウト、年齢、災害地域、既配信）のうち、どれを例に載せるか。担当者の案は「オプトアウト」と「既配信」の 2 つ。
2. 下の抜粋モデルの列名でよいか。

### やること

1. 通販モデルで、除外の問いを 1 つ組む。例:「過去 90 日に注文した GOLD 会員から、メール配信を拒否した会員と、過去 30 日に同じ案内を送った会員を除く」。マップの Notes に従い、共通モデルは変えず、節の中に「通販モデル＋足した部分」の抜粋を載せる。足す候補は次のとおり。
   - `dim_members.EMAIL_OPT_OUT`（Boolean）
   - `fact_deliveries`（`DELIVERY_ID` / `MEMBER_ID` / `CAMPAIGN_ID` / `SENT_DATE`）と、関係 `deliveries_to_member`（`many_to_one`）
2. `except` の YAML と、外す側を `union` でまとめる形を載せる。
3. 外す側の条件を「該当する人」で書くこと、を明記する。「該当しない人」で書くと、`except` が逆の向きに効く。その結果を表で示す。
4. compile と DuckDB で結果を確かめる。T31 が閉じていれば、テストに足す。

---
元ファイル: `docs/wayfinder/tickets/T32-guide-except-for-exclusion.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 除外の 5 種類（配信禁止の顧客、オプトアウト、年齢、災害地域、既配信）のうち、例に載せるものを決める
- [x] #2 抜粋モデルの列名（EMAIL_OPT_OUT、fact_deliveries など）でよいか決める
- [x] #3 通販モデルで除外の問いを組み、except の YAML と外す側を union でまとめた形を載せる
- [x] #4 外す側の条件は「該当する人」で書くと明記し、逆に書いた結果を表で示す
- [x] #5 compile と DuckDB で結果を確かめる
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

`authoring.md` に節「配信してはいけない人を外す」を足した。

- 例はオプトアウトと既配信の 2 つである。
- `EMAIL_OPT_OUT` が NULL の会員も外す形を示した。
- 既配信を `not` で包んだ形は表に載せず、既存の節へのリンクにした。向きの逆転と `not` の落とし穴が重なり、結果から 1 つの誤りを読み取れないためである。

T31 が open のため、テストには足していない。

### Resolution

`docs/guide/authoring.md` に節「配信してはいけない人を外す」を足した。例はオプトアウトと既配信の 2 つで、列名はこのチケットの案どおりにした。

#### 1. ユーザーに確かめた結果

| 問い | 答え |
| --- | --- |
| 例に載せる除外の種類 | オプトアウトと既配信 |
| 抜粋モデルの列名 | 案どおり。`dim_members.EMAIL_OPT_OUT`（Boolean）、`fact_deliveries`（`DELIVERY_ID` / `MEMBER_ID` / `CAMPAIGN_ID` / `SENT_DATE`）、関係 `deliveries_to_member`（`many_to_one`） |
| `EMAIL_OPT_OUT` が NULL の会員に触れるか | 触れる。外す側のノードに `is_null` を足す形も示す |

#### 2. 節の構成

用語は「残す側のノード」（`nodes` の先頭）と「外す側のノード」（2 つ目以降）に固定した。

| 小見出し | 載せたもの |
| --- | --- |
| 例に足す列とデータセット | 抜粋モデルの表と YAML |
| 外す側のノードを並べる | 下の A の YAML と、外す側を `union` でまとめた形 |
| 外す側のノードには、外したい人を書く | 誤りの例 `EMAIL_OPT_OUT eq false`。既配信を `not` で包む形は、既存の節「多側への到達を `not` で包むときの注意」へリンクした |
| 拒否の登録が NULL の会員も外す | `or(eq true, is_null)` の外す側のノード |
| 結果を比べる | 下の表 |

A の YAML は次のとおり。

```yaml
kind: except
nodes:
  - kind: attribute_subsegment
    where:
      kind: and
      nodes:
        - {kind: predicate, field: MEMBERSHIP_TIER, op: eq, value: GOLD}
        - {kind: predicate, field: "fact_orders.ORDER_DATE", op: gte, value: {kind: relative_date, offset: -90, unit: day}}
  - kind: attribute_subsegment
    where: {kind: predicate, field: EMAIL_OPT_OUT, op: eq, value: true}
  - kind: attribute_subsegment
    where:
      kind: and
      nodes:
        - {kind: predicate, field: "fact_deliveries.CAMPAIGN_ID", op: eq, value: C100}
        - {kind: predicate, field: "fact_deliveries.SENT_DATE", op: gte, value: {kind: relative_date, offset: -30, unit: day}}
```

B は A の 2 つ目のノードを `or(EMAIL_OPT_OUT eq true, EMAIL_OPT_OUT is_null)` に替えたもの。C は A の 2 つ目のノードを `EMAIL_OPT_OUT eq false` に替えたもの。

#### 3. 検証

ガイドの文面から YAML ブロックを取り出して compile し、DuckDB で実行した。semantic model は、ガイドの全文に抜粋の列・データセット・関係を足したものを使った。T31 が open なので、テストには足していない。

データは次のとおり。日付は `CURRENT_DATE` からの差で入れた。

```sql
CREATE SCHEMA warehouse;
CREATE TABLE warehouse.dim_members(MEMBER_ID VARCHAR, MEMBERSHIP_TIER VARCHAR, EMAIL_OPT_OUT BOOLEAN);
CREATE TABLE warehouse.fact_orders(ORDER_ID VARCHAR, MEMBER_ID VARCHAR, ORDER_DATE DATE, CHANNEL VARCHAR, AMOUNT INTEGER);
CREATE TABLE warehouse.fact_deliveries(DELIVERY_ID VARCHAR, MEMBER_ID VARCHAR, CAMPAIGN_ID VARCHAR, SENT_DATE DATE);
INSERT INTO warehouse.dim_members VALUES
 ('M1','GOLD',false),('M2','GOLD',true),('M3','GOLD',false),('M4','GOLD',false),('M5','GOLD',NULL),('M6','SILVER',false),('M7','GOLD',false);
INSERT INTO warehouse.fact_orders SELECT 'O'||m, m, CURRENT_DATE-10, 'web', 5000 FROM (VALUES ('M1'),('M2'),('M3'),('M4'),('M5'),('M6')) t(m);
INSERT INTO warehouse.fact_orders VALUES ('OM7','M7',CURRENT_DATE-200,'web',5000);
INSERT INTO warehouse.fact_deliveries VALUES
 ('D3','M3','C100',CURRENT_DATE-10),('D4','M4','C100',CURRENT_DATE-60),('D4b','M4','C200',CURRENT_DATE-5);
```

A の生成 SQL は次のとおり。外す側のノードは、`EXCEPT` で先頭から順に引かれる。

```sql
WITH "s_attr_db8dd03a" AS (
  SELECT
    "p"."MEMBER_ID"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    "p"."MEMBERSHIP_TIER" = 'GOLD'
    AND EXISTS(
      SELECT
        1
      FROM "warehouse"."fact_orders" AS "fact_orders_c31a98f4"
      WHERE
        "fact_orders_c31a98f4"."MEMBER_ID" = "p"."MEMBER_ID"
        AND "fact_orders_c31a98f4"."ORDER_DATE" >= CURRENT_DATE - INTERVAL '90' DAY
    )
), "s_attr_a9ab64c6" AS (
  SELECT
    "p"."MEMBER_ID"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    "p"."EMAIL_OPT_OUT" = TRUE
), "s_attr_878742ee" AS (
  SELECT
    "p"."MEMBER_ID"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    EXISTS(
      SELECT
        1
      FROM "warehouse"."fact_deliveries" AS "fact_deliveries_97f75ad4"
      WHERE
        "fact_deliveries_97f75ad4"."MEMBER_ID" = "p"."MEMBER_ID"
        AND "fact_deliveries_97f75ad4"."CAMPAIGN_ID" = 'C100'
        AND "fact_deliveries_97f75ad4"."SENT_DATE" >= CURRENT_DATE - INTERVAL '30' DAY
    )
), "n_except_559e30ad" AS (
  SELECT
    "s_attr_db8dd03a"."MEMBER_ID"
  FROM "s_attr_db8dd03a"
  EXCEPT
  SELECT
    "s_attr_a9ab64c6"."MEMBER_ID"
  FROM "s_attr_a9ab64c6"
  EXCEPT
  SELECT
    "s_attr_878742ee"."MEMBER_ID"
  FROM "s_attr_878742ee"
)
SELECT
  "n_except_559e30ad"."MEMBER_ID"
FROM "n_except_559e30ad"
```

| 書き方 | 返した会員 |
| --- | --- |
| A | M1, M4, M5 |
| A の外す側を `union` でまとめた形 | M1, M4, M5 |
| B | M1, M4 |
| C | M2, M5 |

ガイドに載せなかった形も 1 つ試した。A の 3 つ目のノードを `not` で包み、「過去 30 日に C100 を送っていない会員」とした形である。結果は M1, M3, M5 だった。M4 は C200 の配信が「C100 を 30 日以内に送っていない配信」として 1 件あるため外れる。M3 は C100 を 10 日前に送ったのに残る。向きの逆転と `not` の落とし穴が重なり、結果から 1 つの誤りを読み取れない。そのため、ガイドの表には載せず、既存の節へのリンクにした。

#### 文書の改修

| 文書 | 改修 |
| --- | --- |
| `docs/guide/authoring.md` 目次 | 4 番目に「配信してはいけない人を外す」を足し、以降を繰り下げた |
| `docs/guide/authoring.md` 「配信してはいけない人を外す」 | 新しい節。「別のデータセットの列で絞る」の直後に置いた |

#### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| T33 「0 件」の形を authoring.md で前に出す（TASK-33） | `authoring.md` の「配信してはいけない人を外す」は、既配信を `not` で包む形を「多側への到達を `not` で包むときの注意」へリンクしている。T33 で 0 件の形の節を作ったら、このリンク先をその節に替えるか、両方を指す。あわせて、T33 の節から「配信してはいけない人を外す」へリンクする。上の「検証」にある `not` で包んだ形の結果（M1, M3, M5）は、T33 の例に使える |
| T31 ガイドの例を自動テストで実行する（TASK-31） | 「配信してはいけない人を外す」の例は、ガイドの全文モデルに抜粋を足したモデルで compile する。外す側を `union` でまとめた形は `<残す側のノード>` などの置き場所を含み、そのままでは compile できない。B と C は、A の 2 つ目のノードを差し替えて組む。データと期待結果は上の「検証」のとおり |

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `except` は `nodes` の先頭から残りを引く | `segment-spec.md` Set Expressions の Schema（「左結合」） | **未検査。** 専用の検査は無い。上の DuckDB 実行で、この例に限って確かめた |
| `EMAIL_OPT_OUT eq true` は NULL の行を選ばない | `sql-generation.md`「述語とopの対応表」。`eq` は `x = v` に描画する。同じ節の Important Notes は、未設定を含めたいときに `or(..., is_null)` と書くよう定める。NULL で偽になることそのものは、どの文書にも書かれていない | **未検査。** SQL の 3 値論理による。上の生成 SQL（`= TRUE`）と DuckDB 実行で、この例に限って確かめた |
<!-- SECTION:FINAL_SUMMARY:END -->
