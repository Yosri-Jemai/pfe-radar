"""PFE Radar - generate the data contract and the dbt properties file from a table spec.

Usage:
    python tools/generate_from_spec.py          # write the generated files
    python tools/generate_from_spec.py --check  # fail if a generated file is missing or outdated
"""

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SPECS_DIR = ROOT / "specs"
CONTRACTS_DIR = ROOT / "contracts"
MARTS_DIR = ROOT / "pfe_radar" / "models" / "marts"

ALLOWED_TYPES = {"integer", "text", "date", "boolean", "text[]"}
REQUIRED_TABLE_KEYS = ("name", "schema", "description", "grain", "owner")
REQUIRED_COLUMN_KEYS = ("name", "type", "nullable", "description")


def validate_spec(spec):
    """Raise ValueError with a clear message if the spec is incomplete or inconsistent."""
    table = spec.get("table", {})
    for key in REQUIRED_TABLE_KEYS:
        if not table.get(key):
            raise ValueError(f"table.{key} is missing")
    columns = spec.get("columns") or []
    if not columns:
        raise ValueError("the spec has no columns")
    names = [column.get("name") for column in columns]
    if len(names) != len(set(names)):
        raise ValueError("duplicate column names")
    for column in columns:
        for key in REQUIRED_COLUMN_KEYS:
            if column.get(key) in (None, ""):
                raise ValueError(f"column {column.get('name')}: {key} is missing")
        if column["type"] not in ALLOWED_TYPES:
            raise ValueError(f"column {column['name']}: unsupported type {column['type']}")
        if not isinstance(column["nullable"], bool):
            raise ValueError(f"column {column['name']}: nullable must be true or false")


def build_contract(spec):
    table = spec["table"]
    columns = []
    for column in spec["columns"]:
        entry = {"name": column["name"], "type": column["type"], "nullable": column["nullable"]}
        if column.get("unique"):
            entry["unique"] = True
        if column.get("allowed_values"):
            entry["allowed_values"] = column["allowed_values"]
        columns.append(entry)
    return {
        "contract": {
            "name": table["name"],
            "version": "1.0.0",
            "owner": table["owner"],
            "description": table["description"],
            "table": f"{table['schema']}.{table['name']}",
            "grain": table["grain"],
            "update_frequency": "daily (batch)",
        },
        "columns": columns,
        "rules": spec.get("rules", []),
    }


def build_dbt_properties(spec):
    table = spec["table"]
    columns = []
    for column in spec["columns"]:
        entry = {
            "name": column["name"],
            "description": column["description"],
            "data_type": column["type"],
        }
        constraints, tests = [], []
        if column["nullable"] is False:
            constraints.append({"type": "not_null"})
            tests.append("not_null")
        if column.get("unique"):
            constraints.append({"type": "primary_key"})
            tests.append("unique")
        if column.get("allowed_values"):
            tests.append({"accepted_values": {"arguments": {"values": column["allowed_values"]}}})
        if constraints:
            entry["constraints"] = constraints
        if tests:
            entry["data_tests"] = tests
        columns.append(entry)
    return {
        "version": 2,
        "models": [
            {
                "name": table["name"],
                "description": table["description"],
                "config": {"contract": {"enforced": True}},
                "columns": columns,
            }
        ],
    }


def dump(data):
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100)


def header(spec_path):
    return f"# GENERATED from specs/{spec_path.name} - do not edit by hand.\n# Run: python tools/generate_from_spec.py\n"


def render_contract(spec, spec_path):
    return header(spec_path) + dump(build_contract(spec))


def render_dbt_properties(spec, spec_path):
    return header(spec_path) + dump(build_dbt_properties(spec))


def outputs(spec_path):
    """Return {file path: expected content} for one spec."""
    spec = yaml.safe_load(spec_path.read_text())
    validate_spec(spec)
    name = spec["table"]["name"]
    return {
        CONTRACTS_DIR / f"{name}.yml": render_contract(spec, spec_path),
        MARTS_DIR / f"{name}.yml": render_dbt_properties(spec, spec_path),
    }


def main():
    check = "--check" in sys.argv
    problems = 0
    for spec_path in sorted(SPECS_DIR.glob("*.yml")):
        for path, expected in outputs(spec_path).items():
            current = path.read_text() if path.exists() else None
            if current == expected:
                print(f"up to date  {path.relative_to(ROOT)}")
            elif check:
                state = "missing" if current is None else "OUT OF DATE"
                print(f"{state}  {path.relative_to(ROOT)}  (from {spec_path.name})")
                problems += 1
            else:
                path.write_text(expected)
                print(f"written     {path.relative_to(ROOT)}")
    if check and problems:
        print("\nRun: python tools/generate_from_spec.py")
        sys.exit(1)


if __name__ == "__main__":
    main()
