from __future__ import annotations

from typing import Any

import pandas as pd

from .rules import SelectionRules


AUTOMATIC_SELECTION = "Automatic selection"
HUMAN_REVIEW = "Human review"
FINAL_SELECTION = "Final selection"


def ensure_administrative_status(
    df: pd.DataFrame,
    rules: SelectionRules,
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Return processed records with only valid administrative statuses.

    Status is deliberately independent from automatic selection. Missing or
    legacy/invalid source statuses are initialized to Active and made visible
    in the audit records instead of being silently interpreted as a result.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")
    rules.validate()

    prepared = df.copy(deep=True)
    audit_records: list[dict[str, Any]] = []
    valid = {rules.active_status, rules.debarred_status}

    if "Status" not in prepared.columns:
        prepared["Status"] = rules.active_status
        for index in prepared.index:
            audit_records.append(
                {
                    "record_type": "automatic_processing",
                    "row": index,
                    "field": "Status",
                    "previous_state": pd.NA,
                    "new_state": rules.active_status,
                    "reason": "Initialized missing administrative status to Active.",
                }
            )
        return prepared, audit_records

    for index, value in prepared["Status"].items():
        normalized = str(value).strip() if not pd.isna(value) else ""
        if normalized in valid:
            prepared.at[index, "Status"] = normalized
            continue
        prepared.at[index, "Status"] = rules.active_status
        audit_records.append(
            {
                "record_type": "automatic_processing",
                "row": index,
                "field": "Status",
                "previous_state": value,
                "new_state": rules.active_status,
                "reason": "Invalid or legacy status replaced with default Active; selection labels are not administrative statuses.",
            }
        )

    return prepared, audit_records


def evaluate_selection(
    df: pd.DataFrame,
    rules: SelectionRules,
) -> pd.DataFrame:
    """Calculate automatic and final selection without changing clerk decisions."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")
    rules.validate()
    if {"Total", "Status"} - set(df.columns):
        raise ValueError("Selection requires columns: ['Status', 'Total']")

    evaluated = df.copy(deep=True)
    totals = pd.to_numeric(evaluated["Total"], errors="coerce")
    active = evaluated["Status"] == rules.active_status
    debarred = evaluated["Status"] == rules.debarred_status
    automatic = pd.Series("Not shortlisted", index=evaluated.index, dtype="string")
    automatic.loc[active & (totals >= rules.minimum_total_score)] = "Shortlisted"
    automatic.loc[debarred] = "Debarred"
    evaluated[AUTOMATIC_SELECTION] = automatic

    if HUMAN_REVIEW not in evaluated.columns:
        evaluated[HUMAN_REVIEW] = pd.Series(pd.NA, index=evaluated.index, dtype="string")
    else:
        evaluated[HUMAN_REVIEW] = evaluated[HUMAN_REVIEW].astype("string")

    final = automatic.copy()
    removed = (automatic == "Shortlisted") & (evaluated[HUMAN_REVIEW] == "Removed")
    final.loc[removed] = "Not shortlisted"
    evaluated[FINAL_SELECTION] = final
    return evaluated


def update_student_status(
    df: pd.DataFrame,
    index: Any,
    status: str,
    rules: SelectionRules,
) -> tuple[pd.DataFrame, dict[str, Any] | None]:
    """Apply one clerk administrative decision and return an audit record."""
    if status not in {rules.active_status, rules.debarred_status}:
        raise ValueError("Status must be Active or Debarred according to the current rules")
    if index not in df.index:
        raise KeyError(f"Unknown student row: {index}")
    updated = df.copy(deep=True)
    previous = updated.at[index, "Status"]
    if previous == status:
        return updated, None
    updated.at[index, "Status"] = status
    return updated, {
        "record_type": "human_action",
        "row": index,
        "field": "Status",
        "previous_state": previous,
        "new_state": status,
        "reason": "Clerk changed administrative status.",
    }


def update_human_review(
    df: pd.DataFrame,
    index: Any,
    decision: str,
) -> tuple[pd.DataFrame, dict[str, Any] | None]:
    """Record a Keep/Removed shortlist review without erasing automation."""
    if decision not in {"Keep", "Removed", ""}:
        raise ValueError("Human review must be Keep, Removed, or blank")
    if index not in df.index:
        raise KeyError(f"Unknown student row: {index}")
    if df.at[index, AUTOMATIC_SELECTION] != "Shortlisted" and decision:
        raise ValueError("Only automatically shortlisted students can receive a review decision")

    updated = df.copy(deep=True)
    previous = updated.at[index, HUMAN_REVIEW] if HUMAN_REVIEW in updated.columns else pd.NA
    updated[HUMAN_REVIEW] = updated.get(
        HUMAN_REVIEW, pd.Series(pd.NA, index=updated.index, dtype="string")
    )
    updated.at[index, HUMAN_REVIEW] = decision or pd.NA
    unchanged = (pd.isna(previous) and not decision) or (
        not pd.isna(previous) and previous == decision
    )
    if unchanged:
        return updated, None
    return updated, {
        "record_type": "human_action",
        "row": index,
        "field": HUMAN_REVIEW,
        "previous_state": previous,
        "new_state": decision or pd.NA,
        "reason": "Clerk reviewed automatic shortlist decision.",
    }


def build_result_sets(
    df: pd.DataFrame,
    shortlisted: pd.DataFrame | None = None,
) -> dict[str, pd.DataFrame]:
    """Build final result views from the current processed, evaluated dataset.

    ``shortlisted`` remains accepted for backwards compatibility; new callers
    should supply the evaluated dataframe returned by :func:`evaluate_selection`.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")
    if shortlisted is not None and not isinstance(shortlisted, pd.DataFrame):
        raise TypeError("shortlisted must be a pandas DataFrame")
    if "Status" not in df.columns:
        raise ValueError("Result generation requires a Status column")

    working = df.copy(deep=True)
    if FINAL_SELECTION not in working.columns:
        shortlisted_indices = set(shortlisted.index) if shortlisted is not None else set()
        shortlisted_df = working.loc[working.index.isin(shortlisted_indices)].copy()
        debarred_df = working.loc[working["Status"] == "Debarred"].copy()
        not_shortlisted_df = working.loc[
            (~working.index.isin(shortlisted_indices))
            & (working["Status"] != "Debarred")
        ].copy()
        return {
            "shortlisted": shortlisted_df,
            "debarred": debarred_df,
            "not_shortlisted": not_shortlisted_df,
            "all_processed": working,
        }

    return {
        "shortlisted": working.loc[working[FINAL_SELECTION] == "Shortlisted"].copy(),
        "debarred": working.loc[working["Status"] == "Debarred"].copy(),
        "not_shortlisted": working.loc[working[FINAL_SELECTION] == "Not shortlisted"].copy(),
        "all_processed": working.copy(),
    }
