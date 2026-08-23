from __future__ import annotations

from typing import Any

import pandas as pd

from pipeline.cleaner import clean_dataframe
from pipeline.profiler import profile_dataframe
from pipeline.validator import validate_pipeline_result


def run_pipeline(
    df: pd.DataFrame,
    *,
    convert_plain_numeric_columns: bool = True,
) -> dict[str, Any]:
    """
    Run the core data-processing pipeline.

    Flow:
        Input → Profile → Clean → Re-profile → Validate
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("run_pipeline expects a pandas DataFrame")

    before_profile = profile_dataframe(df)

    cleaned_df, audit = clean_dataframe(
        df,
        convert_plain_numeric_columns=convert_plain_numeric_columns,
    )

    after_profile = profile_dataframe(cleaned_df)

    validation = validate_pipeline_result(
        df,
        cleaned_df,
        before_profile,
        after_profile,
        audit,
    )

    return {
        "status": (
            "READY_FOR_NEXT_STAGE"
            if validation["valid"]
            else "REQUIRES_REVIEW"
        ),
        "before_profile": before_profile,
        "cleaned_data": cleaned_df,
        "audit": audit,
        "after_profile": after_profile,
        "validation": validation,
    }