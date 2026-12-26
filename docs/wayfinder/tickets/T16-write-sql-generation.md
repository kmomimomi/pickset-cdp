# T16 sql-generation.md を執筆する

- label: `wayfinder:task`（HITL）
- parent: [SQL 生成規則の確定と期待 SQL の反映](../map-sql-generation.md)
- status: **closed**
- blocked-by: [T1 到達グラフと JOIN 導出規則を決める](./T1-reachability-graph.md), [T2 述語から到達列を参照する構文を決める](./T2-reached-field-syntax.md), [T3 多段キー解決の正規形を決める](./T3-multi-hop-key-resolution.md), [T4 メトリック式の名前空間と JOIN 導出を決める](./T4-metric-namespace-and-join.md), [T5 到達に伴う検査の追加と番号体系を決める](./T5-validation-additions.md), [T6 正規形の dialect を決める](./T6-dialect.md), [T7 識別子の命名規則を決める](./T7-identifier-naming.md), [T8 述語エスケープハッチの名前解決を決める](./T8-escape-hatch-predicate.md), [T9 Having エスケープハッチの評価位置を決める](./T9-escape-hatch-having.md), [T10 集合式の描画と CTE 化方針を決める](./T10-set-expression-rendering.md), [T11 属性サブセグメントの正規形を決める](./T11-attribute-subsegment-normal-form.md), [T12 op から SQL への対応表と 3VL の扱いを決める](./T12-op-mapping-and-3vl.md), [T13 時点式・絶対日付の描画と型整合を決める](./T13-temporal-rendering.md), [T14 最適化の許容範囲を決める](./T14-optimization-scope.md)

## Question

決定チケットの結論を [`docs/spec/sql-generation.md`](../../spec/sql-generation.md) 1 文書にまとめる。書式は既存の `segment-spec.md` / `semantic-model.md` に揃える（Table of Contents を先頭に置き、節ごとに Schema / Important Notes / Examples を並べる）。

想定する目次:

1. コンパイル方針（不変条件: すべてのノードは `population_key` の重複なし集合を表す）
2. 3 層構造
3. 識別子
4. 属性サブセグメント
5. 集約サブセグメント
6. 到達グラフと JOIN 導出
7. 述語と op の対応表
8. 時点式と絶対日付
9. 集合式
10. エスケープハッチの挿入位置
11. 最適化の許容範囲
12. Complete Example（`segment-spec.md` の Complete Example と同じ入力に対する生成 SQL）

あわせて `segment-spec.md` / `semantic-model.md` / `CONTEXT.md` の改修を反映する。各決定チケットで文言が決まっているはずである。`output-contract.md` は Out of scope なので触らない。

## Resolution

`docs/spec/sql-generation.md` を全12節で執筆した。想定目次はそのまま採用し、タイトルは範囲の広さに合わせて「SQL生成の正規形」に変更した（旧スタブは「生成SQLの形と識別子」）。節ごとの構成（Schema / Important Notes / Examples）は `segment-spec.md` の慣習に倣い、必要な節にだけ付けた。

執筆前に次の方針をユーザーと確認した。

- 仕様書はDiátaxisのReferenceに徹する。決定の背景・理由・決定チケット番号・用語集への論拠引用・前提の保証強度は書かず、確定した仕様だけを断定的に書く
- 執筆中に見つかった反映漏れはT16の作業内で直す

この方針に基づき、`segment-spec.md` のComplete Exampleに2件の反映漏れを見つけて修正した。`relationships` への `cardinality` 欠落と、`rental_count` メトリックの `default_value` 欠落である。後者は、2つ目のサブセグメント（直近30日のレンタル0回）が未修正のままだと構造的に空集合になる実質的な不具合だった。

Opusモデルのsubagentによる査読を実施した。6節のSQL例がT7の命名規則に従っていなかった点、5節の例が明細の本数ぶん注文金額を二重計上していた点、内容決定的なハッシュを異なる中身の例で使い回していた点など、複数の指摘を受けて修正した。

ファイル分割はしていない。716行で、既存の `segment-spec.md`（529行）の1.35倍程度の分量に収まっている。

### Addendum（[T19](./T19-fill-expected-sql.md)作業中に見つかった欠けを補った）

`sql-generation.md`の「識別子」節は、`key_<物理列名>_<hash6>`等の**対象と形**は示していたが、ハッシュに何の文字列を入れるかという**入力の正規化**を示していなかった。節末尾の「ハッシュ値は説明用の仮の値であり、実装が計算する値とは一致しない」という注記は、この欠落を認識した上での回避線だったと考えられる。

T19がGolden caseの期待SQLを作る過程で、`key_MEMBER_ID_281814`（本文の例）が実際に`sha256("MEMBER_ID")`の先頭6桁と一致することを確認し、同様に`count_RENTAL_ID_616e21`が`sha256("COUNT(RENTAL_ID)")`の先頭6桁と一致することを確認した。つまり本文の主要な例は、実は仮の値ではなく、この2つについては具体的な正規化から計算された値だった。この2つを「識別子」節に正典として書き足した。

`a_<hash8>`（事前集約サブクエリ）と`s_<attr|agg>_<hash8>`（サブセグメントのCTE）は、対応する具体的な正規化が本文のどこにも無く、今回も規範化できなかった。T19はこのセッション限りの正規化（各ノードの内容を表す文字列のハッシュ）でgolden fileを作ったが、将来の実装がこれと byte 一致させるには、実装時に同じ正規化を採用する必要がある。この欠けは残る。

判断の全文は [T19 の Resolution](./T19-fill-expected-sql.md#resolution) にある。
