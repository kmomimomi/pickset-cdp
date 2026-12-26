# マーケターの実務に合わせた仕様とガイドの見直し

`wayfinder:map` / local-markdown tracker

チケットは [`tickets/`](./tickets/) 配下の 1 ファイル 1 件。ファイル名の先頭が id。このマップのチケットは、`parent:` 行がこのファイルを指す。

## tracker のルール

[SQL 生成規則の確定と期待 SQL の反映](./map-sql-generation.md) の「tracker のルール」と同じ。frontier は `bash docs/wayfinder/frontier.sh` で探す。

## Destination

次の 4 つがそろったら終わる。

- 仕様の欠け（T28、T29、T30、T44）が閉じ、`docs/spec/` が直っている
- ガイドへの追記（T32〜T38）が閉じている
- ガイドの YAML が自動テストで compile され、DuckDB で実行されている（T31）
- 新機能（T39〜T43、T58）について、仕様に入れるかが決まっている。入れるものは次の 3 つがそろっている
  - `docs/spec/` の仕様
  - `docs/test-plan/test-cases.md` のケースの行
  - golden ファイル（入力 YAML と期待 SQL）。`tests/test_golden.py` の `PENDING` に入れ、実装が無くてもテストが通る状態にする
- 新機能を入れる版が決まっている（T45）
- Not yet specified の論点が、チケットか Out of scope に振り分けられている

## Notes

- ドメイン: CDP の Authoring サブドメイン。[`CONTEXT.md`](../../CONTEXT.md) を参照。
- 迷ったら `grilling` と `domain-modeling` を必ず呼ぶ。
- **このマップは決定だけでなく、文書の修正とテストの追加まで行う。** ガイドの追記と仕様の修正は、各チケットの中で済ませる。
- **ADR は作らない。** 仕様は `docs/spec/` に書く。仕様書は Reference に徹し、理由を書かない。
- 用語が固まったら `CONTEXT.md` に追記する。`CONTEXT.md` は用語集のみ。
- 前提を根拠にするときは、[`.claude/rules/premises.md`](../../.claude/rules/premises.md) の 3 列の表で書く。
- **マーケターの実務についての記述の強度。** チケットの実務の記述は、一般的なユースケースについての仮説である。強度は次のとおり。

  | 主張 | 出典 | 保証の強度 |
  | --- | --- | --- |
  | 条件の形、依存関係 | どの文書にも書かれていない | **未検査。** 一般的なユースケースについての仮説 |
  | 条件を組んだ意図 | どの文書にも書かれていない。マーケターには確認していない | **未検査** |
  | 「マーケターは一般にこう考える」 | どの文書にも書かれていない | **未検査。** 一般的なユースケースについての仮説 |

- **顧客固有の名前を `docs/` に持ち込まない。** 会社名、サービス名、plan_code、キャンペーンコード、テーブルコードが対象。ガイドの例は通販モデル（`dim_members` / `fact_orders` / `fact_order_lines` / `dim_products` / `fact_shipments`）で書き直す。
- ガイドを直したら、例の YAML を compile し、生成 SQL を DuckDB で実行して結果を確かめる。[T31 ガイドの例を自動テストで実行する](./tickets/T31-guide-examples-in-tests.md) が閉じた後は、追加した例をテストにも足す。
- **新機能は golden ファイルまでで止める。** コンパイラの実装はこのマップの外で行う。実装が golden に追いつくと、`PENDING` の xfail（strict）が失敗する。それを合図に `PENDING` から外す。
- 仕様の欠けを直すときに実装との食い違いが見つかれば、実装を直す範囲をそのチケットで決める。
- **ガイドの例のモデル。** `authoring.md` 冒頭の通販モデル（5 データセット）は変えない。新しい節で列やデータセットが要るときは、「通販モデル＋足した部分」の抜粋をその節に載せる。population の粒度が違うモデル（会員ではなく契約を population にするなど）は、別の schema として節の中に載せる。

