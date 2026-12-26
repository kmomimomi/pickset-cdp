---
updated_date: '2026-12-26T18:38:36Z'
id: decision-145
title: T52 Python API は dict を受け取る tasks.compile の1つにする
date: '2026-12-26T18:37:18Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-54（T52）

`compile_segment`（dict）と `usecases.compile_files`（パス）の2系統の入口があった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
公開するのは `pickset.tasks` の関数、`pickset.errors` の例外クラス、`pickset.__version__` である。ファイルを受け取る関数は公開しない。関数名はサブコマンドと同じにする。再エクスポートと `__all__` は置かない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
`from pickset import tasks` で読み込み、`tasks.compile(...)` と呼ぶ。「公開する関数は動詞と目的語の名前にする」という規則は取り下げた。名前の一致を確かめる検査は無い。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
`compile_task` のように `_task` を付ける案: 目的語はモジュール名 `tasks` が補うので不採用。ファイル版も公開する案: 公開が2つになり名前の一致が崩れる。`compile_segment` のまま残す案: `compile` と名前が不一致のままになる。
<!-- SECTION:ALTERNATIVES:END -->

