# T48 内置の読み替えを検査7の緩和か新ノードかで決める

- label: `wayfinder:grilling`
- parent: [判定の単位と配信先の単位の分担](../map-population-and-delivery-unit.md)
- status: open
- blocked-by: [T46 後置と内置の分かれ目の基準を決める](./T46-split-criterion.md)

## Question

人の単位で集計した値を、契約の単位に持ち上げて判定したい。このとき検査 7 を緩めるか（2a）、新しいノードを足すか（2b）。

## 背景

population を契約マスタにして、「決済アプリを 1 回でも使った契約者」の条件を書くと、検査 7 で落ちる。`payment_history` から契約マスタへの経路は、多側へのホップ（1:N）を含むためである。

| 案 | 内容 | 影響 |
| --- | --- | --- |
| 2a | 集約を `user_id` の粒度で先に行い、契約へ広げる。検査 7 の「一側へのホップだけ」を緩める | 経路の形の規則が変わる。[T44 検査 7 に一側へのホップだけの経路の条件を書くか決める](./T44-check7-upward-path.md) と重なる |
| 2b | 集合を持ち上げる新ノードを足す。例: `lifted_subsegment` | 検査 8 に触れる。ノードごとに別の population を持たせるか、検査 8 の数え方を変える |

2b のノードの草案（名前は仮）は次のとおり。

```yaml
- kind: lifted_subsegment
  population: 母集団
  via: user_contract_link
  set_expression:
    kind: aggregate_subsegment
    dataset: payment_history
    having: {kind: metric, name: pay_count, op: gte, value: 1}
```

なお、同じ人の複数の契約は、同じ決済アプリ利用回数を持つ。契約ごとの利用回数ではなく、契約者の利用回数である。

## 決めること

1. 2a と 2b のどちらか。または、どちらでもない案。
2. 2a の場合、検査 7 をどう緩めるか。緩めたあとも、集約キーの正規形（T3）が成り立つか。
3. 2b の場合、検査 8 とどう両立するか。
4. 持ち上げは、一側へ（N:1）の向きだけを許すか、多側へ（1:N）も許すか。多側へも許すなら、fan-out を誰が止めるか。
5. T44 をどう扱うか。T44 は、この結論の後に決める。

## 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 検査 7 は、一側へのホップだけの経路と、最後の関係の `on` が `population_key` を指すことを求める | `src/pickset/compile/resolver.py` の検査 7 | 検査で保証される（実装のみ。仕様に無い） |
| 2 つの population を同じモデルに置くと、検査 8 で落ちる | `src/pickset/semantic_model_parser.py` の検査 8 | 検査で保証される |
| 偽の many_to_one を申告すれば、population が契約のままで正しい結果が出る | この会話での DuckDB 実行 | 未検査。申告を信用するだけで、正しさの保証にならない |

## やること

1. 上の 5 点を grilling で決める。
2. 決定を Resolution に書く。
3. T44 に結論を申し送る。
