---
id: TASK-41
title: T40 値だけを替える複製をパラメータで支えるか決める
status: To Do
assignee: []
created_date: '2026-12-26T18:16:38Z'
updated_date: '2026-12-28T07:13:25Z'
field_updated_at:
  status: '2026-12-28T07:13:11.639Z'
  labels: '2026-12-26T18:39:05.044Z'
  content: '2026-12-28T07:13:25.539Z'
labels:
  - wayfinder:grilling
milestone: m-1
dependencies:
  - TASK-6
  - TASK-39
  - TASK-44
references:
  - 仕様書
ordinal: 41000
workflow_history:
  - at: '2026-12-26T18:16:38Z'
    status: To Do
  - at: '2026-12-28T06:22:22Z'
    from: To Do
    status: 対応待ち
  - at: '2026-12-28T07:13:11Z'
    from: 対応待ち
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

構造が同じで値だけが違うセグメントを、パラメータ付きのテンプレートで書けるようにするか。支えないなら、YAML のコピーで済ませる運用をガイドに書く。

### 背景

一般的なユースケースでは、値だけを替える複製が多い。

| 複製の単位 | 替える値 |
| --- | --- |
| テンプレートごと | 配信のキャンペーンコード、日数の窓 |
| 配信 1 回ごと | クーポン ID、郵便番号の先頭、期間の日付 |
| 月ごと | 有効期限（配信月の 3 か月後、2 か月後） |
| 施策ごと（3 点セットの複製） | 引き金のコード、既配信のキャンペーンコード |
| 月数の閾値ごと（3, 6, 9, 12, 15, 18, 24 か月以上） | 閾値 |

月ごとの複製では、値を毎月人が書き換えていた。有効期限は、配信月から計算できる値である。

pickset のメトリックは、パラメータを持たない（`semantic-model.md` の Metrics）。セグメント仕様にも、値を外から渡す手段は無い。

### 決めること

1. パラメータを入れるか。入れないなら、YAML の外で生成する運用（スクリプト、テンプレートエンジン）をガイドで勧めるか。
2. 入れるなら、パラメータを書ける場所（述語の `value`、`relative_date` の `offset`、`having` の `value`、エスケープハッチの中）。エスケープハッチの `{{ }}` は列参照のタグとして既に使われているので、記法が衝突しないようにする。
3. T39 の部品参照に引数を渡すか。
4. 月ごとの値のように、配信日から計算できる値をパラメータで扱うか。T43 で月単位の `relative_date` が入っていれば、そちらで足りるかを確かめる。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 値だけを替える複製が多い | どの文書にも書かれていない | **未検査。** 一般的なユースケースについての仮説 |
| メトリックはパラメータを持たない | `semantic-model.md` Metrics の Important Notes | **未検査。** 仕様の定義 |

### やること

1. R4、T39、T43 の結果を読み、上の 4 点を決める。
2. 入れると決めたら、`segment-spec.md` に書く。`test-cases.md` の行と golden ファイルを作り、`PENDING` に入れる。入れないなら、ガイドに運用を書くチケットを足す。

---
元ファイル: `docs/wayfinder/tickets/T40-segment-parameters.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 パラメータを入れるか決める（入れないなら、スクリプトやテンプレートエンジンで YAML を生成する運用を勧めるか）
- [ ] #2 パラメータを書ける場所を決める（述語の value、relative_date の offset、having の value、エスケープハッチの中。{{ }} タグと衝突させない）
- [ ] #3 T39 の部品参照に引数を渡すか決める
- [ ] #4 配信日から計算できる値をパラメータで扱うか決める（月単位の relative_date で足りるか）
- [ ] #5 入れる場合は仕様と golden ファイルに反映し、入れない場合はガイドに運用を書くチケットを足す
- [ ] #6 入れる場合は test-cases.md に行を足し、golden ファイルを tests/test_golden.py の PENDING に入れる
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
created: 2026-12-28T06:41:53Z

---

私の意見としては、「テンプレートは入れない」で良さそうに思います。
定義の複製はどちらかといえばUI側の仕事だと思いました。

受入条件については違和感ありません。

---

author: @班長
created: 2026-12-28T07:12:57Z

---

発注者が 2026-12-28 の Comment で受け入れ条件を承認した。意見は「テンプレートは入れない」で、定義の複製は UI 側の仕事。TASK-39 と TASK-44 の完了後に着手する。

---
<!-- COMMENTS:END -->
