from __future__ import annotations

from typing import Any

import pandas as pd

from pipeline.cleaner import clean_dataframe
from pipeline.profiler import profile_dataframe


def run_pipeline(
    df: pd.DataFrame,
    *,
    convert_plain_numeric_columns: bool = True,
) -> dict[str, Any]:
    """
    Run the core data-processing pipeline.

    Flow:
        Input → Profile → Clean → Re-profile
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("run_pipeline expects a pandas DataFrame")

    # 1. Profile the original input.
    before_profile = profile_dataframe(df)

    # 2. Apply conservative cleaning.
    cleaned_df, audit = clean_dataframe(
        df,
        convert_plain_numeric_columns=convert_plain_numeric_columns,
    )

    # 3. Profile the cleaned result.
    after_profile = profile_dataframe(cleaned_df)

    # 4. Determine whether the cleaned data is structurally processable.
    validation = {
        "before_status": before_profile["input_status"],
        "after_status": after_profile["input_status"],
        "rows_before": len(df),
        "rows_after": len(cleaned_df),
        "row_count_preserved": len(df) == len(cleaned_df),
        "columns_before": list(df.columns),
        "columns_after": list(cleaned_df.columns),
        "structure_valid_after_cleaning": (
            after_profile["input_status"] == "STRUCTURALLY_PROCESSABLE"
        ),
    }

    if (
        validation["row_count_preserved"]
        and validation["structure_valid_after_cleaning"]
    ):
        status = "READY_FOR_NEXT_STAGE"
    else:
        status = "REQUIRES_REVIEW"

    return {
        "status": status,
        "before_profile": before_profile,
        "cleaned_data": cleaned_df,
        "audit": audit,
        "after_profile": after_profile,
        "validation": validation,
    }