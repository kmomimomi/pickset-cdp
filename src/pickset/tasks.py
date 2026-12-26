"""タスク。サブコマンドと同じ名前の関数を持ち、各段階を順に呼ぶ。PythonAPI の入口でもある。"""

from typing import Any

from pickset.compile.planner import plan_segment
from pickset.compile.renderer import render_sql
from pickset.compile.resolver import resolve_segment
from pickset.segment_spec.parser import parse_segment
from pickset.semantic_model.parser import parse_semantic_model


def compile(model_doc: dict[str, Any], segment_doc: dict[str, Any]) -> str:
    """semantic model とセグメント仕様から SQL を作る。"""
    model, graph = parse_semantic_model(model_doc)
    spec = parse_segment(segment_doc)
    resolved = resolve_segment(spec, model, graph)
    plan = plan_segment(resolved)
    return render_sql(plan, model)
