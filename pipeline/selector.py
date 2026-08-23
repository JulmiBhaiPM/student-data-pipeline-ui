from __future__ import annotations

import pandas as pd

from pipeline.rules import SelectionRules


def select_students(
    df: pd.DataFrame,
    rules: SelectionRules,
) -> pd.DataFrame:
    """
    Return students satisfying the current selection rules.

    A student is shortlisted when:
        Total >= minimum_total_score
        AND status is Active

    No rows in the supplied DataFrame are modified.
    """

    rules.validate()

    required_columns = {"Total", "Status"}

    missing_columns = required_columns - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Selection requires columns: {sorted(missing_columns)}"
        )

    total = pd.to_numeric(df["Total"], errors="coerce")

    mask = (
        (total >= rules.minimum_total_score)
        & (df["Status"] == rules.active_status)
    )

    return df.loc[mask].copy()