---
updated_date: '2026-12-26T18:38:35Z'
id: decision-142
title: T52 CLI は Click で組む
date: '2026-12-26T18:37:16Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-54（T52）

`cli.py` の `run` は、サブコマンドによらず `compile_files` を呼んでいた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
サブコマンドは `@cli.command("compile")` で関数に結ぶ。`click` の下限は 8.2 にする。テストが `CliRunner` の `result.stderr` を読むためである。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
`CliRunner` でテストできる。`--help` の一部は Click の英語の文言になる。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
argparse と `set_defaults`: 機能は足りる。出力・エラー・終了コードの扱いを自前で書くので却下した。Click を選ぶ理由は好みである。
<!-- SECTION:ALTERNATIVES:END -->

