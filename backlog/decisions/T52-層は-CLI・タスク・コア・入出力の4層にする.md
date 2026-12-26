---
updated_date: '2026-12-26T18:38:37Z'
id: decision-146
title: T52 層は CLI・タスク・コア・入出力の4層にする
date: '2026-12-26T18:37:18Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-54（T52）

`compile_files` はファイルのパスを受け取る。dict を持つ GUI のサーバーからは使えず、ユースケースではなかった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`usecases.py` を廃止し、`compiler.py` を `tasks.py` に統合する。ファイルの読み込みは `cli.py` が `yaml_loader` で行う。用語は「タスク」に固定する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
サブコマンドを足すときは、ファイルの読み込みを各コマンドに書く。共通化は増えた時点で決める。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
以前の `usecases.py`（パスを受け取る層）を残す案: GUI のサーバーから使えず、入口が2つになる。「サービス」は役割が決まらず、「ランナー」は dbt で2つの意味を持つので使わない。
<!-- SECTION:ALTERNATIVES:END -->

