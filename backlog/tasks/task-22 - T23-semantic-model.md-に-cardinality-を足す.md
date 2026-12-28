---
id: TASK-22
title: T23 semantic-model.md に cardinality を足す
status: Done
assignee: []
created_date: '2026-12-26T18:16:25Z'
updated_date: '2026-12-26T18:42:08Z'
field_updated_at:
  labels: '2026-12-26T18:38:58.365Z'
  content: '2026-12-26T18:42:08.695Z'
labels:
  - wayfinder:task`（AFK）
milestone: m-3
dependencies: []
references:
  - 仕様書
documentation:
  - docs/wayfinder/research/R1-reached-field-syntax.md
decisions:
  - decision-106
ordinal: 22000
workflow_history:
  - at: '2026-12-26T18:16:25Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

T1 到達グラフと JOIN 導出規則を決める（TASK-7） の決定 7 を `semantic-model.md` に反映する。決める余地は残っていない。文面を書く作業である。

#### やること

- Relationships の Schema に `cardinality` を必須フィールドとして足す
- Enumerations に値域を足す。`many_to_one` / `one_to_many` / `one_to_one` の 3 つ
- Important Notes に 2 行足す
  - `cardinality` は `from` と `to` のどちらが多側かを定める。`from` / `to` の順序では定まらない
  - `many_to_many` は受けない。ブリッジ表を 1 つのデータセットとして宣言し、`many_to_one` 2 本に分解する
- Examples の 3 例すべてに `cardinality` を足す
- Complete Example の `rental_to_member` に足す
- 「Apache Ossie との差分」の拡張表に 1 行足す。Ossie は `from` を多側と規定して順序で表すが、pickset は明示宣言にする。Ossie の ROADMAP「Make Relationship Cardinality Explicit」（discussion #50）と同方向であることも書く

#### 決めること

- `many_to_many` を弾くのを Validation に足すか。値域の enum 検査（検査 3 相当）で足りるなら不要。番号体系は T5 到達に伴う検査の追加と番号体系を決める（TASK-51） が持つので、そちらに送る

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `cardinality` を必須で足し、値域は 3 つ | T1（TASK-7） の Resolution 7 | **未検査。** 文書に書くのがこのチケット |
| 現在の Relationships Schema に cardinality の記述が無い | `semantic-model.md` の Relationships（Schema と Important Notes を全文確認） | **未検査。** 文書の現状であり、記述の有無を検査する仕組みは無い |
| Ossie は `from` を多側と規定する | `research/R1-reached-field-syntax.md` の Ossie 節（spec.md の Relationships 表を引用した一次情報） | **未検査。** 外部仕様書の記述であり、本ツールは参照も検査もしない |
| Ossie の ROADMAP に cardinality 明示化がある | 同上（discussion #50 の一次情報） | **未検査。** 上流の将来項目であり、本ツールは追随を保証しない |
| 版は破壊的変更を許す | T2（TASK-18） の前提「版は `0.0.1` を書き換える。破壊的変更を許す」 | **未検査。** チケット上の合意であり、検査する仕組みは無い |

T17 テスト用 semantic model を改訂する（TASK-15） が `test-cases.md` のモデルに `cardinality` を足す。本チケットは宣言形式の文書だけを扱う。

---
元ファイル: `docs/wayfinder/tickets/T23-add-cardinality.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Relationships の Schema に必須フィールド `cardinality` を足す
- [x] #2 Enumerations に `many_to_one` / `one_to_many` / `one_to_one` を足す
- [x] #3 Important Notes に、多側の定め方と `many_to_many` を受けないことの 2 行を足す
- [x] #4 Examples の 3 例と Complete Example の `rental_to_member` に `cardinality` を足す
- [x] #5 「Apache Ossie との差分」の拡張表に 1 行足す
- [x] #6 `many_to_many` を弾く検査を Validation に別に足すか決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

- 「やること」はすべて、T5 が検査番号の再編と同時に `semantic-model.md` へ反映した。
- `many_to_many` の専用検査は追加しない。
- 理由は、enum の値域検査（検査 3）を `cardinality` に広げれば、そのまま落ちるためである。

### Resolution

T5（TASK-51） が検査番号の再編と同時に、本チケットの「やること」（Schema・Enumerations・Important Notes・Examples・Complete Example・Ossie 差分表）をすべて `semantic-model.md` に反映した。

「決めること」（`many_to_many` を弾く検査を別に足すか）は、値域の enum 検査（`semantic-model.md` 検査 3、`cardinality` にも対象を広げた）で足りると判断した。enum の値域が 3 つのみなので `many_to_many` は検査 3 でそのまま落ちる。専用の検査は追加しない。
<!-- SECTION:FINAL_SUMMARY:END -->
