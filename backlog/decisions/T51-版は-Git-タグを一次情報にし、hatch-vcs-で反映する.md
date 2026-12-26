---
updated_date: '2026-12-26T18:38:32Z'
id: decision-137
title: T51 版は Git タグを一次情報にし、hatch-vcs で反映する
date: '2026-12-26T18:37:12Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-53（T51）

版を pyproject.toml に `version = "0.1.0"` と直書きしていた。Git タグは1つも無かった。版を持つ場所が複数あると、手で直す手間とミスが出る。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`[build-system].requires` に hatch-vcs を足す。`[project]` は `dynamic = ["version"]` にし、`[tool.hatch.version]` に `source = "vcs"` を書く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
`[project]` に `version` を書いてはいけない。タグが無く作業ツリーが汚れていると、開発版の版になる。タグを打ったあとは `uv sync --reinstall-package pickset` が必要である。
<!-- SECTION:CONSEQUENCES:END -->

