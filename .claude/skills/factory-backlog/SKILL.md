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
| 工場長 | Muse | 工場の運営 |
| 班長 | Claude リーダー | チケット管理、タスク分解、職人への割り当て、一次確認、報告の取りまとめ |
| 職人 | Claude ワーカー | 実装、調査、文書修正、チケット返信の下書き |

## チケットの状態

チケットは、次の4つが揃った状態を保つ。

| 項目 | 書く場所 |
| --- | --- |
| 概要 | Description（`-d`） |
| Done の定義 | 受け入れ条件（`--ac`）と Definition of Done（`--dod`） |
| 発注者への申し送り事項 | Final Summary（`--final-summary`） |
| ネクストアクション | Implementation Notes の「ネクストアクション」 |

- ネクストアクションが工場側なら、自律して進める。
- ネクストアクションが発注者側なら、ステータスを「対応待ち」にする。
- 「対応待ち」が設定にない間は、ステータスを変えない。ネクストアクションの先頭に「対応待ち（発注者）」と書き、Q&A で質問する。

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

### 起票

1. `backlog search "語句"` と `backlog task list --exclude-status Done` で重複を確認する。
2. `backlog task create "題" -d "なぜ必要か" --ac "確認できる条件"` で起票する。起票は main で行う。
3. 1チケットは、1回のレビューで確認できる大きさにする。分けるときは `-p`（親）と `--dep`（依存）を使う。
4. 起票の時点では `--plan` を書かない。

### 着手と実装

1. `backlog task view <id>` で内容、依存、未回答の質問を確認する。
2. `backlog task edit <id> -s "In Progress" -a @名前` で担当になる。担当者がいるチケットは、状況を確認してから `--take-over` で引き継ぐ。
3. コードと関連文書を調べ、`--plan` を記録する。構造は `groma view --plain` で確認する。
4. 小さく実装して確認する。変えたファイルは `--add-modified-file` で記録する。
5. 受け入れ条件の外の作業が出たら、範囲を広げずに報告する。残った問題は新しいチケット（To Do）にする。着手は指示を受けてから。

仕様や生成 SQL が変わる場合など、発注者の判断が要る条件は `docs/development/version-control.md` にある。

### 完了

職人は結果と未解決事項を班長に返す。班長は次の順で一次確認し、Done にする。

1. テストや実際の操作で、受け入れ条件と DoD を確かめる。
2. 確かめた項目だけを `--check-ac` `--check-dod` でチェックする。
3. 質問への回答を記録する。
4. `backlog task list --needs-feedback` で、未回答が残っていないか確認する。
5. Final Summary に、変更点、理由、実行した確認と結果、申し送りを書く。
6. `backlog task edit <id> -s Done` を実行する。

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
