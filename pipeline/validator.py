from __future__ import annotations

from typing import Any

import pandas as pd


def validate_pipeline_result(
    original_df: pd.DataFrame,
    cleaned_df: pd.DataFrame,
    before_profile: dict[str, Any],
    after_profile: dict[str, Any],
    audit: dict[str, Any],
) -> dict[str, Any]:
    """
    Validate that the pipeline processed the dataset safely.

    This validates structural and processing integrity only.
    It does not make eligibility or student-selection decisions.
    """

    rows_before = len(original_df)
    rows_after = len(cleaned_df)

    columns_before = list(original_df.columns)
    columns_after = list(cleaned_df.columns)

    row_count_preserved = rows_before == rows_after
    columns_preserved = columns_before == columns_after

    after_schema = after_profile["schema"]

    core_schema_valid = after_schema["core_schema_valid"]
    duplicate_column_names = after_schema["duplicate_column_names"]

    audit_rows_match = (
        audit.get("rows_before") == rows_before
        and audit.get("rows_after") == rows_after
    )

    review_items = audit.get("review_items", [])
    review_count_matches = audit.get("review_count") == len(review_items)

    structural_valid = (
        core_schema_valid
        and not duplicate_column_names
    )

    processing_integrity_valid = (
        row_count_preserved
        and columns_preserved
        and audit_rows_match
        and review_count_matches
    )

    valid = structural_valid and processing_integrity_valid

    return {
        "valid": valid,
        "status": "VALID" if valid else "REQUIRES_REVIEW",

        # Keep these directly available because they are useful
        # to the pipeline/UI as well as to tests.
        "rows_before": rows_before,
        "rows_after": rows_after,
        "row_count_preserved": row_count_preserved,

        "columns_before": columns_before,
        "columns_after": columns_after,
        "columns_preserved": columns_preserved,

        "structure_valid_after_cleaning": structural_valid,

        "structural_checks": {
            "core_schema_valid": core_schema_valid,
            "duplicate_column_names": duplicate_column_names,
            "columns_preserved": columns_preserved,
        },

        "processing_checks": {
            "rows_before": rows_before,
            "rows_after": rows_after,
            "row_count_preserved": row_count_preserved,
            "columns_preserved": columns_preserved,
            "audit_rows_match": audit_rows_match,
            "review_count_matches": review_count_matches,
        },

        "before_status": before_profile["input_status"],
        "after_status": after_profile["input_status"],
    }