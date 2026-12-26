# ADR Format

**このリポジトリ固有の規律である。** 一般的な ADR の作法（1 段落で十分、セクションは任意）より厳しい。理由は [0013](../../../docs/adr/0013-spec-as-separate-layer.md) にある ── このリポジトリは**仕様の SSoT を `docs/spec/` に分離した**ので、ADR は決定の記録だけを担う。

読む側の案内は [`docs/adr/README.md`](../../../docs/adr/README.md)。

## 場所と番号

`docs/adr/` に連番で置く（`0013-slug.md`）。**0001〜0012 は `docs/adr/pre-spec/` にあり、番号は跨いで連番を維持する。** 最大番号を `docs/adr/` と `docs/adr/pre-spec/` の両方から探して 1 つ増やす。

## テンプレート

```md
# {決定を 1 文で。「〜し、〜する」と並列に繋がったら 2 本に割る}

- Status: accepted
- Date: {YYYY-MM-DD}

## Context

{なぜこの問いが立ったか。前提となる決定への参照。判断材料（実測値、他製品の挙動）}

## Decision

{何を決めたか。**形の詳細は書かない** ── スキーマ・表・検査項目は `docs/spec/` に置く}

### 理由

{なぜそれを選んだか}

## Considered Options

{却下案とその理由。**ここが ADR の一番の価値である**}

## Consequences

{非自明な下流の影響。書けないようになったこと、他の ADR が前向きに更新されること}

## 本 ADR が決めないこと

{意識的に開けたまま残した問いと、その行き先（チケット番号）}
```

`Considered Options` と `Consequences` を省略しない。**仕様を `docs/spec/` に出した結果、この 2 つが ADR の主役になる。**

## 粒度 ── 1 ADR = 独立に反転できる決定 1 つ

判定は**可逆性テスト**で行う。

> **片方を採用して、もう片方を却下できるか？** できるなら別の ADR である。

- **限定・具体化は 1 つと数える。** 「A を採る。ただし範囲は B に限る」は分けない
- **一緒にトレードオフした決定群は 1 本に残す。** 分けると「互いに突き合わせて決めた」という情報が落ちる
- **行数は判定基準ではない**

`docs/adr/pre-spec/` の実例で校正する。

| ADR | 行数 | 判定 | 理由 |
|---|---|---|---|
| 0004 集合代数 | 53 | **通す** | 単一の決定 |
| 0012 識別子 | 118 | **通す** | 決定が 6 個に見えるが、すべて「内容から名前を導く」の具体化 |
| 0007 Ossie の構造で持ち、拡張を 2 つに限る | 253 | **通す** | 後半は前半の限定 |
| 0009 集合式と述語式の分離で定め、エスケープハッチに閉じる | 303 | **落とす** | 並列 2 つ。さらに語彙改名とテスト計画が同居 |
| 0010 時点を修飾子として表し、暗黙の述語を生成しない | 146 | **落とす** | 並列 2 つ |

**1 wayfinder チケット ＝ 1 ADR ではない。** 005 → 0005 + 0006、007 → 0008 + 0009 が先例である。セッションの境界を ADR の境界にしない。

## ADR に書かないもの

| 中身 | 行き先 |
|---|---|
| スキーマの YAML、フィールドの表、op の一覧、番号付きの検査項目、命名規則、最小の例 | `docs/spec/` |
| テストの軸、golden file の一覧、空けたままにするセル | `docs/test-plan/` |
| 語の定義と改名 | `CONTEXT.md`（ADR には改名した事実と理由だけ） |

判定式: **その記述を読む理由が「実装するため」なら仕様書、「反論に答えるため」なら ADR。**

実測値は ADR に残す ── 決定の根拠であって仕様ではない。

**`docs/spec/` の各節には根拠 ADR への参照を付ける**（0013）。仕様を変える ADR は `docs/spec/` の該当節も同じコミットで動かす。

## 本文は書き換えない

ADR は**追記専用**である。本文を直すと当時の根拠が失われる。

後続の決定が置き換えたときは、`Date:` の直後に引用ブロックを 1 つ足して「何が置き換わったか」を列挙する（`pre-spec/` の 10 本がこの形）。`Status:` に部分 supersede の状態語を増やさない ── 「どこが」を伝えられないため。

決定そのものを覆すときは新しい ADR を書き、旧 ADR の `Status:` を `superseded by ADR-NNNN` にする。

## When to offer an ADR

All three of these must be true:

1. **Hard to reverse**: the cost of changing your mind later is meaningful
2. **Surprising without context**: a future reader will look at the code and wonder "why on earth did they do it this way?"
3. **The result of a real trade-off**: there were genuine alternatives and you picked one for specific reasons

If a decision is easy to reverse, skip it: you'll just reverse it. If it's not surprising, nobody will wonder why. If there was no real alternative, there's nothing to record beyond "we did the obvious thing."

### What qualifies

- **Architectural shape.** "We're using a monorepo." "The write model is event-sourced, the read model is projected into Postgres."
- **Integration patterns between contexts.** "Ordering and Billing communicate via domain events, not synchronous HTTP."
- **Technology choices that carry lock-in.** Database, message bus, auth provider, deployment target. Not every library: just the ones that would take a quarter to swap out.
- **Boundary and scope decisions.** "Customer data is owned by the Customer context; other contexts reference it by ID only." The explicit no-s are as valuable as the yes-s.
- **Deliberate deviations from the obvious path.** "We're using manual SQL instead of an ORM because X." Anything where a reasonable reader would assume the opposite. These stop the next engineer from "fixing" something that was deliberate.
- **Constraints not visible in the code.** "We can't use AWS because of compliance requirements." "Response times must be under 200ms because of the partner API contract."
- **Rejected alternatives when the rejection is non-obvious.** If you considered GraphQL and picked REST for subtle reasons, record it; otherwise someone will suggest GraphQL again in six months.

### 逆に ADR にしないもの（このリポジトリの判断）

- **運用の仕掛け。** コミット時のレビューフック（[016](../../../.wayfinder/tickets/016-adr-review-hook.md)）は消すのが簡単なので 1 を満たさない。`docs/adr/README.md` に書く
- **書式の規律。** このファイルの内容自体。代替案との real trade-off ではなく作法である
