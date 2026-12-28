---
id: TASK-52
title: T50 CONTEXT.md の population の定義を直す
status: 対応待ち
assignee: []
created_date: '2026-12-26T18:16:45Z'
updated_date: '2026-12-28T06:22:25Z'
field_updated_at:
  labels: '2026-12-26T18:39:08.947Z'
  content: '2026-12-28T06:22:25.231Z'
  status: '2026-12-28T06:22:25.230Z'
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
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 T46〜T49 の Resolution を読む
- [ ] #2 CONTEXT.md の population、population_key、delivery_key の項を直し、用語が増えるなら追記する
- [ ] #3 docs/spec/ で CONTEXT.md と用語の使い方が食い違う箇所を一覧にして Resolution に書く（仕様本文は直さない）
- [ ] #4 後置、内置を用語にするか決める
- [ ] #5 【下書き・発注者チェック待ち】直した定義が TASK-47〜50 の決定と食い違わないことを、決定ごとの対応表で示す
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
ネクストアクション: 発注者が受け入れ条件の下書き（【下書き・発注者チェック待ち】の項目）と、既存の項目をチェックして承認する。
<!-- SECTION:NOTES:END -->
