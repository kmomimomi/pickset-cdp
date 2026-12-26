# T35 配信日で対象を絞る例を authoring.md に足す

- label: `wayfinder:task`（AFK）
- parent: [マーケターの実務に合わせた仕様とガイドの見直し](../map-marketer-practice.md)
- status: open
- blocked-by: [T42 配信日で対象を絞る条件を仕様で支えるか決める](./T42-delivery-day-gating.md)

## Question

「配信日の『日』が 24〜28 のときだけ、会員 ID の末尾ごとに対象を出す」条件の書き方を、`docs/guide/authoring.md` に足す。T42 で Orchestration の責務と決まった場合は、このチケットを閉じて Out of scope に移す。T42 で仕様に入れないと決まった場合は、エスケープハッチの例として書く。

## 背景

T42 の背景を参照。例は T42 と同じ形（24〜28 日、末尾 1 桁を 2 値ずつ）にそろえる。

通販モデルの会員 ID は `M1`〜`M6` で、末尾で 10 通りに分けられない。例のデータでは、会員 ID の形を変える（`M0001` など）。

## 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| エスケープハッチの式の意味は検査されない | `segment-spec.md` Escape Hatches | **検証しないと明記されている** |

## やること

1. T42 の決定に合わせて、通販モデルの抜粋で例を組む。
2. 一致しない日は 0 件になることを書く。
3. compile と DuckDB で結果を確かめる。DuckDB には `CURRENT_DATE` を固定する設定が無い。生成 SQL の `CURRENT_DATE` を `DATE '2026-10-23'` などに置き換えて実行する（T42 の背景の表は、この方法で確かめた）。T31 が閉じていれば、同じ方法でテストに足す。
