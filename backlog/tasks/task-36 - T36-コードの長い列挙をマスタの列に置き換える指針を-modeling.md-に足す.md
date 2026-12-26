---
id: TASK-36
title: T36 コードの長い列挙をマスタの列に置き換える指針を modeling.md に足す
status: Done
assignee: []
created_date: '2026-12-26T18:16:34Z'
updated_date: '2026-12-26T18:42:13Z'
field_updated_at:
  labels: '2026-12-26T18:39:03.459Z'
  content: '2026-12-26T18:42:13.673Z'
labels:
  - wayfinder:task`（HITL。下の「ユーザーに確かめること」を聞く）
milestone: m-1
dependencies: []
references:
  - 利用ガイド
decisions:
  - decision-136
ordinal: 36000
workflow_history:
  - at: '2026-12-26T18:16:35Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

マーケターがコードを何百個も `in` に並べなくて済むように、データチームは何を宣言すればよいか。`docs/guide/modeling.md` に書く。

### 背景

一般的なユースケースでは、商品コードを 1 つの条件に何百個も並べる書き方がある。セグメントの名前は商品の分類名で、条件はそれを展開したコードの列である。

pickset では、コードを分類する列をマスタのデータセットに持たせれば、到達列 1 つで書ける。

```yaml
# 列挙で書く
where: {kind: predicate, field: "dim_products.PRODUCT_ID", op: in, value: [P001, P002, P003]}  # 実際は数百個

# マスタの分類の列で書く
where: {kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
```

このガイドの寄せる・寄せないの節と同じく、決めるのはデータチームである。ガイドは、マーケターの書き方がどう変わるかを示す。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 1 つの条件にコードを何百個も並べる書き方がある | どの文書にも書かれていない | **未検査。** 一般的なユースケースについての仮説 |

### ユーザーに確かめること

1. 分類の列を保守する人の候補。担当者の案は、データチーム、商品マスタの持ち主、マーケターが表（CSV など）で持つ、の 3 つ。
2. 1 つのコードが複数の分類に入る場合（分類同士が重なる場合）まで書くか。書くなら、列 1 本では足りず、`modeling.md` の「多対多はブリッジ表に分ける」につなぐ。
3. 節の位置。担当者の案は「population に列を寄せるか決める」の後。

### やること

1. 通販モデルで、列挙の前と後を YAML で並べる。分類の列が時期で変わる場合（商品の分類替え）は、`modeling.md` の「履歴を持つテーブルを結合する」とつなぐ。
2. 分類の列を誰が保守するか、を判断の材料として書く。
3. compile と DuckDB で結果を確かめる。T31 が閉じていれば、テストに足す。

---
元ファイル: `docs/wayfinder/tickets/T36-guide-code-list-to-master.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 分類の列を保守する人の候補を決める（データチーム / 商品マスタの持ち主 / マーケターが CSV などの表で持つ）
- [ ] #2 1 つのコードが複数の分類に入る場合まで書くか決める
- [ ] #3 節の位置を決める（案は「population に列を寄せるか決める」の後）
- [ ] #4 通販モデルで列挙の前と後を YAML で並べ、保守する人を判断の材料として書く
- [ ] #5 compile と DuckDB で結果を確かめる
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

ガイドには何も変更を加えない。理由はチケットに記録されていない。

### Resolution

ガイドに何も変更を加えない。
<!-- SECTION:FINAL_SUMMARY:END -->
