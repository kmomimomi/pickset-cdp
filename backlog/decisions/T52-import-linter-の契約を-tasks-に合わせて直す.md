---
updated_date: '2026-12-26T18:38:37Z'
id: decision-147
title: T52 import-linter の契約を tasks に合わせて直す
date: '2026-12-26T18:37:19Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-54（T52）

`usecases` と `compiler` が無くなった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
コアと入出力層の禁止先を `pickset.cli` と `pickset.tasks` にする。CLI は `tasks` と `yaml_loader` だけを呼ぶ契約に改名する。sqlglot の契約の対象 `usecases`・`compiler` を `tasks` に替える。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
「Click を import するのは `cli.py` だけ」と「`tasks.py` は `cli.py` を import しない」は、この時点では契約にしていない。

### 決定の関係

- この決定は decision-152（T54 sql_expressions を sql_inspection と sql_builder に分ける）に一部を更新された。sqlglot を import できるモジュールの契約を変えた
- この決定は decision-160（T56 import-linter の契約をパッケージ単位の9つにする）に一部を更新された。契約をパッケージ単位に書き直し、T52 の積み残しを足した
<!-- SECTION:CONSEQUENCES:END -->

