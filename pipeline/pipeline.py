from __future__ import annotations

import pandas as pd

from .cleaner import clean_dataframe
from .profiler import profile_dataframe
from .results import build_result_sets
from .rules import SelectionRules
from .selector import select_students
from .validator import validate_pipeline_result


def _build_pipeline_parts(
    df: pd.DataFrame,
) -> tuple[
    pd.DataFrame,
    dict,
    dict,
    dict,
]:
    """Build the cleaning and profiling stages of the pipeline."""

    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")

    before_profile = profile_dataframe(df)

    cleaned_df, audit = clean_dataframe(df)

    after_profile = profile_dataframe(cleaned_df)

    return cleaned_df, before_profile, after_profile, audit


def run_pipeline(df: pd.DataFrame) -> dict:
    """Run the complete student-data processing pipeline."""

    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")

    cleaned_df, before_profile, after_profile, audit = _build_pipeline_parts(df)

    validation = validate_pipeline_result(
        df,
        cleaned_df,
        before_profile,
        after_profile,
        audit,
    )

    if not validation["valid"]:
        return {
            "status": "REQUIRES_HUMAN_REVIEW",
            "before_profile": before_profile,
            "cleaned_data": cleaned_df,
            "audit": audit,
            "after_profile": after_profile,
            "validation": validation,
            "results": {
                "shortlisted": cleaned_df.iloc[0:0].copy(),
                "debarred": cleaned_df.iloc[0:0].copy(),
                "not_shortlisted": cleaned_df.copy(),
                "all_processed": cleaned_df.copy(),
            },
        }

    rules = SelectionRules()

    # Status is application-level state.
    # Raw CSV files do not contain this column, so new students
    # start as Active before selection is performed.
    result_df = cleaned_df.copy()

    if "Status" not in result_df.columns:
        result_df["Status"] = rules.active_status

    shortlisted = select_students(result_df, rules)

    # Mark the students selected by the current rules.
    result_df.loc[
        result_df.index.isin(shortlisted.index),
        "Status",
    ] = "Shortlisted"

    results = build_result_sets(
        result_df,
        shortlisted,
    )

    return {
        "status": "READY_FOR_NEXT_STAGE",
        "before_profile": before_profile,
        "cleaned_data": result_df,
        "audit": audit,
        "after_profile": after_profile,
        "validation": validation,
        "results": results,
    }