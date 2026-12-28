---
name: factory-backlog
description: この工場の Backlog.md 運用ルール。班長・職人が作業を始めるとき、チケットを起票・更新・質問・完了するとき、版管理の操作をするときに読む。
---

# 工場の Backlog 運用

`backlog agent-instructions` に、この工場のルールを足したもの。両者が食い違うときは、工場のルールに従う。

## 守ること

- macOS の保護フォルダ（iCloud Drive、ミュージック、写真、書類、デスクトップ、ダウンロード）に触れない。
- 検索と走査は、リポジトリと `~/factory` の中だけにする。ホーム全体は走査しない。
- uv は `~/Library/Python/3.9/bin/uv` を使う。
- タスク、ドラフト、ドキュメント、決定の Markdown は直接編集しない。`backlog` CLI を使う。
- 黙って判断しない。未解決事項は報告に列挙する。

## 体制

| 役割 | 担当 | 仕事 |
| --- | --- | --- |
| 発注者 | トモミ | 発注、判断、質問への回答 |
| 工場長 | Muse | 工場の運営、Done の定義の支援、受入試験、マージの指示 |
| 班長 | Claude リーダー | チケット管理、タスク分解、Done の定義の下書き、職人への割り当て、一次確認、工場長への報告 |
| 職人 | Claude ワーカー | 実装、調査、文書修正、チケット返信の下書き |

## チケットの状態

チケットは、次の4つが揃った状態を保つ。

| 項目 | 書く場所 |
| --- | --- |
| 概要 | Description（`-d`） |
| Done の定義 | 受け入れ条件（`--ac`）と Definition of Done（`--dod`） |
| 発注者への申し送り事項 | Final Summary（`--final-summary`） |
| ネクストアクション | Implementation Notes の「ネクストアクション」 |

ステータスは次の5つを使う。

| ステータス | 意味 |
| --- | --- |
| To Do | 未着手。Done の定義の下書き前、または承認済みで着手待ち |
| In Progress | 工場が作業中。職人の試験と班長の一次確認を含む |
| 受入待ち | 工場が作業と試験を終え、工場長の受入を待っている |
| 対応待ち | 発注者の回答、判断、承認を待っている |
| Done | 受入OKで、工場長がマージを指示した |

- ネクストアクションが工場側（工場長、班長、職人）なら、自律して進める。
- 班長は工場長に報告するときに、`backlog task edit <id> -s "受入待ち"` を実行する。
- ネクストアクションが発注者側なら、`backlog task edit <id> -s "対応待ち"` を実行する。ネクストアクションに、発注者にしてほしいことを書く。
- 発注者の対応を受けたら、未着手のチケットは To Do に、着手済みのチケットは In Progress に戻す。

## 書き先

| 内容 | 書き先 | コマンド |
| --- | --- | --- |
| 答えがほしい質問 | Q&A | `backlog task ask <id> "質問" --author @班長` |
| 指摘 | Comments | `backlog task edit <id> --comment "指摘" --comment-author @班長` |
| 作業メモ | Implementation Notes | `backlog task edit <id> --append-notes "メモ"` |
| 申し送り | Final Summary | `backlog task edit <id> --final-summary "内容"` |

- 回答は `backlog task answer <id> <番号> "回答" --author @班長` で記録する。
- 職人は `--author` に自分の名前を入れる。
- 複数行の値には、実際の改行を入れる（`$'1行目\n2行目'`）。
- バッククォートを含む値は、シングルクォートで囲む。
- 再利用する知識はドキュメント（`backlog doc`）にする。今後の作業を縛る選択は決定（`backlog decision`）にする。決定を accepted にするのは、発注者が承認してから。

## 作業の流れ

### チケットの要否

