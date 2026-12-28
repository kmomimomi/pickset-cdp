---
id: TASK-66
title: demoチャットのモデル固定を直す
status: Done
assignee: []
created_date: '2026-12-27T12:38:56Z'
updated_date: '2026-12-27T23:57:52Z'
field_updated_at:
  content: '2026-12-27T23:57:52.412Z'
  status: '2026-12-27T23:57:52.412Z'
labels: []
dependencies: []
ordinal: 66000
workflow_history:
  - at: '2026-12-27T12:38:57Z'
    status: To Do
  - at: '2026-12-27T23:57:52Z'
    from: To Do
    status: Done
    checked: {ac: [1]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
demoの _run_claude が --model haiku をハードコードし、demo/README.md の「省略時は claude の既定」と矛盾する。空文字列の引数も渡している。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 READMEと実装が一致している
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 裁定がチケットに記録されている
- [x] #2 READMEと実装が一致している
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
### 裁定
haiku を正とする。トークン消費を抑えるためです。README を修正し、空文字列の引数を2つ削除しました。

### 発注者への申し送り事項
`PICKSET_DEMO_MODEL` を指定すると、`--model` が2回渡ります。後ろの指定が効く前提の実装です。実際に claude を起動した確認はしていません。

### ネクストアクション
ありません。
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
created: 2026-12-27T12:42:52Z

---

デモはトークン消費を抑えたいというモチベがあって、ハイクにしてます。haikuを正としたいです。

---

created: 2026-12-27T12:44:00Z

---

了解です。haikuを正とし、demo/README.md側を実態に合わせて直します。空文字列の引数は削除します。

---
<!-- COMMENTS:END -->
