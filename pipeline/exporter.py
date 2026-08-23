from __future__ import annotations

from pathlib import Path

import pandas as pd


def export_result_sets(
    results: dict[str, pd.DataFrame],
    output_dir: str | Path = "data/processed",
) -> dict[str, Path]:
    """Export pipeline result datasets as CSV files."""

    if not isinstance(results, dict):
        raise TypeError("results must be a dictionary")

    required = {
        "shortlisted",
        "debarred",
        "not_shortlisted",
        "all_processed",
    }

    missing = required - set(results)
    if missing:
        raise ValueError(
            f"Missing result sets: {sorted(missing)}"
        )

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    filenames = {
        "shortlisted": "shortlisted_students.csv",
        "debarred": "debarred_students.csv",
        "not_shortlisted": "not_shortlisted_students.csv",
        "all_processed": "all_processed_students.csv",
    }

    exported: dict[str, Path] = {}

    for key, filename in filenames.items():
        dataframe = results[key]

        if not isinstance(dataframe, pd.DataFrame):
            raise TypeError(
                f"Result set '{key}' must be a pandas DataFrame"
            )

        destination = output_path / filename
        dataframe.to_csv(destination, index=False)
        exported[key] = destination

    return exported


def export_audit_records(
    records: list[dict] | pd.DataFrame,
    output_dir: str | Path = "data/processed",
) -> Path:
    """Export visible automatic and human audit records as a separate CSV."""
    if isinstance(records, pd.DataFrame):
        dataframe = records.copy()
    elif isinstance(records, list):
        dataframe = pd.DataFrame(records)
    else:
        raise TypeError("records must be a list of dictionaries or a DataFrame")

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    destination = output_path / "audit_review.csv"
    dataframe.to_csv(destination, index=False)
    return destination
