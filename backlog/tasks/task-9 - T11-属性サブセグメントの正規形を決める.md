---
id: TASK-9
title: T11 属性サブセグメントの正規形を決める
status: Done
assignee:
  - '@t.kodama@datumstudio.jp'
created_date: '2026-12-26T18:16:15Z'
updated_date: '2026-12-26T18:42:27Z'
field_updated_at:
  labels: '2026-12-26T18:38:53.664Z'
  content: '2026-12-26T18:42:04.118Z'
  assignee: '2026-12-26T18:42:27.292Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-62
  - TASK-18
references:
  - 仕様書
  - sql-builder
decisions:
  - decision-63
  - decision-64
  - decision-65
  - decision-66
ordinal: 9000
workflow_history:
  - at: '2026-12-26T18:16:16Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`attribute_subsegment` の正規形を確定する。

```sql
sub_1 AS (
  SELECT p.MEMBER_ID
  FROM warehouse.dim_members AS p
  WHERE p.AGE_GROUP = '40代'
)
```

決めること:

- `DISTINCT` を付けない根拠を spec にどう書くか。`population_key` が population の行を一意に識別するという宣言に依存している
- T2 述語から到達列を参照する構文を決める（TASK-18） で population 起点の到達を許した場合、JOIN をどこに置くか
- 到達 JOIN で population の行が重複したときどうするか。`on` が相手を 1 行に定めない SCD などで起きる。`population_key` の一意性が崩れるので、`DISTINCT` を足すか、宣言違反として放置するかを決める

---
元ファイル: `docs/wayfinder/tickets/T11-attribute-subsegment-normal-form.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 DISTINCT を付けない根拠を spec にどう書くかを決める
- [x] #2 population 起点の到達を許した場合の JOIN の置き場所を決める
- [x] #3 到達JOINで population の行が重複したときの扱いを決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

属性サブセグメントは DISTINCT を付けない正規形にする。

- 一側への到達の LEFT JOIN は、辿ったスコープの FROM に置く。
- 多側への到達は、常に独立した EXISTS にする。
- on が相手を1行に定めないデータでは、重複した行が返りうる。責任は宣言側にある。
- DISTINCT を足す案は採らない。後から足すのは安全だが、後から外すと隠れていた重複が表に出るためである。

### Resolution

例のモデルは T1/T2 のものに、population の outrigger `dim_prefecture` を足したもの。

```mermaid
flowchart LR
    DM["dim_members<br/>population"]
    DPR["dim_prefecture<br/>outrigger"]
    FO["fact_orders"]
    DP["dim_products"]
    DM -->|"N:1"| DPR
    FO -->|"N:1"| DM
    FO -->|"N:1"| DP
```

```yaml
- name: members_to_prefecture
  from: dim_members
  to: dim_prefecture
  cardinality: many_to_one
  on: [{from: PREFECTURE_ID, op: eq, to: PREFECTURE_ID}]
```

チケット本文の見出しにある SQL は `sub_1` という CTE 名を使っているが、これは T7 識別子の命名規則を決める（TASK-62） より前に書かれた例である。以下は T7 確定後の命名規則（`s_attr_<hash8>`、識別子は二重引用符で引用）に揃えて書き直す。

---

#### 1. 到達なしの正規形

内容は変わらない。命名規則だけ T7 に揃える。

```sql
s_attr_7e2a9f14 AS (
  SELECT "p"."MEMBER_ID"
  FROM warehouse.dim_members AS "p"
  WHERE "p"."AGE_GROUP" = '40代'
)
```

---

#### 2. 一側への到達の `LEFT JOIN` は、辿られたスコープの外側 `FROM` にそのまま置く

「東京在住かつ40代の会員」。`REGION` は `dim_prefecture` への一側への到達。

```yaml
kind: attribute_subsegment
where:
  kind: and
  nodes:
    - {kind: predicate, field: AGE_GROUP, op: eq, value: 40代}
    - {kind: predicate, field: "dim_prefecture.REGION", op: eq, value: 東京}
