import logging
import sys

import pytest
from click.testing import CliRunner
from conftest import FIXTURES, GOLDEN_DIR

from pickset.cli import cli, main

MODEL = str(FIXTURES / "semantic_model.yaml")

runner = CliRunner()


def test_success_prints_sql():
    result = runner.invoke(cli, ["compile", "--model", MODEL, "--segment", str(GOLDEN_DIR / "G1.yaml")])
    assert result.exit_code == 0
    assert result.stdout.startswith("WITH")


def test_validation_error_exit_1_with_path(tmp_path):
    seg = tmp_path / "s.yaml"
    seg.write_text(
        (GOLDEN_DIR / "G1.yaml").read_text(encoding="utf-8").replace("AGE_GROUP", "AGE_GROUPS"),
        encoding="utf-8",
    )
    result = runner.invoke(cli, ["compile", "--model", MODEL, "--segment", str(seg)])
    assert result.exit_code == 1
    assert "segment-spec 検査6: set_expression.where.field" in result.stderr
    assert "候補: AGE_GROUP" in result.stderr


@pytest.mark.parametrize("where", [
    "{kind: predicate, field: AGE_GROUP, op: eq, value: !!binary aGVsbG8=}",
    "{kind: predicate, field: AGE_GROUP, op: eq, value: 1, 1: x}",
])
def test_unhashable_declaration_exit_1_without_traceback(tmp_path, where):
    seg = tmp_path / "s.yaml"
    seg.write_text(
        "version: 0.0.1\nsegment:\n  name: s\n  population: dim_members\n"
        f"  set_expression:\n    kind: attribute_subsegment\n    where: {where}\n",
        encoding="utf-8",
    )
    result = runner.invoke(cli, ["compile", "--model", MODEL, "--segment", str(seg)])
    assert result.exit_code == 1, result.exception
    assert "segment-spec 検査2: set_expression" in result.stderr


def test_missing_file_exit_1(tmp_path):
    result = runner.invoke(
        cli, ["compile", "--model", str(tmp_path / "none.yaml"), "--segment", str(GOLDEN_DIR / "G1.yaml")]
    )
    assert result.exit_code == 1
    assert "none.yaml" in result.stderr


def test_bad_arguments_exit_2():
    result = runner.invoke(cli, ["compile", "--model", MODEL])
    assert result.exit_code == 2


def test_main_attaches_handler_to_pickset_only(monkeypatch):
    names = ("", "pickset", "sqlglot")
    for name in names:
        logger = logging.getLogger(name)
        monkeypatch.setattr(logger, "handlers", list(logger.handlers))
        monkeypatch.setattr(logger, "level", logger.level)
    before = {name: list(logging.getLogger(name).handlers) for name in names}
    monkeypatch.setattr(sys, "argv", ["pickset", "compile", "--model", MODEL, "--segment", str(GOLDEN_DIR / "G1.yaml")])

    with pytest.raises(SystemExit) as e:
        main()

    assert e.value.code == 0
    assert any(type(h) is logging.StreamHandler for h in logging.getLogger("pickset").handlers)
    assert logging.getLogger("sqlglot").handlers == before["sqlglot"]
    assert logging.getLogger().handlers == before[""]
