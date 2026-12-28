---
updated_date: '2026-12-26T18:38:35Z'
id: decision-143
title: T52 例外は1か所で ClickException に変換する
date: '2026-12-26T18:37:16Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-54（T52）

`cli.py` は3つの例外を列挙して `print` し、終了コードを `return` で返していた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`_Group.invoke` で `PicksetError` を捕まえ、`click.ClickException` にする。結果は `click.echo` で標準出力に書き、診断はログと標準エラーに分ける。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
例外を足しても `cli.py` を直さなくてよい。エラーの先頭に `Error: ` が付き、終了コード1で終わる。引数の誤りは終了コード2になる。「`print` しない」という規則はコアとタスク層に向けたもので、`cli.py` は例外である。
<!-- SECTION:CONSEQUENCES:END -->

