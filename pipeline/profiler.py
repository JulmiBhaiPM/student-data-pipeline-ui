from __future__ import annotations

import re
from typing import Any

import pandas as pd


# These are the fields required to perform the core student-selection logic.
# Gender is intentionally NOT treated as a fatal schema requirement because
# it is not an eligibility criterion in the supplied task.
CORE_REQUIRED_COLUMNS = [
    "Name",
    "Grade",
    "Math",
    "Science",
    "English",
    "Total",
]

OPTIONAL_COLUMNS = [
    "Gender",
]

EXPECTED_COLUMNS = CORE_REQUIRED_COLUMNS + OPTIONAL_COLUMNS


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
    """Detect actual and textual missing-value representations."""
    if pd.isna(value):
        return True

    if isinstance(value, str):
        return value.strip().lower() in MISSING_TOKENS

    return False


def _clean_text_for_inspection(value: Any) -> str:
    """Create a non-destructive inspection representation."""
    if _is_missing_like(value):
        return ""

    return str(value).strip()


def _numeric_parse(value: Any) -> float | None:
    """
    Try to detect whether a value contains a meaningful numeric value.

    This is diagnostic only. It does NOT change the original data.
    Examples:
        47          -> 47
        "47"        -> 47
        "47 marks"  -> 47
        " 47.5 "    -> 47.5
        "forty"     -> None
    """
    if _is_missing_like(value):
        return None

    if isinstance(value, bool):
        return None

    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip().replace(",", "")

    # A number may have surrounding text, e.g. "47 marks".
    match = re.search(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)", text)

    if not match:
        return None

    try:
        return float(match.group())
    except ValueError:
        return None


def _numeric_analysis(series: pd.Series) -> dict[str, Any]:
    """Inspect how numeric-like the contents of a column are."""
    total = len(series)

    missing = 0
    numeric_like = 0
    pure_numeric = 0
    decorated_numeric = 0
    non_numeric = 0

    parsed_values: list[float] = []

    for value in series:
        if _is_missing_like(value):
            missing += 1
            continue

        parsed = _numeric_parse(value)

        if parsed is None:
            non_numeric += 1
            continue

        numeric_like += 1
        parsed_values.append(parsed)

        text = str(value).strip()

        # Determine whether the value is already a clean numeric representation.
        if re.fullmatch(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)", text.replace(",", "")):
            pure_numeric += 1
        else:
            decorated_numeric += 1

    result = {
        "total_values": total,
        "missing": missing,
        "numeric_like": numeric_like,
        "pure_numeric": pure_numeric,
        "decorated_numeric": decorated_numeric,
        "non_numeric": non_numeric,
        "numeric_like_percentage": (
            round(numeric_like / total * 100, 2) if total else 0.0
        ),
    }

    if parsed_values:
        result["detected_min"] = min(parsed_values)
        result["detected_max"] = max(parsed_values)
    else:
        result["detected_min"] = None
        result["detected_max"] = None

    return result


def _categorical_variants(series: pd.Series) -> dict[str, int]:
    """Report exact textual representations without interpreting them."""
    counts: dict[str, int] = {}

    for value in series:
        if _is_missing_like(value):
            key = "<MISSING>"
        else:
            key = str(value).strip()

        counts[key] = counts.get(key, 0) + 1

    return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))


def _normalization_candidates(series: pd.Series) -> dict[str, Any]:
    """
    Identify values that LOOK like they may be formatting variants.

    This does not declare them equivalent.
    """
    variants: dict[str, list[str]] = {}

    for value in series:
        if _is_missing_like(value):
            continue

        original = str(value)
        stripped = original.strip()
        casefolded = stripped.casefold()

        if original != stripped or stripped != casefolded:
            variants.setdefault(casefolded, [])

            if original not in variants[casefolded]:
                variants[casefolded].append(original)

    return {
        key: values
        for key, values in variants.items()
        if len(values) > 1 or values[0] != values[0].strip()
    }


