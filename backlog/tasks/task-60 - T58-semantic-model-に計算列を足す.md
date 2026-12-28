---
id: TASK-60
title: T58 semantic model に計算列を足す
status: In Progress
assignee:
  - '@職人-60'
created_date: '2026-12-26T18:16:51Z'
updated_date: '2026-12-28T07:13:29Z'
field_updated_at:
  status: '2026-12-28T07:13:07.868Z'
  assignee: '2026-12-28T07:13:07.868Z'
  labels: '2026-12-26T18:39:12.119Z'
  content: '2026-12-28T07:13:29.443Z'
labels:
  - wayfinder:grilling
milestone: m-1
dependencies: []
references:
  - 仕様書
  - 利用ガイド
  - アーキテクチャ文書と用語集
ordinal: 60000
workflow_history:
  - at: '2026-12-26T18:16:51Z'
    status: To Do
  - at: '2026-12-28T06:22:25Z'
    from: To Do
    status: 対応待ち
  - at: '2026-12-28T07:13:07Z'
    from: 対応待ち
    status: In Progress
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

semantic model のデータセットに、計算で求める列（仮称「計算列」）を宣言できるようにする。その宣言の形、参照の規則、用語を決める。

### 背景

T28 検査 10 にメトリックの dataset の一致を書くか決める（TASK-27） で出た論点である。

「配送済みの注文について、DVD の点数の合計が 3 以上の会員」には、2 通りの解釈がある。どちらも必要な場面がある。

| 解釈 | 集約する行 | `CATEGORY = DVD` が判定する行 |
| --- | --- | --- |
| C1 | 配送済みの注文の、DVD の明細 | 集約する明細そのもの |
| C2 | 配送済みで DVD を含む注文の、全明細 | その明細の注文（DVD の明細を 1 つでも含むか） |

いまの仕様では、どちらもエスケープハッチなしには書けない。`authoring.md`「メトリックと述語が別々の子を要る問い」は、C1 から DVD の条件を除いた問いを、次のエスケープハッチで書いている。

```yaml
kind: aggregate_subsegment
dataset: fact_order_lines
where:
  kind: sql
  expression: >-
    EXISTS (SELECT 1 FROM warehouse.fact_shipments AS s
            WHERE s.ORDER_ID = {{ ORDER_ID }} AND s.STATUS = 'delivered')
having: {kind: metric, name: item_count, op: gte, value: 3}
```

起点を変えても書けない理由は、T28（TASK-27） の Resolution の決定 1 にある。C1 と C2 の SQL も、そこに載せた。書き分けの軸は「述語が集約する行を判定するか、その祖先を判定するか」である（T28（TASK-27） の Resolution の決定 1）。

注文に集計の計算列を足すと、祖先の判定が一側への到達になり、どちらも書ける。名前と構文は仮である。

| 計算列 | 付け先 | 中身 |
| --- | --- | --- |
| `DVD_LINES` | `fact_orders` | その注文の明細のうち、`CATEGORY = DVD` の行数 |
| `DELIVERED_SHIPMENTS` | `fact_orders` | その注文の配送のうち、`STATUS = delivered` の行数 |

```yaml
# C1
dataset: fact_order_lines
where:
  kind: and
  nodes:
    - {kind: predicate, field: CATEGORY, op: eq, value: DVD}
    - {kind: predicate, field: "fact_orders.DELIVERED_SHIPMENTS", op: gte, value: 1}
having: {kind: metric, name: item_count, op: gte, value: 3}
```

```yaml
# C2
dataset: fact_order_lines
where:
  kind: and
  nodes:
    - {kind: predicate, field: "fact_orders.DVD_LINES", op: gte, value: 1}
    - {kind: predicate, field: "fact_orders.DELIVERED_SHIPMENTS", op: gte, value: 1}
having: {kind: metric, name: item_count, op: gte, value: 3}
```

T1 決定 7 が書けないとした二段集約（「3 点以上入っている注文を 5 件以上した会員」）も、注文に `SUM(fact_order_lines.QTY)` の計算列（仮に `ITEM_QTY`）を足せば書ける。

```yaml
# いまの書き方（T1 決定 7）
dataset: fact_orders
where:
  kind: sql
  expression: "(SELECT SUM(l.QTY) FROM warehouse.fact_order_lines l
                WHERE l.ORDER_ID = fact_orders.ORDER_ID) >= 3"
having: {kind: metric, name: order_count, op: gte, value: 5}
```

```yaml
# 計算列を使う書き方
dataset: fact_orders
where: {kind: predicate, field: ITEM_QTY, op: gte, value: 3}
having: {kind: metric, name: order_count, op: gte, value: 5}
```

計算列が別の計算列を参照する例は 2 つ出た（決めること 4）。

- 行レベルの計算列が集計の計算列を参照する。`fact_orders.HAS_DVD = DVD_LINES >= 1`
- 集計の計算列が子の計算列を集約する。会員に付けた「DVD を含む注文の件数」が `fact_orders.HAS_DVD` を数える

#### Hightouch の Trait

公式ドキュメント（`docs.hightouch.com/customer-studio/traits`、同 `audience-filters`）で確かめた事実は次のとおり。

| 項目 | 内容 |
| --- | --- |
| 付けるモデル | parent model を推奨する。related model と event model にも付けられる。購入のモデルに「その購入に高額商品がいくつ含まれるか」を付ける例がある |
| 集約する範囲 | 1 つの Trait は 1 つの related model か event model を集約する。多段の関係を辿れるかは書かれていない |
| 絞り込み条件 | Trait の定義に含まれる |
| SQL Aggregation | 列を参照する SQL を書き、既定値と結果の型を指定する |
| SQL Formula | 集約しない行レベルの計算。そのモデルの列、merged field、Trait を参照する。他の SQL Formula は参照できない |
| インライン Trait | Audience の中で作り、その Audience だけで使う |

