# T31 ガイドの例を自動テストで実行する

- label: `wayfinder:task`（AFK）
- parent: [マーケターの実務に合わせた仕様とガイドの見直し](../map-marketer-practice.md)
- status: open
- blocked-by: —

## Question

`docs/guide/` の 4 本に載せた YAML を、`tests/` から compile し、生成 SQL を DuckDB で実行する。ガイドの例と結果の表が、仕様や実装の変更で古くなったときに気づけるようにする。

## 背景

ガイドの例は、執筆時に手で確かめただけである。

| ガイド | 確かめたこと |
| --- | --- |
| `authoring.md` | `set_expression` の YAML 19 個を compile した。生成 SQL 19 本を DuckDB で実行した。エラー文は、落ちる入力を実際に compile して得た |
| `authoring-tutorial.md` | 5 段の手順の結果（M1〜M6 の会員）を DuckDB で確かめた |
| `modeling.md` | 検査で落ちる例と、`default_value` の有無による結果の違いを確かめた |
| `modeling-tutorial.md` | 5 段の手順の結果を確かめた。最終形のモデルは `authoring-tutorial.md` のモデルとバイト単位で一致する |

確かめたときの作業ファイルは、セッションの一時ディレクトリにあり、残っていない。

既存のテストは `tests/test_golden.py` と `tests/test_duckdb.py` で、`tests/fixtures/semantic_model.yaml` と `tests/golden/G*.yaml` を読む。ガイドのモデル（通販モデル）は、このテスト用モデルとは別物である。

## 素材

| 素材 | 状態 |
| --- | --- |
| モデル | 2 つある。`authoring.md` 冒頭の通販モデル（5 データセット）と、チュートリアルのモデル（4 データセット。`AMOUNT`、`CHANNEL`、`PRICE`、`fact_shipments` が無い）。`authoring-tutorial.md` と `modeling-tutorial.md` の最終形は一致する |
| データ | チュートリアルは `data.sql` を本文に載せている（M1〜M6）。`authoring.md` には DDL もデータも無い。新しく作る |
| 会員 ID の衝突 | 同じ ID でも中身が違う。T24 と T29 の M3 は「SILVER、15,000 円の注文」、チュートリアルの M3 は「DVD 4 点」。データはガイドごとに分ける |
| 期待する会員の集合 | ガイドに結果の表がある例だけ照合できる。`authoring.md` の 19 例の大半には表が無い |
| `modeling.md` のエラー文 | `relationships[2]`、`datasets[3]` のような位置付きのパスを含む。ガイドが載せる YAML は断片で、断片が使う `fact_returns`、`bridge_member_interests`、`dim_interests`、`dim_member_tier_history` は共通モデルに無い。執筆時の作業ファイルは残っていない |

`authoring.md` の yaml ブロックは 23 個ある。19 個は、次の 4 個を除いた数である。

- モデル全文
- `<ここに入る>` を含む枠の YAML
- 述語だけの断片（「別のデータセットの列で絞る」の冒頭）
- `where` だけの断片（「経路が分かれた先の 2 つのデータセットを比べる問い」の検査 14 の例）

## 決めること

担当者が決め、Resolution に理由を書く。

1. 例の置き場所。ガイドの Markdown から YAML を抜き出して読むか、`tests/` に YAML を複製してガイドと一致することを確かめるか。
2. 何を確かめるか。compile が通ること、DuckDB で実行できること、結果の表がある例の会員の集合、検査で落ちる例のエラー文。
3. `modeling.md` のエラー文の扱い。断片を差し込む全文のモデルを作り、位置付きのパスまで一致させるか。検査番号だけを照合するか。全文のモデルを作るなら、ガイドにも載せるか。
4. 日付に依存する例の確かめ方。DuckDB には `CURRENT_DATE` を固定する設定が無い。生成 SQL の `CURRENT_DATE` を日付リテラルに置き換える方法が使える（T35、T42 で要る）。

## やること

1. 上の 4 点を決めて、テストを書く。
2. `uv run pytest`、`ty`、`ruff` が通ることを確かめる。
3. `docs/architecture/test-structure.md` のテストの件数と種類の表を更新する。
4. 以後のガイド追記のチケットが、例をテストに足す方法を Resolution に書く。