def _normalized_duplicate_candidates(df: pd.DataFrame) -> int:
    """
    Count possible duplicate records using conservative textual normalization.

    This is diagnostic only. No records are removed or merged.
    """
    if df.empty:
        return 0

    working = df.copy()

    for column in working.columns:
        working[column] = working[column].map(
            lambda value: (
                "<MISSING>"
                if _is_missing_like(value)
                else str(value).strip().casefold()
            )
        )

    return int(working.duplicated().sum())


def _cross_field_consistency(df: pd.DataFrame) -> dict[str, Any]:
    """
    Check arithmetic relationships that can be established safely
    from the supplied schema.
    """
    required_marks = ["Math", "Science", "English", "Total"]

    if not all(column in df.columns for column in required_marks):
        return {
            "total_vs_subject_sum": "NOT_CHECKED",
            "reason": "One or more required mark columns are missing.",
        }

    mismatches = []
    checked = 0

    for index, row in df.iterrows():
        math = _numeric_parse(row["Math"])
        science = _numeric_parse(row["Science"])
        english = _numeric_parse(row["English"])
        total = _numeric_parse(row["Total"])

        if None in (math, science, english, total):
            continue

        checked += 1

        if abs((math + science + english) - total) > 1e-9:
            mismatches.append(index)

    return {
        "total_vs_subject_sum": {
            "checked": checked,
            "mismatches": len(mismatches),
            "mismatch_indices": mismatches[:100],
        }
    }


def _schema_analysis(df: pd.DataFrame) -> dict[str, Any]:
    actual = list(df.columns)

    missing_core = [
        column for column in CORE_REQUIRED_COLUMNS if column not in actual
    ]

    missing_optional = [
        column for column in OPTIONAL_COLUMNS if column not in actual
    ]

    extra = [
        column for column in actual if column not in EXPECTED_COLUMNS
    ]

    duplicate_column_names = [
        column
        for column in pd.Index(actual)[pd.Index(actual).duplicated()]
    ]

    return {
        "actual_columns": actual,
        "expected_columns": EXPECTED_COLUMNS,
        "missing_core_columns": missing_core,
        "missing_optional_columns": missing_optional,
        "extra_columns": extra,
        "duplicate_column_names": duplicate_column_names,
        "core_schema_valid": len(missing_core) == 0,
    }


def profile_dataframe(df: pd.DataFrame) -> dict[str, Any]:
    """
    Produce a comprehensive, non-destructive diagnostic profile.

    The profiler observes the dataset. It does not clean, modify,
    delete, merge, infer eligibility, or make semantic decisions.
    """

    schema = _schema_analysis(df)

    missing_values = {}
    data_types = {}
    numeric_analysis = {}
    categorical_variants = {}
    normalization_candidates = {}

    for column in df.columns:
        series = df[column]

        missing_values[column] = int(
            sum(_is_missing_like(value) for value in series)
        )

        data_types[column] = {
            "pandas_dtype": str(series.dtype),
            "python_types": sorted(
                {
                    type(value).__name__
                    for value in series
                    if not _is_missing_like(value)
                }
            ),
        }

        numeric_analysis[column] = _numeric_analysis(series)

        categorical_variants[column] = _categorical_variants(series)

        normalization_candidates[column] = _normalization_candidates(series)

    exact_duplicates = int(df.duplicated().sum())
    normalized_duplicates = _normalized_duplicate_candidates(df)

    return {
        "rows": len(df),
        "columns": list(df.columns),

        "schema": schema,

        "missing_values": missing_values,

        "data_types": data_types,

        "numeric_analysis": numeric_analysis,

        "categorical_variants": categorical_variants,

        "normalization_candidates": normalization_candidates,

        "duplicate_analysis": {
            "exact_duplicate_rows": exact_duplicates,
            "normalized_duplicate_candidates": normalized_duplicates,
        },

        "cross_field_consistency": _cross_field_consistency(df),

        # High-level diagnostic status.
        # This is about INPUT STRUCTURE, not student eligibility.
        "input_status": (
            "REQUIRES_HUMAN_REVIEW"
            if schema["missing_core_columns"]
            or schema["duplicate_column_names"]
            else "STRUCTURALLY_PROCESSABLE"
        ),
    }