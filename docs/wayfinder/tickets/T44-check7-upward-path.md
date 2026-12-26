# T44 検査 7 に一側へのホップだけの経路の条件を書くか決める

- label: `wayfinder:grilling`
- parent: [マーケターの実務に合わせた仕様とガイドの見直し](../map-marketer-practice.md)
- status: open
- blocked-by: [T48 内置の読み替えを検査7の緩和か新ノードかで決める](./T48-inner-lift.md)

## Question

`aggregate_subsegment` の検査 7 について、実装が仕様より多くを調べている。この差を仕様に書くか、実装から外すか。

## 背景

`segment-spec.md` の検査 7 は「`aggregate_subsegment` の `dataset` が宣言済みデータセットの `id` である」だけを書いている。`test-cases.md` の N7 も「宣言されていないデータセット名」だけである。

`src/pickset/resolver.py` の検査 7 は、次の 4 つを落とす。

| 落とすもの | エラー文 | テスト |
| --- | --- | --- |
| 宣言されていない `dataset` | 「データセット 'X' は宣言されていません」 | N7 |
| `dataset` から population へ、一側へのホップだけの経路が無い | 「fact_orders から population dim_accounts へ、一側へ（N:1）のホップだけの経路がありません」 | `tests/test_resolver.py` の `N7up`。`test-cases.md` には行が無い |
| 経路の最後の関係の `on` が、population の `population_key` を指していない | 「関係 payments_to_member の on に、population dim_members の population_key を指す条件がありません」 | `test_key_path_without_population_key_condition_fails_check_7` |
| `dataset` が population そのもの | （同じく一側へのホップだけの経路が無い） | `test_aggregate_over_population_itself_fails_check_7` |

2 つ目は、[T37 population の単位（人か契約か）の判断材料を modeling.md に足す](./T37-guide-population-grain.md) のレビューで見つかった。契約を population にしたモデルで `dataset: fact_orders` を書くと、このエラーで落ちる。

[T3 多段キー解決の正規形を決める](./T3-multi-hop-key-resolution.md) は、集約サブセグメントのキーを最終ホップの to 側の列で `GROUP BY` すると決めている。一側へのホップだけの経路と、`population_key` を指す `on` は、この正規形が成り立つための条件と読める。

## 申し送り

[判定の単位と配信先の単位の分担](../map-population-and-delivery-unit.md) の T48 が、検査 7 を緩めるかを決める。結論が出るまで、このチケットには着手しない。

## 決めること

1. 2〜4 つ目を仕様の規則にするか。規則にするなら、検査 7 の行に足すか、別の番号の検査にするか。
2. `test-cases.md` に Negative case の行を足すか。
3. `docs/guide/authoring.md` の「検査で落ちる書き方」に載せるか。

## 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 実装の検査 7 は 4 つを落とす | `src/pickset/resolver.py` の検査 7 の箇所、`tests/test_resolver.py` | **未検査。** 実装だけの規則で、仕様に無い |
| 集約のキーは最終ホップの to 側の列で `GROUP BY` する | [T3](./T3-multi-hop-key-resolution.md) の決定、`sql-generation.md` | **未検査。** golden case で形を固定している |

## やること

1. 上の 3 点を決める。
2. 規則にするなら、`segment-spec.md` の検査の表と `test-cases.md` を直す。外すなら、実装とテストを直し、正規形が崩れないことを確かめる。
3. `uv run pytest` を流す。
