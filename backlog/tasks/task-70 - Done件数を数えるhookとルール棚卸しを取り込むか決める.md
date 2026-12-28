---
id: TASK-70
title: Done件数を数えるhookとルール棚卸しを取り込むか決める
status: 対応待ち
assignee:
  - '@職人-70'
created_date: '2026-12-28T03:36:23Z'
updated_date: '2026-12-28T07:46:28Z'
field_updated_at:
  status: '2026-12-28T07:46:21.282Z'
  assignee: '2026-12-28T07:13:09.530Z'
  content: '2026-12-28T07:46:28.302Z'
labels: []
dependencies: []
modified_files:
  - .claude/settings.json
  - backlog/config.yml
  - backlog/hooks/count-done.py
  - backlog/rule-review/counted.tsv
  - groma/systems/pickset/containers/pickset-count-done/container.md
  - groma/systems/pickset/containers/pickset-count-done/components/count-done.md
ordinal: 70000
workflow_history:
  - at: '2026-12-28T03:36:24Z'
    status: To Do
  - at: '2026-12-28T06:22:27Z'
    from: To Do
    status: 対応待ち
  - at: '2026-12-28T07:12:58Z'
    checked: {ac: [1]}
  - at: '2026-12-28T07:13:09Z'
    from: 対応待ち
    status: In Progress
  - at: '2026-12-28T07:16:33Z'
    checked: {dod: [2, 3, 4, 5]}
  - at: '2026-12-28T07:22:30Z'
    checked: {dod: [6]}
  - at: '2026-12-28T07:22:31Z'
    from: In Progress
    status: 受入待ち
  - at: '2026-12-28T07:46:09Z'
    checked: {ac: [2], dod: [7]}
  - at: '2026-12-28T07:46:10Z'
    checked: {dod: [1]}
  - at: '2026-12-28T07:46:21Z'
    from: 受入待ち
    status: 対応待ち
  - at: '2026-12-28T07:46:28Z'
    unchecked: {dod: [5]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
trial/backlog-md の worktree に未コミットで残っている。対象は .claude/settings.json、backlog/config.yml、backlog/hooks/、backlog/rule-review/、groma の pickset-count-done。main には入っていないので、main で Done にしたチケットは数えられない。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 取り込むか破棄するかを発注者が決めた
- [x] #2 取り込む場合は対象ファイルを main にマージし、main で Done にしたチケットが数えられることを確認する
- [ ] #3 破棄する場合は対象の未コミット変更が worktree に残っていないことを確認する
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 受け入れ条件をすべて確認した
- [x] #2 uv run pytest、uv run ruff check、uv run lint-imports、uv run ty check、backlog doctor が成功する
- [x] #3 決定を伴う場合は、決定と理由を Final Summary か backlog decision に記録した（チケット本文の「Resolution」は Final Summary に書く）
- [x] #4 Final Summary に、変更点、理由、実行した確認と結果、申し送りを書いた
- [ ] #5 未回答の質問が無い
- [x] #6 残った問題を新しいチケットにした
- [x] #7 工場長が受入試験のケースを消化し、受入OKにした
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
ネクストアクション: 発注者が、受け入れ条件 #3 の扱いを決める(コメントの論点を参照)。

受入試験ケース
1. 作業ブランチで python3 backlog/hooks/count-done.py を2回実行する。期待: 2回ともエラーが無く、counted.tsv に同じ番号が重複しない。
2. 使い捨てのコピーで1件を Done にする。期待: counted.tsv にその番号が counted として1行増える。
3. Done 以外のステータスに変える。期待: counted.tsv は変わらない。
4. 使い捨てのコピーで counted を10件にする。期待: notices.md に「ルール棚卸し 第1回」が1回だけ書かれる。
5. マージ後に main で Done にする。期待: その番号が数えられる。
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
created: 2026-12-28T07:02:12Z

---

受け入れ条件#1の回答です。取り込んでおいてください。
2と3の条件は承認します。それで進めてください。

---

author: @班長
created: 2026-12-28T07:12:58Z

---

発注者が 2026-12-28 の Comment で取り込みを決め、条件 #2 と #3 を承認した。

---

author: @班長
created: 2026-12-28T07:35:14Z

---

受入試験の実施結果
実施日: 2026-12-28。実施者: @班長。判定欄は班長の確認結果で、受入の判定は工場長が行う。

受入試験ケース
1. 合格: 作業ブランチで2回実行し、2回ともエラーなし。counted.tsv は変化せず、番号の重複もない。
2. 合格: コピーで TASK-73 を Done にすると、counted の行が1行増えた (3件から4件)。未チェックの受け入れ条件があると Done が拒否されるので、コピー内で先にチェックした。
3. 合格: In Progress、受入待ち、対応待ち、To Do への変更で counted.tsv は変わらない。
4. 合格: 10件目で「ルール棚卸し 第1回」が書かれた。11件目とスクリプトの再実行2回の後も、見出しは1回。
5. 未実施: マージ後にだけ実施できる。

受け入れ条件
- #1 合格: 発注者のコメント #1。
- #2 未確認: main へのマージとケース5が必要。
- #3 対象外: 取り込みに決まった。

Definition of Done
- #1 未達: 受け入れ条件 #2 が未確認。
- #2 合格。
- #3 合格。
- #4 合格: ただし「未起票」の記述は古い。通知と counted.tsv の扱いは main の TASK-76 に起票済み。
- #5 合格: このチケットに未回答の質問は無い。
- #6 要判断: 空行があるとスクリプトが IndexError で止まることを今回確認した。この件と counted.tsv のマージ競合は TASK-76 の本文に無い。
- #7 工場長の判定待ち。

マージ条件の問題: 版管理の文書は、マージ前に全項目のチェックを求める。#2 はマージ後にしか確認できず、#3 は対象外なので、このままではマージ条件を満たせない。

差分: backlog/hooks/count-done.py (Done の件数を数える)、backlog/config.yml と .claude/settings.json (hook の呼び出し)、backlog/rule-review/counted.tsv (記録)、groma の2ファイル (構成図)、このチケット。
ゲート: 作業ブランチに main (41ab6eb) を取り込んだ使い捨てのコピーで実施した。pytest 482件成功、ruff check、lint-imports (9 kept)、ty check、backlog doctor も成功。
CI: eac180f は success。このコメントより後のコミットは別に報告する。

---

author: @班長
created: 2026-12-28T07:41:27Z

---

工場長の受入判定 (2026-12-28): 受入OK。
ケース5はマージ後に実施し、結果を記録する。マージ条件の例外として工場長が認める。

---

author: @班長
created: 2026-12-28T07:46:09Z

---

受入試験ケース5の実施結果 (2026-12-28、実施者: @班長)
合格: マージ後の main (b204d9a を含む) で TASK-68、TASK-71 を順に Done にした。counted.tsv に TASK-68 と TASK-71 の counted 行が1行ずつ増えた (3件から5件)。

---

author: @班長
created: 2026-12-28T07:46:10Z

---

受け入れ条件 #3 は破棄する場合の条件で、取り込みに決まったため対象外。チェックしない。DoD #1 は、#1 と #2 の確認と #3 が対象外であることの確認をもってチェックする。

---

author: @班長
created: 2026-12-28T07:46:21Z

---

【発注者の判断待ち】
論点: 受け入れ条件 #3 は破棄する場合の条件で、取り込みに決まったため確認できない。未チェックがあると backlog は Done を拒否する。
選択肢: (a) #3 を受け入れ条件から外すことを承認する。(b) --force で Done にすることを指示する。
推奨: (a)。承認した条件の変更として記録が残り、--force を使わずに済む。

---
<!-- COMMENTS:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
hook とルール棚卸しの記録を main に取り込みました (マージ 2a5d7de、CI success)。受入試験ケース1〜5は期待どおりでした。工場長が 2026-12-28 に受入OKとし、ケース5をマージ後に実施する例外を認めました。

変更点
- backlog/hooks/count-done.py: Done のチケットを数え、10件ごとに notices.md へ「ルール棚卸し」を書く
- backlog/config.yml の onStatusChange と .claude/settings.json の Stop hook から呼ぶ
- backlog/rule-review/counted.tsv: 件数の記録
- groma に count-done を追加した

理由と決定
- 発注者が 2026-12-28 のコメントで取り込みを決めた

確認と結果
- 試験は ~/factory/tmp-70 のコピーで実施し、終了後に削除した
- ケース1: 2回ともエラーと重複が無い
- ケース2: onStatusChange で counted が1行増えた
- ケース3: In Progress、受入待ち、対応待ち、To Do への変更で counted.tsv は変わらない
- ケース4: 10件目で「ルール棚卸し 第1回」が書かれた。追加の Done と Stop hook の実行後も見出しは1回
- uv run pytest は482件成功。ruff check、lint-imports、ty check、backlog doctor も成功
- ケース1〜4の前後で、本物の counted.tsv は同じ
- ケース5: main で TASK-68、TASK-71 を Done にすると counted の行が増えた
- 受け入れ条件 #3 は破棄する場合の条件のため対象外

申し送り（起票済み）
- onStatusChange で実行したとき、「ルール棚卸しの時期です」は CLI の出力に出なかった。気づくには notices.md を見る必要がある → TASK-76
- counted.tsv は各 worktree で書き換わる。並行するブランチのマージで競合する可能性がある → TASK-78
- 空行があるとスクリプトは IndexError で止まる → TASK-77。競合マーカーが残った場合は未試験 → TASK-78
- Done にした後や Stop hook の後は、counted.tsv の未コミット変更が残ることがある → TASK-76
<!-- SECTION:FINAL_SUMMARY:END -->

## Questions & answers

<!-- SECTION:QUESTIONS:BEGIN -->
### Q1

Asked 2026-12-28T07:46:27Z by @班長

> 受け入れ条件 #3 を外すことを承認しますか (推奨)。それとも --force で Done にすることを指示しますか。論点はコメントを参照してください。
<!-- SECTION:QUESTIONS:END -->
