---
id: TASK-27
title: T28 検査 10 にメトリックの dataset の一致を書くか決める
status: Done
assignee:
  - '@t.kodama@datumstudio.jp'
created_date: '2026-12-26T18:16:28Z'
updated_date: '2026-12-26T18:42:33Z'
field_updated_at:
  labels: '2026-12-26T18:39:00.335Z'
  content: '2026-12-26T18:42:10.616Z'
  assignee: '2026-12-26T18:42:33.300Z'
labels:
  - wayfinder:grilling
milestone: m-1
dependencies: []
references:
  - 仕様書
  - テストケースと-golden
  - resolver
decisions:
  - decision-126
ordinal: 27000
workflow_history:
  - at: '2026-12-26T18:16:29Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`having` のメトリックの `dataset` と、サブセグメントの `dataset` が一致することを、仕様の規則にするか。規則にするなら `segment-spec.md` の検査 10 に書く。規則にしないなら、実装の検査を外す。

### 背景

実装は、2 つの `dataset` が違うと検査 10 で落とす。

```text
segment-spec 検査10: set_expression.having.name
  メトリック item_count の dataset fact_order_lines が、サブセグメントの dataset fact_orders と一致しません
```

仕様の検査 10 は「`having.kind = metric` の `name` が宣言済みメトリック名である」だけを書いている。`src/pickset/resolver.py` の `metric_having` の docstring にも「dataset の一致は仕様に無い判断である」とある。

この一致に依存している箇所は次のとおり。どちらを選んでも、ここを確かめる。

| 箇所 | 内容 |
| --- | --- |
| `docs/guide/authoring.md`「起点を選ぶ」 | 「`dataset` には `having` で使うメトリックの `dataset` を書く」を規則にしている |
| `docs/guide/authoring.md`「メトリックと述語が別々の子を要る問い」 | 上の検査 10 のエラー文をそのまま載せている |
| `docs/guide/authoring-tutorial.md` 278 行目付近 | 同じ規則を書いている。手順 2 はこのエラーを起こしてから直す流れ |
| `docs/guide/modeling.md`「メトリックの `dataset` が、セグメントの起点を決める」 | 同じ前提に立つ |
| `tests/test_resolver.py` の `N10ds` | この検査のテスト |
| `docs/test-plan/test-cases.md` | `N10` の行しか無く、`N10ds` に当たる行が無い |

### 決めること

| 選択肢 | マーケターから見た違い |
| --- | --- |
| 一致を規則にする | 起点はメトリックで決まる。ガイドの説明がそのまま仕様の裏付けを持つ |
| 一致を求めない | 別の起点からメトリックを使える。ただし、起点とメトリックの `dataset` の間の経路と粒度をどう扱うか（二重計上を起こさないか）を決め直す必要がある |

規則にしない場合は、T1 決定 7（集約対象をメトリックの最も細かい粒度に置く）、T4（メトリック式は一側へのホップだけ）との関係を確かめる。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 2 つの `dataset` が違うと検査 10 で落ちる | `src/pickset/resolver.py` の `metric_having` | **未検査。** 実装の振る舞いを compile で確かめた。仕様には書かれていない |
| ガイドがこの一致を前提にしている | `docs/guide/authoring.md`「起点を選ぶ」、`docs/guide/modeling.md`「メトリックを宣言する」 | **未検査** |

### やること

1. 規則にするかを決める。
2. 規則にするなら、次を直す。
   - `segment-spec.md` の検査 10
   - `src/pickset/resolver.py` の `metric_having` の docstring（「仕様に無い判断」の文）
   - `test-cases.md` に `N10ds` の行を足す
3. 規則にしないなら、実装の検査、`N10ds` のテスト、ガイドの 4 か所を直す。実装の変更もこのチケットで行う（マップの Notes「仕様の欠けを直すときに……」）。事前集約の `FROM` を何にするか（`sql-generation.md`）も決め直す。
4. `uv run pytest` を流す。
5. T24 セグメントを書く人向けの利用ガイドを執筆する（TASK-23） の「他チケットへの申し送り」の 1 行目が、このチケットで片付いたことを Resolution に書く。

