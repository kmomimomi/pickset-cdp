# T50 CONTEXT.md の population の定義を直す

- label: `wayfinder:task`
- parent: [判定の単位と配信先の単位の分担](../map-population-and-delivery-unit.md)
- status: open
- blocked-by: [T48 内置の読み替えを検査7の緩和か新ノードかで決める](./T48-inner-lift.md), [T49 後置の読み替えの結合経路の出どころを決める](./T49-postfix-join-path.md)

## Question

`CONTEXT.md` の population の定義は、判定の単位と配信先の単位を混ぜている。T46〜T49 の決定に合わせて直す。

## 背景

「母集団」は、次の 2 つの意味で使われている。

- 条件を評価して、該当/非該当を決める行の単位（判定の単位）
- 配信先として、そのまま送れる単位（配信先の単位）

ケース C では 2 つが一致せず、ケース A・B では一致する。`delivery_key` は予約済みで、`population_key` とは別と書かれている。

## やること

1. T46〜T49 の Resolution を読む。
2. `CONTEXT.md` の population、population_key、delivery_key の項を直す。用語が増えるなら、追記する。
3. `docs/spec/` の用語の使い方が `CONTEXT.md` と食い違う箇所を探し、一覧を Resolution に書く。仕様本文は直さない。
4. 後置、内置を用語にするかを決める。