- Pickset に関わるタスクは、必ずチケットを作る。チケットなしで製品の作業をしない。
- 調査の依頼や工場運用の整備など、製品外の依頼は、チケットを作るかどうかを内容で決める。
- 製品外の依頼でも受入基準を作る。受入基準なしで作業を進めない。
- チケットを作らないときは、受入基準と確認結果を工場長への報告に書く。
- リポジトリを変えない調査依頼の受入判定は工場長が行う。
- リポジトリを変える運用整備は、工場長の受入OK後にマージする。発注の指示だけではマージしない。

### 起票

1. `backlog search "語句"` と `backlog task list --exclude-status Done` で重複を確認する。
2. `backlog task create "題" -d "なぜ必要か" --ac "確認できる条件"` で起票する。起票は main で行う。
3. 1チケットは、1回のレビューで確認できる大きさにする。分けるときは `-p`（親）と `--dep`（依存）を使う。
4. 起票の時点では `--plan` を書かない。

### Done の定義の承認

1. 班長は、受け入れ条件と DoD を下書きする。下書きの項目は `【下書き・発注者チェック待ち】` で始める。
2. 班長はチケットを「対応待ち」にする。
3. 発注者は、工場長と班長の支援を受けて、受け入れ条件と DoD を埋めて承認する。
4. 班長は下書きの印を外し、承認をコメントに記録して、To Do に戻す。

承認した後に受け入れ条件や DoD を変えるときは、もう一度承認をもらう。

### 着手と実装

1. `backlog task view <id>` で内容、依存、未回答の質問を確認する。Done の定義が承認されていないチケットは着手しない。
2. `backlog task edit <id> -s "In Progress" -a @名前` で担当になる。担当者がいるチケットは、状況を確認してから `--take-over` で引き継ぐ。
3. コードと関連文書を調べ、`--plan` を記録する。構造は `groma view --plain` で確認する。
4. 小さく実装して確認する。変えたファイルは `--add-modified-file` で記録する。
5. 受け入れ条件の外の作業が出たら、範囲を広げずに報告する。残った問題は新しいチケット（To Do）にする。着手は指示を受けてから。

仕様や生成 SQL が変わる場合など、発注者の判断が要る条件は `docs/development/version-control.md` にある。

### 受入試験ケース

- 実装のチケットでは、班長が受入試験ケースを下書きする。下書きは受入待ちにする前に終える。
- 書き先は Implementation Notes の「受入試験ケース」。`--append-notes` で追記する。
- 1ケースごとに、操作と期待する結果を書く。
- 工場長はケースを消化し、結果を Comments に残す。

### 試験と報告

職人は結果と未解決事項を班長に返す。班長は次の順で一次確認し、工場長に報告する。

1. テストや実際の操作で、受け入れ条件と DoD を確かめる。
2. 確かめた項目だけを `--check-ac` `--check-dod` でチェックする。工場長の受入が要る項目は残す。
3. 質問への回答を記録する。
4. `backlog task list --needs-feedback` で、未回答が残っていないか確認する。
5. Final Summary に、変更点、理由、実行した確認と結果、申し送りを書く。
6. 受入試験ケースの下書きがあることを確かめる。
7. ステータスを受入待ちにして、工場長に報告する。

### 受入と完了

1. 工場長は、受入試験のケースを消化する。
2. 受入NGなら、班長は指摘をコメントに記録して、In Progress に戻す。
3. 受入OKなら、工場長はマージを指示する。
4. 班長は残りの項目をチェックし、作業ブランチで `backlog task edit <id> -s Done` を実行する。
5. 班長は `docs/development/version-control.md` に従ってマージする。PR は使わない。

- 未回答の質問が残るチケットは Done にしない。
- `--force` は、発注者が指示したときだけ使う。
- `archive` `delete` の前に `backlog agent-instructions records` を読む。

## 版管理

ブランチ、コミット、マージ、push は `docs/development/version-control.md` に従う。

## 詳しい手順

コマンドの細部は、必要なものだけ読む。

- `backlog agent-instructions task-creation`
- `backlog agent-instructions task-execution`
- `backlog agent-instructions task-finalization`
- `backlog agent-instructions records`
- `backlog <command> --help`
