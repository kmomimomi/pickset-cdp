---
id: TASK-33
title: T33 「0 件」の形を authoring.md で前に出す
status: Done
assignee: []
created_date: '2026-12-26T18:16:32Z'
updated_date: '2026-12-26T18:42:12Z'
field_updated_at:
  labels: '2026-12-26T18:39:02.283Z'
  content: '2026-12-26T18:42:12.537Z'
labels:
  - wayfinder:task`（HITL。下の「ユーザーに確かめること」を聞く）
milestone: m-1
dependencies: []
references:
  - 利用ガイド
decisions:
  - decision-135
ordinal: 33000
workflow_history:
  - at: '2026-12-26T18:16:33Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

「関連するデータが 1 件以上ある / 1 件も無い」は、実務で最も多い条件の形である。`docs/guide/authoring.md` でこの形を探しやすくするには、どう組み直すか。

### 背景

一般的なユースケースでは、条件の大半が「関連テーブルに、条件を満たす行が 1 件以上ある / 0 件」の形になる。例は次のとおり。

- 過去 N 日に配信 X を受けた人（1 件以上）
- 過去 90 日に提案を受けていない人（0 件）
- 配信禁止の登録が無い人（0 件）

pickset では、この形を 4 通りに書ける。今のガイドでは、別々の節に散っている。

| 書き方 | 0 件の人 | ガイドの場所 |
| --- | --- | --- |
| `attribute_subsegment` の `where` で多側へ辿る（`EXISTS`） | 選べない。`not` で包むと「条件を満たさない行が 1 件以上ある」になる | `authoring.md`「多側への到達を `not` で包むときの注意」 |
| `aggregate_subsegment` で `having: {name: order_count, op: gte, value: 1}` | — | `authoring.md`「同じ集合を 2 通りに書ける場面」 |
| `aggregate_subsegment` で `having: {name: order_count, op: eq, value: 0}` | 選べる。メトリックに `default_value: 0` が要る | `authoring.md`「多側への到達を `not` で包むときの注意」の後半に、本文として載っている。`modeling-tutorial.md`「3. 注文したことがない会員を選ぶ」も同じ話題 |
| `except` で、全会員から「多側へ辿って 1 件以上ある会員」を引く | 選べる。メトリックも `default_value` も要らない | どこにも無い |

4 つ目は、次の形で M2, M4, M5 を返した。「全会員」を表すノードが無いので、`MEMBER_ID is_not_null` で代用している。

```yaml
kind: except
nodes:
  - kind: attribute_subsegment
    where: {kind: predicate, field: MEMBER_ID, op: is_not_null}
  - kind: attribute_subsegment
    where: {kind: predicate, field: "fact_orders.AMOUNT", op: gt, value: 10000}
```

`not` の注意で使ったデータでは、`not(fact_orders.AMOUNT > 10000)` は M1, M2 を返した。「1 万円超の注文が 1 件も無い会員」（`order_count eq 0`）は M2, M4, M5 を返した。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 条件の大半が「1 件以上 / 0 件」の形である | どの文書にも書かれていない | **未検査。** 一般的なユースケースについての仮説 |
| 多側への到達を包む `not` は NNF の後、`EXISTS` の内側に入る | T1（TASK-7） の決定、`docs/guide/authoring.md` | **未検査** |

### ユーザーに確かめること

1. 新しい節を作るか、目次から既存の節へ誘導するか。担当者の案は、目次の直後に「1 件以上ある / 1 件も無い」と書き方の対応表を置く形。
2. 4 つ目の `except` の形を載せるか。載せるなら、`is_not_null` で全会員を表す書き方を勧めてよいか。

### やること

1. 上の 2 点に沿って節を組む。
2. 0 件の側は `having eq 0` で書く、を結論として先に置く。`not` で包む形との違いは、上の結果の表で示す。
3. compile と DuckDB で結果を確かめる。T31 が閉じていれば、テストに足す。

---
元ファイル: `docs/wayfinder/tickets/T33-guide-zero-rows-first.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 新しい節を作るか、目次から既存の節へ誘導するか決める
- [ ] #2 except で全会員から引く形を載せるか決める（載せるなら is_not_null で全会員を表す書き方を勧めるか）
- [ ] #3 0 件の側は having eq 0 で書くという結論を先に置き、not で包む形との違いを表で示す
- [ ] #4 compile と DuckDB で結果を確かめる
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

このチケットは取り下げた。作業をやる意味が無くなった、という理由である。

### Resolution

このチケットの作業をやる意味を感じなくなったから取り下げる。
<!-- SECTION:FINAL_SUMMARY:END -->
