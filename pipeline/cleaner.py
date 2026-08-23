from __future__ import annotations

import re
from typing import Any

import pandas as pd


MISSING_TOKENS = {
    "",
    "na",
    "n/a",
    "nan",
    "none",
    "null",
    "nil",
    "-",
    "--",
}


def _is_missing_like(value: Any) -> bool:
    """Return True for actual missing values and common textual markers."""
    if pd.isna(value):
        return True

    if isinstance(value, str):
        return value.strip().lower() in MISSING_TOKENS

    return False


def _normalize_value(value: Any) -> tuple[Any, str | None]:
    """Apply only safe, non-semantic normalization to one value."""
    if _is_missing_like(value):
        if pd.isna(value):
            return value, None
        return pd.NA, "standardized_missing_token"

    if isinstance(value, str):
        stripped = value.strip()

        if stripped != value:
            return stripped, "trimmed_whitespace"

    return value, None


_DECORATED_MARK_RE = re.compile(
    r"^([-+]?(?:\d+(?:\.\d*)?|\.\d+))\s*marks?$", re.IGNORECASE
)
_GRADE_RE = re.compile(r"^grade\s+(\d+(?:\.\d*)?)$", re.IGNORECASE)


def _normalize_known_student_value(column: str, value: Any) -> tuple[Any, str | None]:
    """Normalize formats whose meaning is explicit in the student-data schema."""
    if not isinstance(value, str):
        return value, None

    if column in {"Math", "Science", "English", "Total"}:
        match = _DECORATED_MARK_RE.fullmatch(value)
        if match:
            return match.group(1), "normalized_decorated_mark"

    if column == "Grade":
        match = _GRADE_RE.fullmatch(value)
        if match:
            return match.group(1), "normalized_grade_label"

    if column == "Gender":
        canonical = {"m": "Male", "male": "Male", "f": "Female", "female": "Female"}
        normalized = canonical.get(value.casefold())
        if normalized and normalized != value:
            return normalized, "normalized_gender_label"

    return value, None


def _plain_numeric_series(series: pd.Series) -> bool:
    """
    Return True only when every non-missing value is already an
    unambiguous plain number or numeric string.

    Values such as '50 marks' are deliberately rejected because
    interpreting decorated text is a semantic decision.
    """
    non_missing = series.dropna()

    if non_missing.empty:
        return False

    for value in non_missing:
        if isinstance(value, bool):
            return False

        if isinstance(value, (int, float)):
            continue

        if isinstance(value, str):
            text = value.strip().replace(",", "")

            try:
                float(text)
            except ValueError:
                return False

            continue

        return False

    return True


def _convert_plain_numeric_series(series: pd.Series) -> pd.Series:
    """Convert an unambiguously numeric series without changing its meaning."""
    return pd.to_numeric(series, errors="coerce")


def clean_dataframe(
    df: pd.DataFrame,
    *,
    convert_plain_numeric_columns: bool = True,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """
    Conservatively clean a copy of a DataFrame and return an audit report.

    Automatic actions are intentionally limited to:

    1. Standardizing common textual missing markers to pd.NA.
    2. Removing leading/trailing whitespace from text values.
    3. Converting columns to numeric only when every non-missing value
       is unambiguously numeric.

    The cleaner never silently:

    - renames columns;
    - merges categories;
    - removes duplicate rows;
    - invents missing values;
    - repairs arithmetic inconsistencies;
    - decides eligibility.

    Ambiguous issues are reported for human review instead.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("clean_dataframe expects a pandas DataFrame")

    cleaned = df.copy(deep=True)

    changes: list[dict[str, Any]] = []
    review_items: list[dict[str, Any]] = []

    # ---------------------------------------------------------
    # PASS 1: Safe value-level normalization
    # ---------------------------------------------------------

    for column in cleaned.columns:
        for index in cleaned.index:

            old_value = cleaned.at[index, column]

            normalized_value, normalization_action = _normalize_value(old_value)
            known_value, known_action = _normalize_known_student_value(
                column, normalized_value
            )

            if normalization_action is None and known_action is None:
                continue

            cleaned.at[index, column] = known_value

            if normalization_action is not None:
                changes.append(
                    {
                        "row": index,
                        "column": column,
                        "old_value": old_value,
                        "new_value": normalized_value,
                        "action": normalization_action,
                    }
                )
            if known_action is not None:
                changes.append(
                    {
                        "row": index,
                        "column": column,
                        "old_value": normalized_value,
                        "new_value": known_value,
                        "action": known_action,
                    }
                )

    # ---------------------------------------------------------
    # PASS 2: Conservative numeric conversion
    # ---------------------------------------------------------

    if convert_plain_numeric_columns:

        for column in cleaned.columns:

            series = cleaned[column]

            if not _plain_numeric_series(series):
                continue

            converted = _convert_plain_numeric_series(series)

            if str(series.dtype) == str(converted.dtype):
                continue

            for index in series.index:

                old_value = series.at[index]
                new_value = converted.at[index]

                if pd.isna(old_value) and pd.isna(new_value):
                    continue

                if old_value != new_value:

                    changes.append(
                        {
                            "row": index,
                            "column": column,
                            "old_value": old_value,
                            "new_value": new_value,
                            "action": "safe_numeric_conversion",
                        }
                    )

            cleaned[column] = converted

    # ---------------------------------------------------------
    # REVIEW-ONLY CHECKS
    # ---------------------------------------------------------

    # Duplicates are reported, NEVER deleted.
    duplicate_rows = int(cleaned.duplicated().sum())

    if duplicate_rows:

        review_items.append(
            {
                "type": "duplicate_rows",
                "count": duplicate_rows,
                "severity": "REVIEW",
                "reason": (
                    "Duplicate records detected; "
                    "no records were removed."
                ),
            }
        )

    # Missing values remaining after safe normalization.
    missing_values = {
        column: int(cleaned[column].isna().sum())
        for column in cleaned.columns
    }

    remaining_missing = {
        column: count
        for column, count in missing_values.items()
        if count > 0
    }

    if remaining_missing:

        review_items.append(
            {
                "type": "missing_values",
                "columns": remaining_missing,
                "severity": "REVIEW",
                "reason": (
                    "Missing values remain after safe normalization; "
                    "no values were invented."
                ),
            }
        )

    if "Gender" in cleaned.columns:
        ambiguous_gender_rows = [
            index
            for index, value in cleaned["Gender"].items()
            if (
                isinstance(value, str) and value.strip() in {"0", "1"}
            )
            or (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and value in {0, 1}
            )
        ]
        if ambiguous_gender_rows:
            review_items.append(
                {
                    "type": "ambiguous_gender_encoding",
                    "rows": ambiguous_gender_rows[:100],
                    "count": len(ambiguous_gender_rows),
                    "severity": "REVIEW",
                    "reason": "Gender values 0/1 were retained because their meaning is not defined by the source contract.",
                }
            )

    # ---------------------------------------------------------
    # AUDIT REPORT
    # ---------------------------------------------------------

    audit = {
        "changes": changes,
        "change_count": len(changes),
        "review_items": review_items,
        "review_count": len(review_items),
        "rows_before": len(df),
        "rows_after": len(cleaned),
        "columns_before": list(df.columns),
        "columns_after": list(cleaned.columns),
    }

    return cleaned, audit
