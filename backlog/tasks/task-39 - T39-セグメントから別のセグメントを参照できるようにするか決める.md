---
id: TASK-39
title: T39 セグメントから別のセグメントを参照できるようにするか決める
status: In Progress
assignee:
  - '@職人-39'
created_date: '2026-12-26T18:16:36Z'
updated_date: '2026-12-28T07:13:28Z'
field_updated_at:
  status: '2026-12-28T07:13:07.019Z'
  assignee: '2026-12-28T07:13:07.019Z'
  labels: '2026-12-26T18:39:04.655Z'
  content: '2026-12-28T07:13:28.756Z'
labels:
  - wayfinder:grilling
milestone: m-1
dependencies:
  - TASK-6
references:
  - 仕様書
documentation:
  - docs/wayfinder/research/R4-segment-reuse.md
ordinal: 39000
workflow_history:
  - at: '2026-12-26T18:16:37Z'
    status: To Do
  - at: '2026-12-28T06:22:21Z'
    from: To Do
    status: 対応待ち
  - at: '2026-12-28T06:38:46Z'
    checked: {ac: [8]}
  - at: '2026-12-28T06:38:46Z'
    unchecked: {ac: [8]}
  - at: '2026-12-28T07:13:07Z'
    from: 対応待ち
    status: In Progress
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

セグメント仕様の集合式から、別のファイルのセグメントを部品として参照できるようにするか。するなら、参照の書き方と、生成 SQL の形を決める。

### 背景

今の仕様では、配信禁止の顧客やオプトアウトを外す条件を、セグメントごとに書き写すしかない。一般的なユースケースでは、この条件を部品にして参照する。部品化の組み方は次の 3 通りある。

| 組み方 | 内容 |
| --- | --- |
| 3 点セット | 1 施策を、本体・配信条件・除外条件の 3 点で組む。共通部品を使う |
| 3 層 | 原子部品（条件 1 つ）→ 施策ごとの除外の束 → 完成形 |
| テンプレートの複製 | テンプレートを複製して値を入れる |

部品化では次の問題が起きうる。

- 同じ種類の除外の部品を、チームごとに作り直す。
- 本番の完成形が、作業用のフォルダにある部品を参照する。作業用を整理すると本番が変わる。
- 除外の部品を「含める」で参照する作成ミスが起きる。

### 決めること

1. 参照を入れるか。入れないなら、ガイドで書き写しの運用をどう勧めるか。
2. 参照の書き方。新しい `kind`（例: `{kind: segment_ref, path: ...}`）にするか、ファイルの読み込み時に展開するか。
3. 参照元と参照先の `population` が違うときの扱い。
4. 循環参照と入れ子の段数の検査。
5. 生成 SQL の形。参照ノードが独自の CTE を持つか、参照先の定義を展開してから今の規則で描くか。展開してからハッシュするなら、同じ部品を 2 回参照しても CTE は 1 つにまとまる。`sql-generation.md` が既に「同じ名前を得るノードが同一の `WITH` 節に複数現れる場合、CTE の定義は 1 つだけ書く」と定めているためである（3. 識別子の節と、最適化の節）。
6. 部品と完成形を区別するか。部品だけのファイルを出力の対象から外す方法。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 部品化の組み方が 3 通りある | どの文書にも書かれていない | **未検査。** 一般的なユースケースについての仮説 |
| 1 つの集合式ノードが 1 つの CTE になる | `sql-generation.md`、T10（TASK-8） | **未検査。** golden case で形を固定している |
| 集合式の `kind` は 5 つだけである | `segment-spec.md` Set Expressions | 検査で保証される。5 つ以外は検査 2 で落ちる（`src/pickset/segment_spec_parser.py`） |

### やること

1. R4 の結果（`docs/wayfinder/research/R4-segment-reuse.md`）を読み、上の 6 点を決める。
2. 入れると決めたら、`segment-spec.md` と `sql-generation.md` に書く。`CONTEXT.md` に用語を足す。
3. 入れると決めたら、`test-cases.md` に Golden case と Negative case の行を足す。golden ファイル（入力 YAML と期待 SQL）を作り、`tests/test_golden.py` の `PENDING` に入れる。コンパイラの実装はこのマップの外で行う。
4. T32 除外を except で書く節を authoring.md に足す（TASK-32） が閉じていれば、部品参照で除外を書く形をガイドに足すチケットを起こす。

---
元ファイル: `docs/wayfinder/tickets/T39-segment-reference.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 セグメントの部品参照を入れるか決める（入れないなら、書き写しの運用をガイドでどう勧めるか）
- [ ] #2 参照の書き方を決める（新しい kind（例: segment_ref） / 読み込み時に展開）
- [ ] #3 参照元と参照先の population が違うときの扱いを決める
- [ ] #4 循環参照と入れ子の段数の検査を決める
- [ ] #5 生成 SQL の形を決める（参照ノードが独自の CTE を持つ / 定義を展開してから今の規則で描く）
- [ ] #6 部品と完成形を区別するか、部品だけのファイルを出力から外す方法を決める
- [ ] #7 入れる場合は仕様、CONTEXT.md、test-cases.md、golden ファイルを足す
- [ ] #8 決定と、選ばなかった案の理由をチケットに記録する
- [ ] #9 入れる場合は golden ファイルを tests/test_golden.py の PENDING に入れる
- [ ] #10 入れる場合で TASK-32 が Done なら、部品参照で除外を書く形をガイドに足すチケットを起票する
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
ネクストアクション: 班長が割り当てた職人が作業する。
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
created: 2026-12-28T06:39:39Z

---

他のセグメントを参照する、という仕様はいずれ取り入れたいと強く思っていました。ただ、モチベーションにある「配信除外」や「オプトアウト」は、オーケストレーション側でやる作業として捉えてもいいかなと言う気もしています。（もちろん、オーサリング側でやれてもいいと思うのですが。）

・元と先のpが違う時には、参照を許さないでください。
・循環参照を許さないでください。DAGにして。

他のDoneの定義には違和感ありません。

アウトプットでは、「決定と、選ばなかった案の理由」について、議論の様子を見ていない発注者向けの説明資料として、できるだけ具体的に書くことを推奨します。

---

author: @班長
created: 2026-12-28T07:12:57Z

---

発注者が 2026-12-28 の Comment で受け入れ条件を承認した。指定は2点。population が違う参照は許さない。循環参照は許さず DAG にする。決定と選ばなかった案の理由は、議論を見ていない発注者が読んで分かる説明資料として具体的に書く。

---
<!-- COMMENTS:END -->
