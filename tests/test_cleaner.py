import pandas as pd

from pipeline.cleaner import clean_dataframe


def test_cleaner_trims_whitespace_and_standardizes_missing_values():
    df = pd.DataFrame(
        {
            "Name": [" Aarav ", "Riya"],
            "Math": ["50", "N/A"],
        }
    )

    cleaned, audit = clean_dataframe(df)

    assert cleaned.loc[0, "Name"] == "Aarav"
    assert pd.isna(cleaned.loc[1, "Math"])

    assert audit["rows_before"] == 2
    assert audit["rows_after"] == 2
    assert audit["change_count"] >= 2


def test_cleaner_converts_unambiguous_numeric_columns():
    df = pd.DataFrame(
        {
            "Math": ["50", "60", "75"],
            "Science": ["70", "80", "90"],
        }
    )

    cleaned, audit = clean_dataframe(df)

    assert pd.api.types.is_numeric_dtype(cleaned["Math"])
    assert pd.api.types.is_numeric_dtype(cleaned["Science"])

    assert cleaned["Math"].tolist() == [50, 60, 75]
    assert cleaned["Science"].tolist() == [70, 80, 90]

    assert audit["rows_before"] == 3
    assert audit["rows_after"] == 3


def test_cleaner_normalizes_explicit_grade_and_mark_formats():
    df = pd.DataFrame(
        {
            "Grade": ["5", "Grade 5", "6"],
            "Math": ["50 marks", "60 marks", "70 marks"],
        }
    )

    cleaned, audit = clean_dataframe(df)

    # Grade labels and marks are explicit formats in the student-data schema.
    assert cleaned["Grade"].tolist() == [5, 5, 6]
    assert cleaned["Math"].tolist() == [50, 60, 70]
    assert {change["action"] for change in audit["changes"]} >= {
        "normalized_grade_label",
        "normalized_decorated_mark",
    }


def test_cleaner_flags_ambiguous_gender_codes_without_guessing():
    cleaned, audit = clean_dataframe(
        pd.DataFrame({"Gender": ["m", "Female", "0", "1"]})
    )

    assert cleaned["Gender"].tolist() == ["Male", "Female", "0", "1"]
    gender_review = next(
        item for item in audit["review_items"]
        if item["type"] == "ambiguous_gender_encoding"
    )
    assert gender_review["count"] == 2


def test_cleaner_flags_duplicates_without_deleting_them():
    df = pd.DataFrame(
        {
            "Name": ["Aarav", "Riya", "Aarav"],
            "Math": ["50", "60", "50"],
        }
    )

    cleaned, audit = clean_dataframe(df)

    assert len(cleaned) == 3
    assert audit["rows_before"] == 3
    assert audit["rows_after"] == 3

    duplicate_reviews = [
        item
        for item in audit["review_items"]
        if item["type"] == "duplicate_rows"
    ]

    assert len(duplicate_reviews) == 1
    assert duplicate_reviews[0]["count"] == 1


def test_cleaner_does_not_modify_original_dataframe():
    df = pd.DataFrame(
        {
            "Name": [" Aarav "],
            "Math": ["50"],
        }
    )

    original_copy = df.copy(deep=True)

    clean_dataframe(df)

    pd.testing.assert_frame_equal(df, original_copy)


def test_cleaner_handles_generic_columns():
    """
    The cleaner must not depend on student-specific column names.
    """

    df = pd.DataFrame(
        {
            "Product": [" Keyboard ", "Mouse"],
            "Quantity": ["10", "20"],
            "Status": [" active ", "N/A"],
        }
    )

    cleaned, audit = clean_dataframe(df)

    assert cleaned.loc[0, "Product"] == "Keyboard"
    assert cleaned.loc[0, "Status"] == "active"
    assert pd.isna(cleaned.loc[1, "Status"])

    assert pd.api.types.is_numeric_dtype(cleaned["Quantity"])
    assert cleaned["Quantity"].tolist() == [10, 20]

    assert audit["rows_before"] == 2
    assert audit["rows_after"] == 2
