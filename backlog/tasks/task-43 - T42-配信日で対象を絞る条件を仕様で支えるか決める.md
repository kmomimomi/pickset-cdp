---
id: TASK-43
title: T42 配信日で対象を絞る条件を仕様で支えるか決める
status: To Do
assignee: []
created_date: '2026-12-26T18:16:39Z'
updated_date: '2026-12-28T07:13:25Z'
field_updated_at:
  status: '2026-12-28T07:13:12.026Z'
  labels: '2026-12-26T18:39:05.816Z'
  content: '2026-12-28T07:13:25.898Z'
labels:
  - wayfinder:grilling
milestone: m-1
dependencies:
  - TASK-42
references:
  - アーキテクチャ文書と用語集
  - 仕様書
ordinal: 43000
workflow_history:
  - at: '2026-12-26T18:16:40Z'
    status: To Do
  - at: '2026-12-28T06:22:23Z'
    from: To Do
    status: 対応待ち
  - at: '2026-12-28T07:13:12Z'
    from: 対応待ち
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

「配信日の『日』が 24 なら会員 ID の末尾 0・1、25 なら 2・3……」のように、配信日で対象を切り替える条件を、誰の責務にするか。Authoring の責務なら、述語で書けるようにするか、エスケープハッチに任せるか。

### 背景

一般的なユースケースでは、配信日で出す日を絞る出力がある。代表的な形は次のとおりである。

| 配信日の日 | 会員 ID の末尾 |
| --- | --- |
| 24 | 0, 1 |
| 25 | 2, 3 |
| 26 | 4, 5 |
| 27 | 6, 7 |
| 28 | 8, 9 |

1 か月分の対象を 5 日に分けて、1 日の配信量をならすためと読める。一致しない日は 0 件で成功する。ほかに、偶数月と奇数月、月の指定、曜日の指定、第 n 週の指定がある。

日付を SQL に直書きする形もある。初回の配信日や全体の終了日を書き、人が書き換えて使う。

`CONTEXT.md` は、Orchestration の責務に「いつ」、配信枠の調整、A/B テストのための集団の分割を挙げている。配信量をならすための日ごとの分割は、これに当たる可能性がある。

今の pickset では、エスケープハッチで書ける。下の式を `tests/fixtures/semantic_model.yaml` のモデル（`MEMBER_ID` は `String`）で compile した。

```yaml
kind: attribute_subsegment
where:
  kind: sql
  expression: >-
    (EXTRACT(DAY FROM CURRENT_DATE + INTERVAL '1' DAY) = 24 AND RIGHT({{ MEMBER_ID }}, 1) IN ('0', '1'))
    OR (EXTRACT(DAY FROM CURRENT_DATE + INTERVAL '1' DAY) = 25 AND RIGHT({{ MEMBER_ID }}, 1) IN ('2', '3'))
    OR (EXTRACT(DAY FROM CURRENT_DATE + INTERVAL '1' DAY) = 26 AND RIGHT({{ MEMBER_ID }}, 1) IN ('4', '5'))
    OR (EXTRACT(DAY FROM CURRENT_DATE + INTERVAL '1' DAY) = 27 AND RIGHT({{ MEMBER_ID }}, 1) IN ('6', '7'))
    OR (EXTRACT(DAY FROM CURRENT_DATE + INTERVAL '1' DAY) = 28 AND RIGHT({{ MEMBER_ID }}, 1) IN ('8', '9'))
```

生成 SQL の `CURRENT_DATE` を日付リテラルに置き換え、`tests/fixtures/duckdb` のデータで実行した。fixture の会員 8 人は、ID の末尾がすべて 0 である（`M0000100` など）。

| 実行日 | 配信日の日 | 返った会員 |
| --- | --- | --- |
| 2026-10-23 | 24 | 8 人全員（末尾 0） |
| 2026-10-24 | 25 | 0 人 |
| 2026-10-26 | 27 | 0 人 |
| 2026-10-29 | 30 | 0 人（分岐の外） |