```

```sql
s_attr_7e2a9f14 AS (
  SELECT "p"."MEMBER_ID"
  FROM warehouse.dim_members AS "p"
  LEFT JOIN warehouse.dim_prefecture AS "dim_prefecture_a1b2c3d4"
    ON "p"."PREFECTURE_ID" = "dim_prefecture_a1b2c3d4"."PREFECTURE_ID"
  WHERE "p"."AGE_GROUP" = '40代'
    AND "dim_prefecture_a1b2c3d4"."REGION" = '東京'
)
```

population 起点なら、サブセグメント CTE 直下の `FROM` に `LEFT JOIN` を積む。`EXISTS` の中で到達する場合は、その `EXISTS` 直下の `FROM` に積む。これは T3 多段キー解決の正規形を決める（TASK-29） と T2 述語から到達列を参照する構文を決める（TASK-18） 決定3が既に使っている形の一般化であり、新しい規則ではない。

---

#### 3. 一側への到達と多側への到達が混在しても、多側への到達は常に独立した `EXISTS` になる

「東京在住かつ、DVDカテゴリの商品を注文したことがある会員」。`REGION` は一側への到達。`CATEGORY` は `dim_members -> fact_orders -> dim_products` という「多側へ辿ってから一側へ辿る」経路（T1決定3）。

```yaml
kind: attribute_subsegment
where:
  kind: and
  nodes:
    - {kind: predicate, field: "dim_prefecture.REGION", op: eq, value: 東京}
    - {kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
```

```sql
s_attr_5c3d8e21 AS (
  SELECT "p"."MEMBER_ID"
  FROM warehouse.dim_members AS "p"
  LEFT JOIN warehouse.dim_prefecture AS "dim_prefecture_a1b2c3d4"
    ON "p"."PREFECTURE_ID" = "dim_prefecture_a1b2c3d4"."PREFECTURE_ID"
  WHERE "dim_prefecture_a1b2c3d4"."REGION" = '東京'
    AND EXISTS (
      SELECT 1
      FROM warehouse.fact_orders AS "fact_orders_b2c3d4e5"
      LEFT JOIN warehouse.dim_products AS "dim_products_c3d4e5f6"
        ON "fact_orders_b2c3d4e5"."PRODUCT_ID" = "dim_products_c3d4e5f6"."PRODUCT_ID"
      WHERE "fact_orders_b2c3d4e5"."MEMBER_ID" = "p"."MEMBER_ID"
        AND "dim_products_c3d4e5f6"."CATEGORY" = 'DVD'
    )
)
```

一側への到達の `LEFT JOIN` と多側への到達の `EXISTS` は同じ述語木の中で自由に混在できる。境界の判定は T1決定4のままで、起点が population に変わっても手順は変わらない。

---

#### 4. `DISTINCT` は付けない。宣言違反として放置する

`attribute_subsegment` の最終 `SELECT` に `DISTINCT` を付けない。

行が増えるリスクは一側への到達の `LEFT JOIN` にだけある。多側への到達（`EXISTS`）は構造的に行を増やせない。真偽値だけを返す演算子であり、`on` の一致が何行あっても寄与は0か1のどちらかにしかならないためである。

一側への到達の `LEFT JOIN` は、`on` が結合相手を1行に定める前提の上に乗っている。この前提は宣言（`cardinality: many_to_one`）としては存在するが、データが宣言と食い違えば崩れる。崩れた例を示す。

`dim_members` が `SIGNUP_DATE` を使って SCD 管理の `dim_sales_rep_history` に一側へ到達する関係を宣言したとする。

```yaml
- name: members_to_rep_at_signup
  from: dim_members
  to: dim_sales_rep_history
  cardinality: many_to_one
  on:
    - {from: TERRITORY_ID, op: eq,  to: TERRITORY_ID}
    - {from: SIGNUP_DATE,  op: gte, to: VALID_FROM}
    - {from: SIGNUP_DATE,  op: lt,  to: VALID_TO}
```

`dim_sales_rep_history` の有効期間が重複していると、次の `LEFT JOIN` は1人の会員に対して2行を返せる。

```sql
SELECT "p"."MEMBER_ID"
FROM warehouse.dim_members AS "p"
LEFT JOIN warehouse.dim_sales_rep_history AS "dim_sales_rep_history_d4e5f6a7"
  ON "p"."TERRITORY_ID" = "dim_sales_rep_history_d4e5f6a7"."TERRITORY_ID"
 AND "p"."SIGNUP_DATE" >= "dim_sales_rep_history_d4e5f6a7"."VALID_FROM"
 AND "p"."SIGNUP_DATE" <  "dim_sales_rep_history_d4e5f6a7"."VALID_TO"
WHERE "dim_sales_rep_history_d4e5f6a7"."REP_NAME" = '田中'
```

2行とも `REP_NAME = '田中'` を満たせば、同じ `MEMBER_ID` が2行出る。`population_key` の一意性が崩れる。

対処は2つ検討した。

| 案 | 内容 |
| --- | --- |
| A. `DISTINCT` を足す | `SELECT DISTINCT "p"."MEMBER_ID"` にする |
| B. 何もしない | 崩れた出力をそのまま返す。責任は宣言側に置く |

**B を採る。** 決め手は変更コストの非対称性である。B から A への切り替えは `DISTINCT` を足すだけで済み、既存の挙動を壊さない。A から B への切り替えは逆に、これまで `DISTINCT` で隠れていた重複を利用者に露出させる退行になる。どちらを既定にするか確信が持てない今の時点では、後から安全に強化できる側を選ぶ。

A にも一貫した根拠があるため、次に判断する人のために残す。`attribute_subsegment` は値を集約しないため、`LEFT JOIN` の複数マッチに `DISTINCT` を当てても「いずれかのバージョンが条件を満たせば真」という、多側への到達（`EXISTS`）と同じ意味論になる。C2（TASK-2） や T10（TASK-8）決定4が退けている「未宣言の状態を黙って補正する」ケースとは違い、A は既存の値を歪めない。

---

#### 文書の改修

| 文書 | 改修内容 | 担当 |
| --- | --- | --- |
| `docs/spec/sql-generation.md` | 決定1〜3のSQLの形、決定4の`DISTINCT`を付けない規則と前提を反映する | T16（TASK-14） |

`sql-generation.md` に渡す文言。

> `attribute_subsegment` の最終 `SELECT` に `DISTINCT` を付けない。population 自身は `population_key` に対して一意である。多側への到達（`EXISTS`）は行を増やさない。一側への到達の `LEFT JOIN` は、`on` が結合相手を1行に定める前提に乗っている。この前提が破れる場合（有効期間が重複した SCD 管理データセットなど）、生成 SQL は `population_key` が重複した行を返しうる。責任は宣言側にある。

---

#### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| T16（TASK-14） | 決定1〜4をそのまま `sql-generation.md` に反映する。文言は上記の引用をそのまま使ってよい |
| T18（TASK-16） | Golden ケースを2本足せる。population 起点の一側への到達のみ（決定2）、一側への到達と多側への到達の混在（決定3）。いずれも新しい形で、既存の Golden ケースには無い |
| T21（TASK-20） | 属性サブセグメントの一側への到達（`LEFT JOIN`）でも、`on` が相手を1行に定めない場合は `population_key` の一意性が崩れる。T21の前提「属性到達では結果が壊れない」は多側への到達（`EXISTS`）に限った話であり、一側への到達には当てはまらない。また、T21の前提「重複期間を検知する先行事例が1つも無い」も見直しが必要。Hightouchが2026年6月、schemaページに関係設定時のcardinality不一致検知機能を追加している（下記前提表参照）。データに依存する検査であり静的検査ではない点はT1の前提と矛盾しない |
| T14（TASK-12） | 決定4でBを採った。Aへの切り替えは`DISTINCT`を足すだけで済むという設計上の含意を、最適化範囲の検討時に踏まえてよい |

---

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| population は `population_key` に対して一意である | `CONTEXT.md` 用語「population_key」 | **未検査。** 宣言のみ |
| 多側への到達（`EXISTS`）は行を増やさない | `EXISTS` の意味論。構文上 `JOIN` を使わない | **未検査**だが、構造的に成り立つ性質（データに依存しない） |
| 一側への到達の `on` が結合相手を1行に定める | `semantic-model.md` の `cardinality: many_to_one` 宣言 | **静的検査は不可能。** データに依存する（T1前提表、T21（TASK-20）が扱う） |
| `attribute_subsegment` は値を集約しないため、`DISTINCT` を足しても既存の値を歪めない | 本セッションでの導出 | **未検査。** 形式的な証明はしていない |
| Hightouchは2026年6月、schemaページに関係設定時のcardinality不一致検知機能を追加した | ユーザー提供のスクリーンショット（`https://hightouch.com/docs/changelog` June 2026、Customer Studio欄。原文: "The schema page now flags misconfigured relationships by checking join key cardinality when you set up related models. Warnings surface incorrect 1:1, 1:many, or many:1 settings so you can fix them before they affect audience counts."） | **未検査。** changelogページの直接取得はページネーションのため確認できず、原文はスクリーンショット経由 |
| 上に載せたSQLが実際に動く | 本セッションで手で組み立てた | **未検査。** 実DBでもsqlglotでも実行していない |
<!-- SECTION:FINAL_SUMMARY:END -->
