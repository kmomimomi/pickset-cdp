---
id: TASK-52
title: T50 CONTEXT.md の population の定義を直す
status: 対応待ち
assignee: []
created_date: '2026-12-26T18:16:45Z'
updated_date: '2026-12-28T07:13:30Z'
field_updated_at:
  status: '2026-12-28T06:22:25.230Z'
  labels: '2026-12-26T18:39:08.947Z'
  content: '2026-12-28T07:13:30.828Z'
labels:
  - wayfinder:task
milestone: m-2
dependencies:
  - TASK-49
  - TASK-50
references:
  - アーキテクチャ文書と用語集
  - 仕様書
ordinal: 52000
workflow_history:
  - at: '2026-12-26T18:16:46Z'
    status: To Do
  - at: '2026-12-28T06:22:25Z'
    from: To Do
    status: 対応待ち
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`CONTEXT.md` の population の定義は、判定の単位と配信先の単位を混ぜている。T46〜T49 の決定に合わせて直す。

### 背景

「母集団」は、次の 2 つの意味で使われている。

- 条件を評価して、該当/非該当を決める行の単位（判定の単位）
- 配信先として、そのまま送れる単位（配信先の単位）

ケース C では 2 つが一致せず、ケース A・B では一致する。`delivery_key` は予約済みで、`population_key` とは別と書かれている。

### やること

1. T46〜T49 の Resolution を読む。
2. `CONTEXT.md` の population、population_key、delivery_key の項を直す。用語が増えるなら、追記する。
3. `docs/spec/` の用語の使い方が `CONTEXT.md` と食い違う箇所を探し、一覧を Resolution に書く。仕様本文は直さない。
4. 後置、内置を用語にするかを決める。

---
元ファイル: `docs/wayfinder/tickets/T50-context-population-term.md`

### ケースの説明

例は、人（user_id）と契約（contract_id）があり、1人が複数の契約を持つ業種である。
ケース B は「決済アプリを使った人のうち、2020年以降に開始した契約を持つ人を抽出し、その契約に配信する」場面である。
ケース A と C は、同じ例で判定の単位と配信先の単位が人と契約のどちらになるかを変えた場面である。
A と C がそれぞれどの組み合わせかは、リポジトリに記録が無い（docs/wayfinder/map-population-and-delivery-unit.md）。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 T46〜T49 の Resolution を読む
- [ ] #2 CONTEXT.md の population、population_key、delivery_key の項を直し、用語が増えるなら追記する
- [ ] #3 docs/spec/ で CONTEXT.md と用語の使い方が食い違う箇所を一覧にして Resolution に書く（仕様本文は直さない）
- [ ] #4 後置、内置を用語にするか決める
- [ ] #5 【下書き・発注者チェック待ち】直した定義が TASK-47〜50 の決定と食い違わないことを、決定ごとの対応表で示す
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
ネクストアクション: 発注者が、直した概要と受け入れ条件の下書きを確認して承認する。
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
created: 2026-12-28T06:48:24Z

---

> ケース C では 2 つが一致せず、ケース A・B では一致する。delivery_key は予約済みで、population_key とは別と書かれている。

ケースABCの定義がこのチケットにないから、何の話かわかりませんでした。

---

author: @班長
created: 2026-12-28T07:13:04Z

---

ご指摘を受けて、概要にケースの説明を足した。ケース A と C の具体的な組み合わせは記録が無いため、TASK-47 の議論で定義し直す。このチケットは TASK-49 と TASK-50 の完了後にしか着手できない。

---
<!-- COMMENTS:END -->
