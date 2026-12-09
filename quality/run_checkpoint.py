"""PFE Radar - run all contract validations as one Great Expectations checkpoint.
Exit code 0 = all checks passed, exit code 1 = at least one check failed."""

import sys

import great_expectations as gx
import yaml
from great_expectations.checkpoint import UpdateDataDocsAction
from great_expectations.data_context.types.base import ProgressBarsConfig
from run_quality import CONNECTION, CONTRACTS_DIR, ROOT, build_expectations


def main():
    context = gx.get_context(mode="file", project_root_dir=str(ROOT))
    context.variables.progress_bars = ProgressBarsConfig(globally=False, metric_calculations=False)
    context.variables.save()

    try:
        context.data_sources.delete("pfe_radar_pg")
    except Exception:
        pass
    source = context.data_sources.add_postgres(name="pfe_radar_pg", connection_string=CONNECTION)

    validations = []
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

        validations.append(
            context.validation_definitions.add_or_update(
                gx.ValidationDefinition(
                    name=f"{meta['name']}_validation", data=batch_definition, suite=suite
                )
            )
        )

    checkpoint = context.checkpoints.add_or_update(
        gx.Checkpoint(
            name="marts_checkpoint",
            validation_definitions=validations,
            actions=[UpdateDataDocsAction(name="update_data_docs")],
        )
    )
    result = checkpoint.run()

    print("\n===== CHECKPOINT RESULT =====")
    for suite_result in result.run_results.values():
        total = len(suite_result.results)
        failed = [r for r in suite_result.results if not r.success]
        state = "PASSED" if suite_result.success else "FAILED"
        print(f"{suite_result.suite_name}: {state} ({total - len(failed)}/{total} checks ok)")
        for r in failed:
            cfg = r.expectation_config
            col = cfg.kwargs.get("column") or cfg.kwargs.get("column_A") or "(table)"
            details = r.result or {}
            print(f"   FAIL {cfg.type} -> {col}")
            if "unexpected_count" in details:
                print(
                    f"        bad rows: {details['unexpected_count']}  sample: {details.get('partial_unexpected_list')}"
                )
            elif "observed_value" in details:
                print(f"        observed: {details['observed_value']}")

    if result.success:
        print("\nQuality gate: OK")
        sys.exit(0)
    print("\nQuality gate: BLOCKED - fix the data before going further")
    sys.exit(1)


if __name__ == "__main__":
    main()
