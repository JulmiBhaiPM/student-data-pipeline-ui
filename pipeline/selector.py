from __future__ import annotations

import pandas as pd

from .rules import SelectionRules


def select_students(
    df: pd.DataFrame,
    rules: SelectionRules,
) -> pd.DataFrame:
    """
    Return students satisfying the current selection rules.

    A student is automatically shortlisted when:
        Total >= minimum_total_score
        AND Status is Active

    No rows in the supplied DataFrame are modified.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")

    rules.validate()

    required_columns = {"Total", "Status"}
    missing_columns = required_columns - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Selection requires columns: {sorted(missing_columns)}"
        )

    total = pd.to_numeric(df["Total"], errors="coerce")

    mask = total >= rules.minimum_total_score
    mask &= df["Status"] == rules.active_status

    return df.loc[mask].copy()
