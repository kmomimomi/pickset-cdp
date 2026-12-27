# pickset デモ

pickset のコンパイラに画面をかぶせたデモである。本番用の実装ではない。

## 起動手順

1. リポジトリの直下で `uv sync` を実行する（duckdb は dev グループに入っている）
2. `uv run python demo/server.py` を実行する
3. ブラウザで http://127.0.0.1:8765/ を開く

チャット画面を使うには、`claude` コマンドにログイン済みである必要がある。

## 画面

| タブ | できること |
| --- | --- |
| ビルダー | 条件を GUI で組み立てる。変更のたびにコンパイルし、件数・YAML・SQL・検査エラーを右側に出す |
| チャットで作る | 日本語の依頼から `claude -p` が YAML を書く。検査に落ちたら、エラー文を渡して最大 3 回まで書き直させる |
| 結果を確認 | 保存したセグメントを DuckDB で実行し、件数・属性の内訳・該当会員の先頭 100 件を出す |

URL の末尾に `#chat` や `#run` を付けると、そのタブを開いた状態で始まる。

## 構成

```
demo/
├── server.py            HTTP サーバー。pickset.tasks.compile を呼び、DuckDB で実行する
├── semantic_model.yaml  tests/fixtures/semantic_model.yaml の写し（レンタルビデオの会員モデル）
├── data.sql             合成データ（会員 2,000 人）。起動のたびにメモリ上の DuckDB へ入れる
├── segments/            保存したセグメント仕様の YAML
└── static/              画面（HTML・CSS・素の JavaScript）
```

テーブル定義は `tests/fixtures/duckdb/schema.sql` をそのまま使う。データの日付と時刻は、すべて当日 0 時（`CURRENT_DATE`）からの相対で入れる。同じ日に何度起動しても、例のセグメントの件数は同じになる。

## チャットの仕組み

`claude -p` には次の情報を system prompt として渡す。

- 出力の形と守ること（`server.py` の `CHAT_INSTRUCTIONS`）
- `semantic_model.yaml` の全文
- 文字列の列に入っている値の候補（実データから取る）
- `docs/spec/segment-spec.md` の全文

`claude -p` はリポジトリの外の一時ディレクトリで起動する。付けるフラグは `--setting-sources ""`・`--strict-mcp-config`・`--tools ""`・`--no-session-persistence` である。会話の履歴と現在の YAML は、毎回プロンプトに書き込んで渡す。

| 環境変数 | 意味 |
| --- | --- |
| `PICKSET_DEMO_MODEL` | `claude -p` に渡すモデル名。省略時は、トークン消費を抑えるために `haiku` を使う |
| `PICKSET_DEMO_CLAUDE` | `claude` コマンドのパス |

## 割り切り

ビルダーのフィールド選択肢には、全データセットの列を出す。起点から辿れない列を選ぶと、コンパイラの検査 15 がエラーを返す。例として、`fact_rental_progress` を集計する条件で `fact_payments.AMOUNT` を選ぶと、この検査に落ちる。
