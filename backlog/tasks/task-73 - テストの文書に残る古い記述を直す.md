---
id: TASK-73
title: テストの文書に残る古い記述を直す
status: 対応待ち
assignee: []
created_date: '2026-12-28T07:22:00Z'
updated_date: '2026-12-28T07:45:49Z'
field_updated_at:
  content: '2026-12-28T07:45:49.232Z'
labels: []
dependencies: []
ordinal: 73000
workflow_history:
  - at: '2026-12-28T07:22:01Z'
    status: 対応待ち
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
TASK-68 の作業で見つかった。test-structure.md は、形の崩れた semantic model と UPDATE/DELETE の扱い、検査の番号、CASES にだけある ID の一覧が古い。test-cases.md には N9hv、N9hvr、N31op、N32* が無い。why-this-test-structure.md の「依存の向き」「網羅の測り方」は、見直しの条件に当たった可能性がある。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 【下書き・発注者チェック待ち】test-structure.md と test-cases.md の該当箇所が tests/ の内容と一致する
- [ ] #2 【下書き・発注者チェック待ち】見直しの条件に当たる2項目について、見直すかどうかを記録する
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
ネクストアクション: 発注者が受け入れ条件の下書きを確認して承認する。
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
author: @班長
created: 2026-12-28T07:45:49Z

---

TASK-68 の残課題の追記: test-cases.md の「5. 空けたままにするセル」の2行が古い。本文に無かったため、ここに記録する。

---
<!-- COMMENTS:END -->