## Decisions so far

<!-- 閉じたチケットごとに 1 行 -->

- [R4 セグメントの部品参照とパラメータ化の先行事例を調べる](./tickets/R4-prior-art-segment-reuse.md)
  - CDP 系 4 製品はどれも名前で参照し、含める・除外するの両方を持つ。展開による埋め込みは複製（テンプレート）の手段として別にある。
  - 循環は編集時エラー（Engage）、1 段制限（Braze）、ビルド時停止（dbt）の 3 通り。版の固定は dbt だけ。
  - 型付きの引数を持つのは Looker の `parameter` だけ。Hightouch の Audience テンプレートは複製で、作成後は独立する。
- [T28 検査 10 にメトリックの dataset の一致を書くか決める](./tickets/T28-check10-metric-dataset.md)
  - 一致を規則にし、`segment-spec.md` の検査 10 に書いた。
  - 起点をメトリックより粗くする案で書きたかった問いは、計算列（[T58 semantic model に計算列を足す](./tickets/T58-computed-columns.md)）で扱う。
- [T29 「同じ集合を返す」に条件を足す](./tickets/T29-same-set-condition.md)
  - 集約の `where` から population へ一側に辿る形と `intersect` で分ける形は、`having` が 0 行キーで真にならないときだけ同じ集合を返す。条件を `segment-spec.md` に書き、`tests/test_same_set.py` で確かめている。
  - `having` の `value` に `{kind: field}` を書けないことを仕様に書いた。実装はすでに検査 9 で落としていた。
- [T30 エスケープハッチの「地の文の直書き」の対象を直す](./tickets/T30-escape-hatch-subquery-columns.md)
  - 直書きを想定しないのは、コンパイラが組み立てた `FROM` / `JOIN` の列だけにした。自前の `FROM` を持つサブクエリの中は、`source` と `expression` の物理名で書く。where と having の両方に適用する。
  - golden G18b・G19c と、`name` と `expression` が違うモデルで DuckDB 実行するテストを足した。
- [T32 除外を except で書く節を authoring.md に足す](./tickets/T32-guide-except-for-exclusion.md)
  - `authoring.md` に節「配信してはいけない人を外す」を足した。例はオプトアウトと既配信で、外す側のノードには「該当する人」を書く。
  - `EMAIL_OPT_OUT` が NULL の会員は `eq true` では外れない。外すなら `is_null` を足す形を載せた。

## Not yet specified

- **件数を絞る抽出とコントロールグループ。** 現場では会員 ID の末尾数桁で母集団を分け、一部を配信から外している。「ランダム 2 万件」のような件数制御の名前もある。`CONTEXT.md` は A/B テストの集団分割を Orchestration に置いている。T42 で配信日による絞り込みの責務が決まったら、同じ基準で振り分ける。
- **除外のリストを別に出力する運用。** 現場では、母集団と「除外」の名前を持つリストを別々に出し、下流で差し引いている。名前が除外でも中身が「該当しない人」のリストが混ざっている。`except` を勧めるガイドは T32 で入った。残る問いは、共通の除外リストを 1 か所で管理したいかどうかである。この管理は T39 の部品参照で支えられるかもしれない。T39 が決まった後に、出力側で支える必要が残るかを見る。
- **同じ条件を population ごとに複製する運用。** 現場では、人と契約で親モデルが違い、同じ条件を親だけ替えて作り直している。population の単位の指針が固まった後に、仕様で支える必要があるかを見る。
- **新旧 2 つの基盤の履歴を OR でつなぐ条件。** 基盤の移行中に、同じ意味の履歴テーブルが 2 つある。モデル側で 1 つのデータセットにまとめるか、セグメント側で `union` を書くか。

## Out of scope

- 新機能のコンパイラ実装。golden ファイルまでをこのマップで作る。
- 配信ツールの運用課題。Sync の health、出力先フォルダの名前、テスト用の Trait への本番依存などで、pickset の仕様とは関係しない。