### 決まっていること

T28 のセッションで、ユーザーが決めた。T28 の Resolution の「他チケットへの申し送り」にも同じ内容を載せている。

| 決定 | 内容 |
| --- | --- |
| 付け先 | どのデータセットにも付けられる。population に限らない |
| 種類 | 少なくとも、集計の計算列と行レベルの計算列の 2 つ |
| 宣言する場所 | semantic model だけ。セグメント仕様にインラインで書く形は入れない。モデルを作る人とセグメントを書く人の分担は、将来 UI の権限分離で支える |
| 用語 | 「Trait」は使わない |

### 決めること

1. **用語。** 候補は「計算列」「派生列」など。種類ごとの呼び分けも決める。決めたら `CONTEXT.md` に足す。
2. **semantic model のどこに置くか。** Fields を広げて種別を持たせるか、Metrics と並ぶ新しい節を足すか。Fields を広げると、セグメント仕様の参照トークンは変わらない。
3. **集計の計算列が集約する行。** 推奨は、集約する元のデータセットを計算列ごとに 1 つ宣言し、元から付け先へ一側へのホップだけで辿れることを求める形。絞り込み条件と集約式は、元のデータセットとそこから一側へ届く列を参照する。
4. **計算列が別の計算列を参照できるか。** 推奨は、参照を許し、閉路を semantic model の検査で落とす形。
5. **メトリックとの関係。** メトリックは「population に寄せる集計」で、絞り込み条件をサブセグメントの `where` から受け取る。集計の計算列は条件を定義に固定する。両者を別の仕組みのまま残すか。
6. **行レベルの計算列の式。** Fields の `expression` は「単純な列参照のみ」としている。これを緩める範囲。
7. **0 行の扱い。** 集約する元の行が無い付け先の行で、集計の計算列が何を返すか。メトリックの `default_value` と揃えるか。
8. **仕様に入れるか。** 入れるなら、マップの Destination にある新機能と同じく、`docs/spec/` の仕様、`test-cases.md` の行、golden ファイルまで作る。

### 申し送られたこと

| 出どころ | 内容 |
| --- | --- |
| マップの Not yet specified「JSON の列から値を取り出す条件」 | 行レベルの計算列で書けるかを、決めること 6 で扱う。T42 の末尾の取り出し（`RIGHT(MEMBER_ID, 1)`）も同じ |
| T28 | 計算列を仕様に入れるなら、`authoring.md`「メトリックと述語が別々の子を要る問い」を書き直す |

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| メトリック式は、メトリックの `dataset` から一側へのホップだけで届く列を参照する | `semantic-model.md` 検査 12 | 検査で保証される |
| メトリックの `dataset` と起点が一致する | `segment-spec.md` 検査 10 | 検査で保証される |
| 参照トークンは `<データセット id>.<field 名>` の 2 部で、経路を書かない | `segment-spec.md` Reachable Fields、検査 4 | 検査で保証される |
| 起点から述語の到達先への経路は `(1:N)* → (N:1)*` の形に限る | `segment-spec.md` 検査 15 | 検査で保証される |
| C1 と C2 がどちらも必要な場面がある | T28（TASK-27） の Resolution の決定 1 | **未検査。** 実際の業務データの条件で確かめてはいない |
| Hightouch の Trait の振る舞い | 上の公式ドキュメント | **未検査。** 公式ドキュメントの記述で、動作は確かめていない |

---
元ファイル: `docs/wayfinder/tickets/T58-computed-columns.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 用語を決める（候補は「計算列」「派生列」。種類ごとの呼び分けを含む。「Trait」は使わない）
- [ ] #2 semantic model のどこに置くか決める（Fields を広げて種別を持たせる / Metrics と並ぶ新しい節）
- [ ] #3 集計の計算列が集約する行を決める（推奨は元のデータセットを 1 つ宣言し、付け先へ一側へのホップだけで辿れることを求める）
- [ ] #4 計算列が別の計算列を参照できるか決める（推奨は参照を許し、閉路を検査で落とす）
- [ ] #5 メトリックと集計の計算列を別の仕組みのまま残すか決める
- [ ] #6 行レベルの計算列の式で、Fields の「単純な列参照のみ」をどこまで緩めるか決める（JSON の値の取り出し、末尾の取り出しを含む）
- [ ] #7 集約する元の行が無いときに何を返すか決める（メトリックの default_value と揃えるか）
- [ ] #8 仕様に入れるか決める（入れるなら docs/spec/、test-cases.md、golden ファイルまで作る）
- [ ] #9 仕様に入れる場合は、用語を CONTEXT.md に足し、authoring.md「メトリックと述語が別々の子を要る問い」を書き直す（書き直しを別チケットにするなら起票する）
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 受け入れ条件をすべて確認した
- [ ] #2 uv run pytest、uv run ruff check、uv run lint-imports、uv run ty check、backlog doctor が成功する
- [ ] #3 決定を伴う場合は、決定と理由を Final Summary か backlog decision に記録した（チケット本文の「Resolution」は Final Summary に書く）
- [ ] #4 Final Summary に、変更点、理由、実行した確認と結果、申し送りを書いた
- [ ] #5 未回答の質問が無い
- [ ] #6 残った問題を新しいチケットにした
- [ ] #7 工場長が受入試験のケースを消化し、受入OKにした
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
ネクストアクション: 班長が割り当てた職人が作業する。
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
created: 2026-12-28T06:58:38Z

---

この受け入れ条件でOKです。

---

author: @班長
created: 2026-12-28T07:12:57Z

---

発注者が 2026-12-28 の Comment で受け入れ条件を承認した。

---
<!-- COMMENTS:END -->
