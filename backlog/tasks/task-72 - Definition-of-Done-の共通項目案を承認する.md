---
id: TASK-72
title: Definition of Done の共通項目案を承認する
status: Done
assignee: []
created_date: '2026-12-28T06:59:21Z'
updated_date: '2026-12-28T07:29:01Z'
field_updated_at:
  status: '2026-12-28T07:14:02.128Z'
  content: '2026-12-28T07:29:01.307Z'
labels: []
dependencies: []
documentation:
  - doc-1
ordinal: 72000
workflow_history:
  - at: '2026-12-28T06:59:22Z'
    status: 対応待ち
  - at: '2026-12-28T07:14:01Z'
    checked: {ac: [1]}
  - at: '2026-12-28T07:14:02Z'
    from: 対応待ち
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Pickset のテスト基準になる definition_of_done の共通項目を、発注者が承認する。下書きは doc-1（backlog/docs/Definition-of-Done-共通項目の下書き.md）。

## 共通項目の案

1. 受け入れ条件をすべて確認した
   - 意味: チケットごとの受け入れ条件を、テストや実際の操作で1件ずつ確かめた。
2. uv run pytest、uv run ruff check、uv run lint-imports、uv run ty check、backlog doctor が成功する
   - 意味: テスト、書き方の検査、モジュール間の依存の検査、型の検査、Backlog のデータの検査がすべて通る。
3. 決定を伴う場合は、決定と理由を Final Summary か backlog decision に記録した（チケット本文の「Resolution」は Final Summary に書く）
   - 意味: 何をなぜ決めたかを、後から読んで分かる形で残した。決定がないチケットは対象外。
4. Final Summary に、変更点、理由、実行した確認と結果、申し送りを書いた
   - 意味: Final Summary を読めば、何を変えて何を確かめたかが分かる。
5. 未回答の質問が無い
   - 意味: チケットの Q&A の質問に、すべて回答が記録されている。
6. 残った問題を新しいチケットにした
   - 意味: やり残しを、完了するチケットのメモだけに残さない。
7. 工場長が受入試験のケースを消化し、受入OKにした
   - 意味: 作業した班長や職人とは別に、工場長が結果を確かめた。

main へのマージ、push、CI の成功は含めない。マージの条件が DoD の全チェックを求めるためである。

## 承認後の進め方

1. 発注者が Comment で「受入OK」と宣言する。
2. 班長が7件を backlog/config.yml の definition_of_done へ設定する。
3. 班長が受入OKの宣言をもってチケットをクローズする。

設定した項目は、新しく起票するチケットに入る。既存のオープンなチケットには --dod で追加する。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 発注者が共通項目案を確認し、Comment で「受入OK」を宣言する。修正がある場合は修正指示を残す。受入OKの後に definition_of_done へ設定してクローズする
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
ネクストアクション: ありません。
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
author: @班長
created: 2026-12-28T07:14:01Z

---

発注者が「受入OKです！」と回答した。definition_of_done に7件を設定し、オープンなチケットに --dod で追加した。

---

author: @工場長
created: 2026-12-28T07:29:00Z

---

工場長の受入判定: 受入OK。
共通項目案7件は、受け入れ条件確認、ゲート5種成功、決定記録、Final Summary記載、未回答質問なし、残課題のチケット化、工場長の受入OK、で過不足なしと判断する。
（班長が発注文から転記した）

---
<!-- COMMENTS:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
発注者の受入OK（2026-12-28 の Q1 回答「受入OKです！」）と工場長の受入OKを受けた。修正指示はない。
設定内容: backlog/config.yml の definition_of_done に次の7件を設定した。受け入れ条件の確認、ゲート5種の成功、決定の記録、Final Summary の記載、未回答の質問なし、残課題のチケット化、工場長の受入OK。
適用範囲: 新しく起票するチケットと、設定時点のオープンなチケット22件（--dod で追加）。Done のチケットには追加していない。
確認: 設定時に uv run pytest（482 passed）、ruff check、lint-imports、ty check、backlog doctor がすべて成功した。
申し送り: ありません。
<!-- SECTION:FINAL_SUMMARY:END -->

## Questions & answers

<!-- SECTION:QUESTIONS:BEGIN -->
### Q1

Asked 2026-12-28T07:07:34Z by @班長

> definition_of_done 共通項目案7件（Description に全文）のレビューをお願いします。
> 確認してほしい点は次の2つです。
> (1) 過不足: 足りない項目や、不要な項目はありませんか。
> (2) 文言: 意味が取りにくい項目や、直したい表現はありませんか。
> 項目7は受入OKを出す人を工場長としています。このチケットは発注者が受入OKを宣言するので、この文言でよいかも確認してください。
> よければ Comment に「受入OK」と書いてください。直す点があれば Comment に修正指示を書いてください。

Answered 2026-12-28T07:09:31Z

> 受入OKです！
<!-- SECTION:QUESTIONS:END -->
