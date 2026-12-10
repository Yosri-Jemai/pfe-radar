"""Tests for the table specs: valid structure, generated files up to date, SQL model present."""

import pytest
import yaml
from generate_from_spec import (
    ALLOWED_TYPES,
    MARTS_DIR,
    SPECS_DIR,
    outputs,
    validate_spec,
)
from run_quality import TYPE_MAP, build_expectations

SPEC_FILES = sorted(SPECS_DIR.glob("*.yml"))


def load_spec(path):
    return yaml.safe_load(path.read_text())


def test_spec_files_exist():
    assert SPEC_FILES, "No spec found in specs/"


def test_allowed_types_are_supported_by_the_quality_checks():
    assert ALLOWED_TYPES <= set(TYPE_MAP)


@pytest.mark.parametrize("path", SPEC_FILES, ids=lambda p: p.name)
def test_spec_is_valid(path):
    validate_spec(load_spec(path))


@pytest.mark.parametrize("path", SPEC_FILES, ids=lambda p: p.name)
def test_generated_files_are_up_to_date(path):
    for generated_path, expected in outputs(path).items():
        assert generated_path.exists(), f"{generated_path.name} is missing: run the generator"
        assert generated_path.read_text() == expected, (
            f"{generated_path.name} is out of date: run python tools/generate_from_spec.py"
        )


@pytest.mark.parametrize("path", SPEC_FILES, ids=lambda p: p.name)
def test_sql_model_exists(path):
    name = load_spec(path)["table"]["name"]
    assert (MARTS_DIR / f"{name}.sql").exists(), f"models/marts/{name}.sql is missing"


@pytest.mark.parametrize("path", SPEC_FILES, ids=lambda p: p.name)
def test_spec_rules_become_quality_checks(path):
    contract = yaml.safe_load(next(iter(outputs(path).values())))
    assert build_expectations(contract), "No quality check generated from the spec"
