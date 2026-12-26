---
id: TASK-46
title: T45 新機能を入れる版を決める
status: To Do
assignee: []
created_date: '2026-12-26T18:16:41Z'
updated_date: '2026-12-26T18:42:17Z'
field_updated_at:
  labels: '2026-12-26T18:39:07.000Z'
  content: '2026-12-26T18:42:17.089Z'
labels:
  - wayfinder:grilling
milestone: m-1
dependencies:
  - TASK-39
  - TASK-41
  - TASK-42
  - TASK-43
  - TASK-44
references:
  - 仕様書
  - テストケースと-golden
ordinal: 46000
workflow_history:
  - at: '2026-12-26T18:16:42Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

T39〜T43 で仕様に入れると決めた機能を、`0.0.1` に足すか、次の版にするか。

### 背景

前のマップ SQL 生成規則の確定と期待 SQL の反映（`docs/wayfinder/map-sql-generation.md`） は、版を `0.0.1` に固定した。`segment-spec.md` の検査 1 は `version` が `"0.0.1"` であることを確かめる。

新機能の golden ファイルは `tests/test_golden.py` の `PENDING` に入る。実装が追いつくまで、仕様には書かれているが compile できない機能が残る。

### 決めること

1. 新機能を `0.0.1` に足すか、新しい版（例: `0.0.2`）にするか。
2. 新しい版にするなら、検査 1 が受け付ける版、仕様書の版の書き分け、golden ファイルの版を決める。
3. 仕様に書かれていて実装に無い機能を、仕様書でどう示すか。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `version` は `"0.0.1"` でなければならない | `segment-spec.md` の検査 1 | 検査で保証される |

### やること

1. 上の 3 点を決める。
2. 決めた版を、仕様書と golden ファイルに反映する。

---
元ファイル: `docs/wayfinder/tickets/T45-release-version.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 T39〜T43 の新機能を 0.0.1 に足すか、新しい版（例: 0.0.2）にするか決める
- [ ] #2 新しい版にする場合は、検査 1 が受け付ける版、仕様書の版の書き分け、golden ファイルの版を決める
- [ ] #3 仕様にあって実装に無い機能を仕様書でどう示すか決める
- [ ] #4 決めた版を仕様書と golden ファイルに反映する
<!-- AC:END -->
