---
id: TASK-75
title: beads の残った設定とデータの扱いを決める
status: 対応待ち
assignee: []
created_date: '2026-12-28T07:22:02Z'
labels: []
dependencies: []
ordinal: 75000
workflow_history:
  - at: '2026-12-28T07:22:03Z'
    status: 対応待ち
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
TASK-71 で trial/beads を削除した後も、共有の git 設定 core.hooksPath が pickset-cdp/.beads/hooks を指し、コミットのたびに bd が動く。beads.role の設定と pickset-cdp/.beads も残っている。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 【下書き・発注者チェック待ち】core.hooksPath、beads.role、pickset-cdp/.beads を残すか消すか決める
- [ ] #2 【下書き・発注者チェック待ち】決定どおりになっていることを git config と git status で確認する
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
