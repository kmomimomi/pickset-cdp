# 判定の単位と配信先の単位の分担

`wayfinder:map` / local-markdown tracker

チケットは [`tickets/`](./tickets/) 配下の 1 ファイル 1 件。ファイル名の先頭が id。このマップのチケットは、`parent:` 行がこのファイルを指す。

## tracker のルール

[SQL 生成規則の確定と期待 SQL の反映](./map-sql-generation.md) の「tracker のルール」と同じ。frontier は `bash docs/wayfinder/frontier.sh` で探す。

## Destination

次の 3 つがそろったら終わる。

- 判定の単位（population）と配信先の単位の解決を、オーサリングとオーケストレーションがどう分担するかが決まっている
- `CONTEXT.md` の population の定義が、判定の単位と配信先の単位を混ぜていない
- `docs/spec/output-contract.md` を書き始められる。契約の側（オーサリングの出力、semantic model の宣言）に何を置くかが決まっている

仕様の本文と `output-contract.md` は書かない。決定と `CONTEXT.md` の用語までを範囲とする。

## Notes

- ドメイン: CDP の Authoring サブドメインと、Orchestration との接続点。[`CONTEXT.md`](../../CONTEXT.md) を参照。
- 迷ったら `grilling` と `domain-modeling` を必ず呼ぶ。
- 想定する業種は、1 人が複数の契約を持つ業種である。例として、人（`user_id`）、契約（`contract_id`）、人と契約の対応表（`user_contract_link`）、決済アプリの利用履歴（`payment_history`）を使う。
- ケース B は、決済アプリを使った人のうち 2020 年以降に開始した契約を持つ人を抽出し、その契約へ配信する場面である（[T46](./tickets/T46-split-criterion.md)）。ケース A、C は、同じ例で判定の単位と配信先の単位が人と契約のどちらになるかが異なる場面である。
- 用語は次のとおりとする。

  | 用語 | 意味 |
  | --- | --- |
  | コミュニケーション単位 | 顧客とコミュニケーションを取れる単位。キーを持つ（`user_id`、`contract_id`） |
  | 対応表 | コミュニケーション単位どうしを結ぶ表（`user_contract_link`） |
  | 判定の単位 | 条件を評価して該当/非該当を決める行の単位。population にあたる。キーは `population_key` |
  | 配信先の単位 | 配信先に使うコミュニケーション単位。キーは `delivery_key`（予約） |
  | 後置 | 判定のあとで、配信先の単位へ読み替える。オーケストレーション側 |
  | 内置 | 条件の集合式の中で、単位を読み替える。オーサリング側 |

- **オーサリングの読み替え（内置）とオーケストレーションの読み替え（後置）は、別々に実装する。** 今は似ているだけで、別ドメインのものを共通化しない。業務上の意味に基づくのが内置、チャネルの選択に紐づくのが後置。
- 前提を根拠にするときは、[`.claude/rules/premises.md`](../../.claude/rules/premises.md) の 3 列の表で書く。
- **この会話での compile と DuckDB 実行は、リポジトリに残っていない。** scratchpad にあった。チケットには SQL を書き写す。保証の強度は「未検査」とする。
- 次の前提は全チケットが使う。

  | 主張 | 出典 | 保証の強度 |
  | --- | --- | --- |
  | オーケストレーションは本リポジトリのスコープ外で、接続点の契約のみ定義する | `CONTEXT.md` の Orchestration の項 | 検証しないと明記されている |
  | `delivery_key` は予約済みで、`population_key` とは別の列名である | `CONTEXT.md` の delivery_key の項 | 未検査。使う箇所が実装に無い |
  | `aggregate_subsegment` の `dataset` は、population まで一側へのホップ（N:1）だけで届き、最後の関係の `on` が `population_key` を指す | `src/pickset/resolver.py` の検査 7。docstring が「仕様に無い」と書く | 検査で保証される（実装のみ） |
  | 各データセットから全 population への単純経路は、合計でちょうど 1 本。自己経路を 1 本と数える | `src/pickset/semantic_model_parser.py` の検査 8 | 検査で保証される |
  | 関係の cardinality は申告を信用する | どの文書にも書かれていない | **未検査。** fan-out を検査する箇所は無い |

## Decisions so far

<!-- the index: one line per closed ticket -->

## Not yet specified

- 乗り換えのように、時間軸で`contract_id` が変わる場合の読み替え。A〜D の結論が出てから、扱うかを決める。
- 読み替えで配信先が 0 件、または複数件になるときの契約（A〜D が閉じたあとの `output-contract.md` の論点）。

## Out of scope

- ジャーニーの管理単位（② 層）。目的地は判定の単位と配信先の単位の分担である。戻すなら目的地を引き直す。
- オーケストレーション内部の設計。`CONTEXT.md` がスコープ外と定めている。
- 配信先を選ぶ規則（代表契約など）の記述形式。規則はオーケストレーションが持つものとし、B の中で「契約の側に何を出すか」だけ決める。
