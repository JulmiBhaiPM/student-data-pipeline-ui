from __future__ import annotations

import pandas as pd


def build_result_sets(
    df: pd.DataFrame,
    shortlisted: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    """
    Build separate result datasets from the processed student data.

    No records are deleted or modified.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")

    if not isinstance(shortlisted, pd.DataFrame):
        raise TypeError("shortlisted must be a pandas DataFrame")

    if "Status" not in df.columns:
        raise ValueError("Result generation requires a Status column")

    shortlisted_indices = set(shortlisted.index)

    shortlisted_df = df.loc[
        df.index.isin(shortlisted_indices)
    ].copy()

    debarred_df = df.loc[
        df["Status"] == "Debarred"
    ].copy()

    not_shortlisted_df = df.loc[
        (~df.index.isin(shortlisted_indices))
        & (df["Status"] != "Debarred")
    ].copy()

    return {
        "shortlisted": shortlisted_df,
        "debarred": debarred_df,
        "not_shortlisted": not_shortlisted_df,
        "all_processed": df.copy(),
    }