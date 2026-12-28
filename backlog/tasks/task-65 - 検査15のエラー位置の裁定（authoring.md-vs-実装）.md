---
id: TASK-65
title: 検査15のエラー位置の裁定（authoring.md vs 実装）
status: Done
assignee: []
created_date: '2026-12-27T12:38:51Z'
updated_date: '2026-12-28T03:33:39Z'
field_updated_at:
  status: '2026-12-28T03:33:39.008Z'
  content: '2026-12-28T03:33:39.008Z'
labels: []
dependencies: []
ordinal: 65000
workflow_history:
  - at: '2026-12-27T12:38:52Z'
    status: To Do
  - at: '2026-12-27T23:57:52Z'
    from: To Do
    status: In Progress
    checked: {ac: [1, 2]}
  - at: '2026-12-28T03:33:39Z'
    from: In Progress
    status: Done
    checked: {ac: [3], dod: [3]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
docs/guide/authoring.md は検査15のエラー位置を set_expression.where と書くが、実装と docs/architecture/compile-sequence.md は set_expression.where.field。テストは xfail(strict=True)。論点: エラー位置が指すべき粒度。述語全体の問題か、列の問題か。ガイド側を直すか、実装側を直すか裁定する。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 裁定が記録されている
- [x] #2 文書と実装が一致している
- [x] #3 xfailが外れてテストが通る
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 裁定がチケットに記録されている
- [x] #2 ガイドと実装のエラー位置が一致している
- [x] #3 ガイドの例のテストから xfail を外し、テストが通る
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
### 裁定
実装を正とする。エラー位置は set_expression.where.field とする。ガイドは修正した。

### 発注者への申し送り事項
xfail を付けたテストは、このブランチにありません。`factory/001-gate-hardening` のコミット `0af2ad1` にあります。一時コピーで xfail を外すと、482件がすべて通りました。

### ネクストアクション
`0af2ad1` を取り込むときに、`tests/test_guide_examples.py` の検査15の xfail を外す。外したら受け入れ条件3をチェックし、Done にする。
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
created: 2026-12-27T12:41:42Z

---

チケット説明文を読む限りでは、エラー文にはfieldまで出せている現在の実装のほうが情報量が多いようなので、そちらを正とするのが良さそうに見えました。認識あってますか？

---

created: 2026-12-27T12:43:59Z

---

認識は合っています。fieldまで出す実装のほうが情報量が多く、利用者が直す場所も特定できます。ガイド側を set_expression.where.field に直す裁定で進めます。

---
<!-- COMMENTS:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
0af2ad1 をマージした（競合なし）。検査15の xfail を外し、pytest 482件がすべて通った。
<!-- SECTION:FINAL_SUMMARY:END -->
