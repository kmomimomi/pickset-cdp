---
id: TASK-1
title: C1 生成 SQL 規則の規範レベルを決める
status: Done
assignee: []
created_date: '2026-12-26T18:16:10Z'
updated_date: '2026-12-26T18:41:58Z'
field_updated_at:
  labels: '2026-12-26T18:38:47.794Z'
  content: '2026-12-26T18:41:58.380Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies: []
references:
  - 仕様書
  - テストケースと-golden
decisions:
  - decision-1
ordinal: 1000
workflow_history:
  - at: '2026-12-26T18:16:11Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`sql-generation.md` はどこまでを規範として固定するか。`test-cases.md` の Golden cases に期待 SQL 文字列を書けるようにするのが最終目的。

- SQL テキストの正規形まで固定する
- 構造だけ固定し、識別子は実装裁量にする
- 論理プランの定義も含める

---
元ファイル: `docs/wayfinder/tickets/C1-normative-level.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 sql-generation.md が SQL テキストの正規形まで固定するか、構造だけを固定して識別子を実装裁量にするかを決める
- [x] #2 論理プランの定義を sql-generation.md に含めるかを決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

SQL テキストの正規形まで規範として固定する。

- 3 層構造、サブセグメントのテンプレート、CTE 識別子の命名規則、`op` と SQL の対応表を規範にする。
- これで `test-cases.md` の各行に期待 SQL を一意に書ける。
- 論理プランは含めない。`CONTEXT.md` が別の概念として定義済みである。
- 最適化を許すかは T14 で別に決める。

### Resolution

**SQL テキストの正規形まで固定する。** 3 層構造、サブセグメントのテンプレート、CTE 識別子の命名規則、`op` から SQL への対応表を全部規範にする。実装の仕様は「正規形を出すこと」になる。これにより、`test-cases.md` の各行に期待 SQL を一意に書ける。

最適化（CTE の inline 化など）を許すかどうかは別の決定として切り出す（T14 最適化の許容範囲を決める（TASK-12））。論理プランは `sql-generation.md` の範囲に含めない（`CONTEXT.md` が別概念として定義済み）。
<!-- SECTION:FINAL_SUMMARY:END -->
