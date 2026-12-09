"""PFE Radar - build Great Expectations suites from the YAML data contracts and validate the marts."""

import os
import sys
from pathlib import Path

import great_expectations as gx
import yaml
from great_expectations.data_context.types.base import ProgressBarsConfig

ROOT = Path(__file__).resolve().parent
CONTRACTS_DIR = ROOT.parent / "contracts"
CONNECTION = os.environ.get(
    "WAREHOUSE_URL", "postgresql+psycopg2://dbt_user:dbt_pass@localhost:5432/pfe_radar"
)

# contract type -> type name returned by PostgreSQL through SQLAlchemy
TYPE_MAP = {
    "integer": "INTEGER",
    "text": "TEXT",
    "date": "DATE",
    "boolean": "BOOLEAN",
    "text[]": "TEXT[]",
}

E = gx.expectations


def build_expectations(contract):
    """Translate one contract file into a list of GX expectations (no duplicates)."""
    cols = contract["columns"]
    expectations, seen = [], set()

    def add(exp, key):
        if key not in seen:
            seen.add(key)
            expectations.append(exp)

    # 1. table shape
    add(
        E.ExpectTableColumnsToMatchSet(column_set=[c["name"] for c in cols], exact_match=True),
        "columns",
    )

    # 2. column level checks from the "columns" section
    for c in cols:
        name = c["name"]
        add(E.ExpectColumnValuesToBeOfType(column=name, type_=TYPE_MAP[c["type"]]), ("type", name))
        if c.get("nullable") is False:
            add(E.ExpectColumnValuesToNotBeNull(column=name), ("notnull", name))
        if c.get("unique"):
            add(E.ExpectColumnValuesToBeUnique(column=name), ("unique", name))
        if c.get("allowed_values"):
            add(
                E.ExpectColumnValuesToBeInSet(column=name, value_set=c["allowed_values"]),
                ("set", name),
            )

    # 3. business rules from the "rules" section
    for r in contract.get("rules", []):
        kind = r["rule"]
        if kind == "row_count_min":
            add(E.ExpectTableRowCountToBeBetween(min_value=r["value"]), "rowcount")
        elif kind == "column_unique":
            add(E.ExpectColumnValuesToBeUnique(column=r["column"]), ("unique", r["column"]))
        elif kind == "column_not_null":
            add(E.ExpectColumnValuesToNotBeNull(column=r["column"]), ("notnull", r["column"]))
        elif kind == "column_values_in_set":
            add(
                E.ExpectColumnValuesToBeInSet(column=r["column"], value_set=r["values"]),
                ("set", r["column"]),
            )
        elif kind == "column_pair_ordered":
            add(
                E.ExpectColumnPairValuesAToBeGreaterThanB(
                    column_A=r["later"],
                    column_B=r["earlier"],
                    or_equal=True,
                    ignore_row_if="either_value_is_missing",
                ),
                ("pair", r["earlier"], r["later"]),
            )
        else:
            raise ValueError(f"Unknown rule type: {kind}")
    return expectations


def main():
    context = gx.get_context(mode="file", project_root_dir=str(ROOT))
    context.variables.progress_bars = ProgressBarsConfig(globally=False, metric_calculations=False)
    context.variables.save()

    # start from a clean data source so the script can be re-run safely
    try:
        context.data_sources.delete("pfe_radar_pg")
    except Exception:
        pass
    source = context.data_sources.add_postgres(name="pfe_radar_pg", connection_string=CONNECTION)

    all_ok = True
    for path in sorted(CONTRACTS_DIR.glob("*.yml")):
        contract = yaml.safe_load(path.read_text())
        meta = contract["contract"]
        schema, table = meta["table"].split(".")

        asset = source.add_table_asset(name=table, table_name=table, schema_name=schema)
        batch_definition = asset.add_batch_definition_whole_table("whole_table")

        suite = gx.ExpectationSuite(name=f"{meta['name']}_suite")
        for exp in build_expectations(contract):
            suite.add_expectation(exp)
        suite = context.suites.add_or_update(suite)

        validation = context.validation_definitions.add_or_update(
            gx.ValidationDefinition(
                name=f"{meta['name']}_validation", data=batch_definition, suite=suite
            )
        )
        result = validation.run()

        print(
            f"\n=== {meta['name']} ({meta['table']}) : {'PASSED' if result.success else 'FAILED'} ==="
        )
        for r in result.results:
            status = "ok  " if r.success else "FAIL"
            cfg = r.expectation_config
            col = cfg.kwargs.get("column") or cfg.kwargs.get("column_A") or "(table)"
            print(f"  [{status}] {cfg.type} -> {col}")
        all_ok = all_ok and result.success

    context.build_data_docs()
    print("\nData docs built in:", ROOT / "gx" / "uncommitted" / "data_docs" / "local_site")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
