"""Unit tests: the data contracts must be valid and must stay in sync with the dbt models."""

from pathlib import Path

import pytest
import yaml
from run_quality import TYPE_MAP, build_expectations

ROOT = Path(__file__).resolve().parent.parent
CONTRACT_FILES = sorted((ROOT / "contracts").glob("*.yml"))
DBT_MARTS_DIR = ROOT / "pfe_radar" / "models" / "marts"


def load_contract(path):
    return yaml.safe_load(path.read_text())


def load_dbt_models():
    models = {}
    for path in sorted(DBT_MARTS_DIR.glob("*.yml")):
        for model in yaml.safe_load(path.read_text()).get("models", []):
            models[model["name"]] = model
    return models


def test_contract_files_exist():
    assert CONTRACT_FILES, "No contract file found in contracts/"


@pytest.mark.parametrize("path", CONTRACT_FILES, ids=lambda p: p.name)
def test_contract_structure(path):
    contract = load_contract(path)
    meta = contract["contract"]
    for key in ("name", "version", "table", "grain"):
        assert meta.get(key), f"{path.name}: missing contract.{key}"

    names = [column["name"] for column in contract["columns"]]
    assert len(names) == len(set(names)), f"{path.name}: duplicate column names"
    for column in contract["columns"]:
        assert column["type"] in TYPE_MAP, f"{path.name}: unsupported type {column['type']}"
        assert isinstance(column.get("nullable"), bool), (
            f"{column['name']}: nullable must be true/false"
        )


@pytest.mark.parametrize("path", CONTRACT_FILES, ids=lambda p: p.name)
def test_expectations_cover_the_contract(path):
    contract = load_contract(path)
    expectations = build_expectations(contract)
    assert expectations, "No expectation generated"

    not_null = {
        e.column for e in expectations if type(e).__name__ == "ExpectColumnValuesToNotBeNull"
    }
    unique = {e.column for e in expectations if type(e).__name__ == "ExpectColumnValuesToBeUnique"}
    for column in contract["columns"]:
        if column["nullable"] is False:
            assert column["name"] in not_null, f"{column['name']}: not-null check missing"
        if column.get("unique"):
            assert column["name"] in unique, f"{column['name']}: unique check missing"


@pytest.mark.parametrize("path", CONTRACT_FILES, ids=lambda p: p.name)
def test_contract_matches_dbt_model(path):
    """The YAML contract and the dbt model contract describe the same table."""
    contract = load_contract(path)
    model_name = contract["contract"]["table"].split(".")[-1]
    dbt_models = load_dbt_models()
    assert model_name in dbt_models, f"{model_name} is not described in _marts.yml"

    dbt_columns = {column["name"]: column for column in dbt_models[model_name]["columns"]}
    contract_columns = {column["name"]: column for column in contract["columns"]}
    assert set(contract_columns) == set(dbt_columns), f"{model_name}: column lists differ"

    for name, column in contract_columns.items():
        assert column["type"] == dbt_columns[name]["data_type"], (
            f"{model_name}.{name}: type differs"
        )
        constraints = {c["type"] for c in dbt_columns[name].get("constraints", [])}
        dbt_not_null = bool(constraints & {"not_null", "primary_key"})
        assert dbt_not_null == (column["nullable"] is False), (
            f"{model_name}.{name}: nullability differs"
        )
