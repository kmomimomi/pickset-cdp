---
id: m-3
title: "SQL 生成規則の確定と期待 SQL の反映"
---

## Description

### Destination

目標は次の 3 つである。

- `docs/spec/sql-generation.md` の確定
- `docs/test-plan/test-cases.md` の Golden cases 全行に、期待 SQL を入れること
- `docs/guide/` の新設。セグメントを書く人向け（T24（TASK-23））と semantic model を書く人向け（T25（TASK-24））の 2 本

必要な範囲で `segment-spec.md` / `semantic-model.md` / `CONTEXT.md` も改修する。


### Notes

- ドメイン: CDP の Authoring サブドメイン。セマンティックレイヤーからのセグメント抽出 SQL 生成。 `CONTEXT.md` を参照。
- 迷ったら `grilling` と `domain-modeling` を必ず呼ぶ。
- **ADR は作らない。**
- 用語が固まったら `CONTEXT.md` に追記する。`CONTEXT.md` は用語集のみで、仕様は書かない。
- 仕様は **`docs/spec/` ** へ書く。
- 版は `0.0.1` で固定。
- 実装コード（Python / sqlglot のコンパイラ）はスコープに含まない。


### Not yet specified

- 生成 SQL の可読性を規範に含めるかどうか。`pretty` 出力とコメント注入が対象になる。golden 比較の方法が決まってから判断する。
- `a_<hash8>`（事前集約サブクエリ）・`s_<attr|agg>_<hash8>`（サブセグメントのCTE）のハッシュ入力の正規化。T19がgolden fileを作るために独自に定義したが、`sql-generation.md`には規範化していない。実装時にgolden fileとbyte一致させるには、この正規化を実装が採用する必要がある。


### Out of scope

- `docs/spec/output-contract.md` の執筆。出力列の最終形・`delivery_key` への対応付け・一意性の保証・プレビューの `LIMIT` はそちらの責務。`sql-generation.md` は「`population_key` の値の重複なし集合を返す `SELECT` まで」。
- population 自身の SCD 管理。Analytics サブドメインの「配信当時の母集団」を as-of で解決する話である。ただし、正規形で population を 1 つの関係として抽象化しておけば将来の差し替え点が 1 箇所に閉じる。この配慮を入れるかどうかは T10 集合式の描画と CTE 化方針を決める（TASK-8） で判断する。
- コンパイラの実装。
- 複数 dialect 対応（`test-cases.md` の「空けたままにするセル」に既に記載済み）。
- フロー型オーサリング。
- 重複期間の実行時診断（`relationships[].on` が結合相手を1行に定めているかをデータに対して確認する機能）。静的検査は原理的に不可能（データに依存する）。将来、宣言時にデータをスキャンして `cardinality` 宣言との不整合を検知する機能を追加する余地は残す（Hightouch の schema 設定時 cardinality 不一致検知が先行事例）。

元ファイル: `docs/wayfinder/map-sql-generation.md`
