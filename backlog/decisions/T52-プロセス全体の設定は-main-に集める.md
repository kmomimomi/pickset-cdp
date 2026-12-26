---
updated_date: '2026-12-26T18:38:36Z'
id: decision-144
title: T52 プロセス全体の設定は main() に集める
date: '2026-12-26T18:37:17Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-54（T52）

ログの設定と標準出力の文字コードは、プロセス全体に効く。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`main()` で `_configure_logging()` と `_use_utf8_stdout()` を呼んでから `cli()` を呼ぶ。`pickset` のロガーにだけ、標準エラー向けのハンドラーを `WARNING` で付ける。`__init__.py` の `NullHandler` は残す。標準出力は `io.TextIOWrapper` のときだけ UTF-8 にする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Python API や `CliRunner` からの呼び出しには、この設定が効かない。Windows の挙動は確認していない。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
ルートロガーの `basicConfig`: 依存のログにも効くので却下した。`sqlglot` のロガーへのハンドラー追加: 依存ごとに名前が増え、sqlglot のレベルを上書きするので却下した。
<!-- SECTION:ALTERNATIVES:END -->