末尾で分かれることは、このデータでは確かめられない。`RIGHT` は `MEMBER_ID` が文字列のときだけ動く。`+ INTERVAL '1' DAY` を直書きしているので、T41 で基準日を決めても追従しない。

### 決めること

1. Authoring と Orchestration のどちらの責務か。Orchestration なら、このチケットと T35 を閉じ、マップの Out of scope に移す。コントロールグループと件数の絞り込み（マップの Not yet specified）も同じ基準で振り分ける。
2. Authoring の責務なら、述語で書けるようにするか。今の構造には 2 つの制約がある。
   - 述語の左辺に書けるのは field 名だけである（`segment-spec.md` の Predicate Expressions）。「配信日の日 = 24」は行に依存しない条件で、左辺に置く field が無い。
   - 末尾の取り出し（`RIGHT(MEMBER_ID, 1)`）には計算した field が要る。`semantic-model.md` の Fields は `expression` を「単純な列参照のみ」としている。
   どちらかを緩めるか、新しい `kind` を足すか、エスケープハッチに任せるかを決める。
   末尾の取り出しは、T58 semantic model に計算列を足す（TASK-60） の行レベルの計算列で書ける見込みがある。
3. 一致しない日に 0 件を返すことは、述語の意味から従う。仕様の文で改めて保証するか。
4. 初回の配信日などを直書きして人が書き換える運用は、T40 値だけを替える複製をパラメータで支えるか決める（TASK-41） で扱うか。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 配信枠の調整と集団の分割は Orchestration の責務である | `CONTEXT.md` のサブドメインの定義 | **未検査。** 用語集の定義 |
| 述語の左辺は field 名である | `segment-spec.md` Predicate Expressions の Schema | 検査で保証される。検査 6 / 8 が field 名を確かめる |
| field の `expression` は単純な列参照のみ | `semantic-model.md` Fields | **未検査。** 仕様の定義 |
| エスケープハッチの式の意味は検査されない | `segment-spec.md` Escape Hatches | **検証しないと明記されている** |

### やること

1. T41 の決定を読み、最初に 1 を聞く。
2. Authoring の責務で、仕様に入れると決めたら、`segment-spec.md` と `sql-generation.md` に書く。golden ファイルを作り、`PENDING` に入れる。
3. Orchestration の責務と決めたら、このチケットと T35 を閉じ、Out of scope に 1 行ずつ書く。
4. T35 に、ガイドに書く形を申し送る。

---
元ファイル: `docs/wayfinder/tickets/T42-delivery-day-gating.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 配信日で対象を切り替える条件は Authoring と Orchestration のどちらの責務か決める
- [ ] #2 Authoring の責務なら書き方を決める（述語の制約を緩める / 新しい kind を足す / エスケープハッチに任せる）
- [ ] #3 一致しない日に 0 件を返すことを仕様の文で保証するか決める
- [ ] #4 直書きの日付を人が書き換える運用を T40 で扱うか決める
- [ ] #5 T35 にガイドに書く形を申し送る（Orchestration なら T35 も閉じて Out of scope に書く）
- [ ] #6 仕様に入れる場合は segment-spec.md と sql-generation.md に反映し、golden ファイルを PENDING に入れる
- [ ] #7 接触頻度をならす方法を、オーサリングで行う場合とオーケストレーションで行う場合のそれぞれで整理し、比較を発注者に報告する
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
ネクストアクション: 依存するチケットの完了を待って班長が着手する。
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
created: 2026-12-28T06:44:54Z

---

そもそもこのユースケースにある「接触頻度をならす」というのを実現する時に、おーさりんぐであればどうあるべきか、オーケストレーションであればどうあるべきか、をそれぞれ考えると言う方向で検討してください。

その比較が出来上がった状態で発注者に報告をしてください。

---

author: @班長
created: 2026-12-28T07:13:00Z

---

発注者の指示を受けて比較の条件を追加し、下書きの印を外した。依存する TASK-42 の完了後に着手する。

---
<!-- COMMENTS:END -->
