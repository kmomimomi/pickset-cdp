import datetime

import pytest

from pickset.errors import InputFileError
from pickset.yaml_loader import load_yaml_file, load_yaml_text


def test_on_key_is_string():
    assert load_yaml_text("on: [{from: A, op: eq, to: B}]") == {"on": [{"from": "A", "op": "eq", "to": "B"}]}


def test_yes_no_on_off_values_are_strings():
    assert load_yaml_text("v: [no, yes, on, off]") == {"v": ["no", "yes", "on", "off"]}


def test_true_false_are_bools():
    assert load_yaml_text("v: [true, false, True, FALSE]") == {"v": [True, False, True, False]}


def test_date_and_datetime_are_typed():
    assert load_yaml_text("d: 2026-08-13") == {"d": datetime.date(2026, 8, 13)}
    assert isinstance(load_yaml_text("t: 2026-08-13T10:00:00")["t"], datetime.datetime)


def test_top_level_must_be_mapping():
    with pytest.raises(InputFileError):
        load_yaml_text("- a\n- b")


def test_broken_yaml_is_input_file_error():
    with pytest.raises(InputFileError):
        load_yaml_text("a: [")


def test_missing_file_is_input_file_error(tmp_path):
    with pytest.raises(InputFileError):
        load_yaml_file(tmp_path / "none.yaml")


def test_file_is_read_as_utf8(tmp_path):
    p = tmp_path / "m.yaml"
    p.write_bytes("name: 決済\n".encode("utf-8"))
    assert load_yaml_file(p) == {"name": "決済"}