---
元ファイル: `docs/wayfinder/tickets/T28-check10-metric-dataset.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 having のメトリックの dataset とサブセグメントの dataset の一致を、仕様の規則にするか決める（規則にする / 一致を求めない）
- [x] #2 規則にする場合は、segment-spec.md の検査 10、metric_having の docstring、test-cases.md の N10ds の行を直す
- [x] #3 uv run pytest を流す
- [x] #4 T24 の申し送りの 1 行目（検査 10 の欠け）が片付いたことを Resolution に書く
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

メトリックの `dataset` とサブセグメントの `dataset` の一致を、仕様の規則にした。`segment-spec.md` の検査 10 に書いた。

- 起点をメトリックより細かくする形は採らない。注文 1 件を明細の数だけ数えるためである。
- 起点をメトリックより粗くする形も採らない。明細の述語が「集約する明細を絞る」と「注文を絞る」の 2 通りに読めるためである。
- 後者で書きたかった問いは、T58（計算列）で扱う。

ガイドの 4 か所は変えていない。`uv run pytest` は 257 件すべて通った。

### Resolution

**メトリックの `dataset` とサブセグメントの `dataset` の一致を、仕様の規則にする。** `segment-spec.md` の検査 10 に書いた。

#### 決定 1: 一致を規則にする

一致を外す向きは 2 つあり、どちらも採らない。

| 向き | 例 | 採らない理由 |
| --- | --- | --- |
| 起点がメトリックより細かい | 起点 `fact_order_lines`、メトリック `order_count`（`fact_orders`） | 注文 1 件を明細の数だけ数える。書ける問いは増えない |
| 起点がメトリックより粗い | 起点 `fact_orders`、メトリック `item_count`（`fact_order_lines`） | 明細の述語が「集約する明細を絞る」と「注文を絞る」の 2 通りに読める。1 つの書き方では書き分けられない |

2 つ目の向きの反例を示す。問いは「配送済みの注文について、DVD の点数の合計が 3 以上の会員」で、起点は `fact_orders`、メトリックは `item_count`（`SUM(fact_order_lines.QTY)`）である。メトリックが明細の値を読むには、明細を `JOIN` する必要がある。そのとき `fact_order_lines.CATEGORY = DVD` の述語は、次の 2 通りに描ける。

```sql
-- C1: JOIN した明細の行を絞る。DVD の明細の点数だけを足す
FROM fact_orders AS o
JOIN fact_order_lines AS l ON l.ORDER_ID = o.ORDER_ID
WHERE l.CATEGORY = 'DVD'
  AND EXISTS (SELECT 1 FROM fact_shipments s
              WHERE s.ORDER_ID = o.ORDER_ID AND s.STATUS = 'delivered')
```

```sql
-- C2: 注文を絞る。DVD を含む注文の、全明細の点数を足す
FROM fact_orders AS o
JOIN fact_order_lines AS l ON l.ORDER_ID = o.ORDER_ID
WHERE EXISTS (SELECT 1 FROM fact_order_lines l2
              WHERE l2.ORDER_ID = o.ORDER_ID AND l2.CATEGORY = 'DVD')
  AND EXISTS (SELECT 1 FROM fact_shipments s
              WHERE s.ORDER_ID = o.ORDER_ID AND s.STATUS = 'delivered')
```

C1 が好ましい問いも、C2 が好ましい問いもある。どちらにも決め打ちできない。明細の無い注文を `COUNT(*)` が 1 行と数えないよう、`JOIN` は `INNER JOIN` にする必要もある。

起点を明細に置く（一致を保つ）場合も、いまの文法では書き分けられない。C1 は明細 → 注文 → 配送の `(N:1)(1:N)` の経路が要り、検査 15 で落ちる。C2 は明細 → 注文 → 明細の経路が要る。検査 15 で落ちるうえ、`fact_order_lines.CATEGORY` と書くと起点自身の列と区別できない。

2 つ目の向きで書きたかった問いは、T58 semantic model に計算列を足す（TASK-60） で扱う。祖先のデータセットに集計の計算列を足せば、起点とメトリックの一致を保ったまま、2 通りの解釈を書き分けられる。

#### 直したところ

| 場所 | 内容 |
| --- | --- |
| `docs/spec/segment-spec.md` 検査 10 | 「そのメトリックの `dataset` が `aggregate_subsegment` の `dataset` と一致する」を足した。番号は変えていない。ガイドが検査 10 のエラー文を載せているため |
| `docs/spec/segment-spec.md` Having の Important Notes | 同じ規則を 1 行足した |
| `docs/spec/sql-generation.md`「多段キー解決とJOINの共有」 | 例のメトリックを `order_count` から `order_count_by_lines`（`dataset: fact_order_lines`）に替えた。`order_count` はガイドで `fact_orders` のメトリックなので、新しい検査 10 で落ちる |
| `src/pickset/compile/resolver.py` の `_resolve_metric_having` | docstring から「dataset の一致は仕様に無い判断である」を消した |
| `docs/test-plan/test-cases.md` | `N10ds` の行を足した |

ガイドの 4 か所（`authoring.md` の 2 か所、`authoring-tutorial.md`、`modeling.md`）は、規則の裏付けを得たので変えていない。`uv run pytest` は 257 件すべて通った。

T24 セグメントを書く人向けの利用ガイドを執筆する（TASK-23） の「他チケットへの申し送り」の 1 行目（検査 10 の欠け）は、このチケットで片付いた。

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| メトリック式は、メトリックの `dataset` から一側へのホップだけで届く列を参照する | `semantic-model.md` 検査 12 | 検査で保証される |
| メトリックの `dataset` と起点が一致する | `segment-spec.md` 検査 10（このチケットで追加） | 検査で保証される。`tests/test_resolver.py` の `N10ds` |
| 起点がメトリックより細かいと二重計上する | T1 決定 7 の fan-out の表から導いた | **未検査。** 検査 10 で落ちるため、生成 SQL は無い |

#### 他チケットへの申し送り

| 申し送り先 | 内容 |
| --- | --- |
| T58 semantic model に計算列を足す（TASK-60） | このセッションでユーザーが決めた計算列の前提。付け先はどのデータセットでもよい。種類は少なくとも集計と行レベルの計算の 2 つ。宣言は semantic model だけで行い、セグメント仕様にインラインで書く形は入れない。用語に「Trait」は使わない |
| 同上 | `authoring.md`「メトリックと述語が別々の子を要る問い」は、計算列が入ると、エスケープハッチを使わずに書ける。T58 で計算列を仕様に入れるなら、この節を書き直す |
<!-- SECTION:FINAL_SUMMARY:END -->
