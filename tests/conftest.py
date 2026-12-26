from pathlib import Path

import pytest
from sqlglot import parse_one
from sqlglot.optimizer.qualify import qualify

from pickset.yaml_loader import load_yaml_file

REPO = Path(__file__).resolve().parent.parent
GOLDEN_DIR = REPO / "tests/golden"
FIXTURES = REPO / "tests/fixtures"


def load_test_model() -> dict:
    return load_yaml_file(FIXTURES / "semantic_model.yaml")


def golden_ids() -> list[str]:
    return sorted((p.stem for p in GOLDEN_DIR.glob("G*.yaml")), key=lambda s: (len(s), s))


def load_golden(gid: str) -> dict:
    return load_yaml_file(GOLDEN_DIR / f"{gid}.yaml")


def normalize(sql: str) -> str:
    expression = parse_one(sql.replace('"', ""), dialect="")
    expression = qualify(expression, dialect="", validate_qualify_columns=False, quote_identifiers=True)
    return expression.sql(dialect="", pretty=True, comments=False, normalize_functions="upper")


def segment(set_expression: dict, population: str = "dim_members") -> dict:
    return {"version": "0.0.1", "segment": {"name": "test_segment", "population": population, "set_expression": set_expression}}


@pytest.fixture
def golden_docs() -> list[dict]:
    return [load_golden(gid) for gid in golden_ids()]
