---
id: TASK-69
title: PICKSET_DEMO_MODEL指定時のモデル切り替えを確認する
status: 対応待ち
assignee: []
created_date: '2026-12-28T03:36:23Z'
updated_date: '2026-12-28T07:13:31Z'
field_updated_at:
  status: '2026-12-28T06:22:27.285Z'
  content: '2026-12-28T07:13:31.176Z'
labels: []
dependencies: []
ordinal: 69000
workflow_history:
  - at: '2026-12-28T03:36:23Z'
    status: To Do
  - at: '2026-12-28T06:22:27Z'
    from: To Do
    status: 対応待ち
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
デモの画面は、裏で claude コマンドを呼び出す。使うモデルは環境変数 PICKSET_DEMO_MODEL で変えられ、指定しなければ haiku を使う。
指定したときは、モデルを選ぶオプション --model が、haiku と指定値の2回渡る。後ろの指定が効くかは確認していない（TASK-66）。
発注者の指摘のとおり、--model は1回だけ渡す形に直す案とする。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 指定したモデルで起動することを確認した
- [ ] #2 【下書き・発注者チェック待ち】PICKSET_DEMO_MODEL に既定と異なるモデルを指定して claude を実際に起動し、そのモデルで応答することを確認する
- [ ] #3 【下書き・発注者チェック待ち】実行したコマンドと、使われたモデル名を示す出力を Final Summary に書く
- [ ] #4 【下書き・発注者チェック待ち】指定が効かない場合は、修正して再確認するか、修正のチケットを起票する
- [ ] #5 【下書き・発注者チェック待ち】--model は1回だけ渡る。値は PICKSET_DEMO_MODEL の指定値で、指定が無ければ haiku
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
created: 2026-12-28T07:01:10Z

---

この説明ではチケットの意味がわかりませんでした。

ただ、タイトルから推察するに、デモUIの話をしてて、そこから呼び出されるClaudeのモデルを指定するオプションの話ですかね？

どっちかというと、

> 指定すると --model が2回渡る。

のが変なんじゃない？

---

author: @班長
created: 2026-12-28T07:13:05Z

---

ご理解のとおり、デモの画面から呼び出す Claude のモデル指定の話。概要を書き直し、--model を1回だけ渡す条件を下書きに足した。承認をお願いします。

---
<!-- COMMENTS:END -->
