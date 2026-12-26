# T45 新機能を入れる版を決める

- label: `wayfinder:grilling`
- parent: [マーケターの実務に合わせた仕様とガイドの見直し](../map-marketer-practice.md)
- status: open
- blocked-by: [T39 セグメントから別のセグメントを参照できるようにするか決める](./T39-segment-reference.md), [T40 値だけを替える複製をパラメータで支えるか決める](./T40-segment-parameters.md), [T41 relative_date の基準日を CURRENT_DATE 以外にできるようにするか決める](./T41-relative-date-base.md), [T42 配信日で対象を絞る条件を仕様で支えるか決める](./T42-delivery-day-gating.md), [T43 月単位の relative_date を足すか決める](./T43-relative-date-month.md)

## Question

T39〜T43 で仕様に入れると決めた機能を、`0.0.1` に足すか、次の版にするか。

## 背景

前のマップ [SQL 生成規則の確定と期待 SQL の反映](../map-sql-generation.md) は、版を `0.0.1` に固定した。`segment-spec.md` の検査 1 は `version` が `"0.0.1"` であることを確かめる。

新機能の golden ファイルは `tests/test_golden.py` の `PENDING` に入る。実装が追いつくまで、仕様には書かれているが compile できない機能が残る。

## 決めること

1. 新機能を `0.0.1` に足すか、新しい版（例: `0.0.2`）にするか。
2. 新しい版にするなら、検査 1 が受け付ける版、仕様書の版の書き分け、golden ファイルの版を決める。
3. 仕様に書かれていて実装に無い機能を、仕様書でどう示すか。

## 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `version` は `"0.0.1"` でなければならない | `segment-spec.md` の検査 1 | 検査で保証される |

## やること

1. 上の 3 点を決める。
2. 決めた版を、仕様書と golden ファイルに反映する。
