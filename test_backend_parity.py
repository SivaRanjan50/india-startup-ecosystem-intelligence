"""Compare the local SQL Server and DuckDB dashboard data layers.

Run from the repository root with the virtual environment active.
This test is read-only; it creates temporary local result files only.
"""

import argparse
from contextlib import redirect_stdout, redirect_stderr
import os
from pathlib import Path
import pickle
import subprocess
import sys
import tempfile
import traceback

import pandas as pd
from pandas.testing import assert_frame_equal


PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_DUCKDB = (
    PROJECT_ROOT.parent / "Startup_DuckDB_Deployment" / "startup_demo.duckdb"
)

SCENARIOS = {
    "Unfiltered": {},
    "Financial year": {"financial_year": "2024-25"},
    "State": {"state": "Maharashtra"},
    "Industry": {"industry": "IT Services"},
    "Approved": {"status": "APPROVE"},
    "Cancelled": {"status": "CANCELLED"},
    "Expired": {"status": "EXPIRED"},
    "Combined filters": {
        "financial_year": "2024-25",
        "state": "Maharashtra",
        "industry": "IT Services",
    },
    "Empty cohort": {
        "financial_year": "2016-17",
        "state": "Chandigarh",
        "status": "APPROVE",
    },
}


def capture(backend, output_path):
    """Run in a fresh process so backend configuration and caches are isolated."""
    os.environ["STARTUP_DB_BACKEND"] = backend
    sys.path.insert(0, str(PROJECT_ROOT / "dashboard"))

    import data

    if data.DB_BACKEND != backend:
        raise RuntimeError("Selected backend does not match requested backend")

    modules = {
        "Executive Overview": data.get_filtered_dashboard_data,
        "Geographical Analysis": data.get_geography_data,
        "Industry & Sector": data.get_industry_sector_data,
        "Startup Lifecycle": data.get_lifecycle_data,
        "Recognition Status": data.get_recognition_data,
        "Growth & Trends": data.get_growth_trends_data,
    }

    results = {}
    errors = {}

    print(f"\n{'=' * 75}\nCAPTURING {backend.upper()}\n{'=' * 75}", flush=True)

    # Silence routine profiling output while keeping error tracebacks.
    with open(os.devnull, "w", encoding="utf-8") as sink:
        try:
            with redirect_stdout(sink), redirect_stderr(sink):
                data.warm_up_connection()
                results["filter_options"] = data.get_filter_options()
        except Exception:
            errors["filter_options"] = traceback.format_exc()

        for scenario, filters in SCENARIOS.items():
            failures_before = len(errors)
            for name, func in modules.items():
                key = (scenario, name)
                try:
                    with redirect_stdout(sink), redirect_stderr(sink):
                        results[key] = func(filters.copy())
                except Exception:
                    errors[key] = traceback.format_exc()

            passed = len(modules) - (len(errors) - failures_before)
            print(f"{scenario:<24} {passed}/{len(modules)} modules captured", flush=True)

    # These temporary pickles are generated and consumed only by this script.
    with open(output_path, "wb") as handle:
        pickle.dump((results, errors), handle, protocol=pickle.HIGHEST_PROTOCOL)

    if data.engine is not None:
        data.engine.dispose()


def canonical(frame):
    """Ignore incidental database row order, but retain all rows and columns."""
    if frame.empty or len(frame.columns) == 0:
        return frame.reset_index(drop=True)

    return frame.sort_values(
        by=list(frame.columns),
        kind="stable",
        na_position="last"
    ).reset_index(drop=True)


def compare_frames(left, right):
    if set(left) != set(right):
        raise AssertionError(f"Result keys differ: {set(left)} vs {set(right)}")

    for key in left:
        if not isinstance(left[key], pd.DataFrame) or not isinstance(right[key], pd.DataFrame):
            raise AssertionError(f"{key}: expected pandas DataFrames")

        if list(left[key].columns) != list(right[key].columns):
            raise AssertionError(f"{key}: column names/order differ")

        try:
            assert_frame_equal(
                canonical(left[key]),
                canonical(right[key]),
                check_dtype=False,
                check_index_type=False,
                check_column_type=False,
                check_exact=False,
                rtol=1e-9,
                atol=1e-8,
            )
        except AssertionError as exc:
            raise AssertionError(f"{key}: {exc}") from exc


def main(duckdb_path):
    duckdb_path = Path(duckdb_path).expanduser().resolve()
    if not duckdb_path.is_file():
        raise FileNotFoundError(f"DuckDB snapshot not found: {duckdb_path}")

    env = os.environ.copy()
    env["STARTUP_DUCKDB_PATH"] = str(duckdb_path)
    script = Path(__file__).resolve()

    # Each backend runs in its own interpreter. Temporary results stay local.
    with tempfile.TemporaryDirectory(prefix="startup_backend_parity_") as folder:
        captures = {}
        for backend in ("sqlserver", "duckdb"):
            output = Path(folder) / f"{backend}.pkl"
            subprocess.run(
                [sys.executable, str(script), "--capture", backend, str(output)],
                cwd=PROJECT_ROOT,
                env=env,
                check=True
            )
            with output.open("rb") as handle:
                captures[backend] = pickle.load(handle)

        sql, sql_errors = captures["sqlserver"]
        duck, duck_errors = captures["duckdb"]

        print("\n" + "=" * 75)
        print("BACKEND RESULT PARITY")
        print("=" * 75)

        checks = 0
        passed = 0
        keys = ["filter_options"] + [
            (scenario, module)
            for scenario in SCENARIOS
            for module in (
                "Executive Overview", "Geographical Analysis", "Industry & Sector",
                "Startup Lifecycle", "Recognition Status", "Growth & Trends"
            )
        ]

        for key in keys:
            checks += 1
            label = "Filter dimensions" if key == "filter_options" else " / ".join(key)
            try:
                for backend, errors in (("SQL Server", sql_errors), ("DuckDB", duck_errors)):
                    if key in errors:
                        raise AssertionError(f"{backend} execution error:\n{errors[key]}")
                if key == "filter_options":
                    if sql[key] != duck[key]:
                        raise AssertionError("Filter options differ")
                else:
                    compare_frames(sql[key], duck[key])

                passed += 1
                print(f"{label:<60} PASSED")
            except Exception as exc:
                print(f"{label:<60} FAILED")
                print(str(exc)[:2000])

        print("-" * 75)
        print(f"Checks passed: {passed}/{checks}")
        print("BACKEND PARITY PASSED" if passed == checks else "BACKEND PARITY FAILED")
        print("=" * 75)
        return 0 if passed == checks else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duckdb", default=str(DEFAULT_DUCKDB),
                        help="Path to local validated DuckDB snapshot.")
    parser.add_argument("--capture", nargs=2, metavar=("BACKEND", "OUTPUT"),
                        help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.capture:
        capture(*args.capture)
    else:
        sys.exit(main(args.duckdb))
