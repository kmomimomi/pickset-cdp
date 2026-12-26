---
updated_date: '2026-12-26T18:38:43Z'
id: decision-159
title: T56 references.py をタグの処理と参照の解決に割る
date: '2026-12-26T18:37:27Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-58（T56）

`segment_spec` が `references.py` を通して `semantic_model` に依存していた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`tag_tokens`・`replace_tags`・`TAG_PATTERN` を `segment_spec/tags.py` に移す。`FieldReference`・`resolve_reference`・`reachable_field_names` は `compile/references.py` に残す。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
`segment_spec` は `semantic_model` に依存しなくなった。
<!-- SECTION:CONSEQUENCES:END -->

