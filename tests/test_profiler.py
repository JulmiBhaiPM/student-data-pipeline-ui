import pandas as pd

from pipeline.profiler import profile_dataframe


def test_profile_dataframe():
    df = pd.DataFrame(
        {
            "Name": ["Aarav", "Riya", "Kabir"],
            "Gender": ["M", "F", "M"],
            "Grade": ["Grade 5", "5", "Grade 5"],
            "Math": ["50", "60", "75"],
            "Science": ["60", "70", "80"],
            "English": ["70", "80", "90"],
            "Total": ["180", "210", "245"],
        }
    )

    profile = profile_dataframe(df)

    assert isinstance(profile, dict)

    # Basic dataset information
    assert profile["rows"] == 3
    assert len(profile["columns"]) == 7
    assert profile["columns"] == [
        "Name",
        "Gender",
        "Grade",
        "Math",
        "Science",
        "English",
        "Total",
    ]

    # Profiler sections actually provided by the implementation
    expected_sections = {
        "rows",
        "columns",
        "schema",
        "missing_values",
        "data_types",
        "numeric_analysis",
        "categorical_variants",
        "normalization_candidates",
        "duplicate_analysis",
        "cross_field_consistency",
        "input_status",
    }

    assert expected_sections.issubset(profile.keys())

    # All required columns are present
    assert profile["schema"]["core_schema_valid"] is True
    assert profile["schema"]["missing_core_columns"] == []
    assert profile["schema"]["missing_optional_columns"] == []

    # No missing values in this dataset
    assert all(value == 0 for value in profile["missing_values"].values())

    # Numeric-looking string data is detected correctly
    assert profile["numeric_analysis"]["Math"]["numeric_like"] == 3
    assert profile["numeric_analysis"]["Math"]["pure_numeric"] == 3

    # The input is structurally usable
    assert profile["input_status"] == "STRUCTURALLY_PROCESSABLE"


def test_profiler_handles_string_numbers():
    df = pd.DataFrame(
        {
            "Math": ["50", "60", "N/A", "75"],
            "Science": ["70", "80", "90", "unknown"],
        }
    )

    profile = profile_dataframe(df)

    assert isinstance(profile, dict)
    assert profile["rows"] == 4
    assert len(profile["columns"]) == 2

    # The profiler should inspect string-formatted numeric data.
    assert profile["numeric_analysis"]["Math"]["numeric_like"] == 3
    assert profile["numeric_analysis"]["Math"]["missing"] == 1

    assert profile["numeric_analysis"]["Science"]["numeric_like"] == 3
    assert profile["numeric_analysis"]["Science"]["non_numeric"] == 1


def test_profiler_detects_duplicate_rows():
    df = pd.DataFrame(
        {
            "Name": ["Aarav", "Riya", "Aarav"],
            "Math": ["50", "60", "50"],
        }
    )

    profile = profile_dataframe(df)

    assert isinstance(profile, dict)

    duplicate_analysis = profile["duplicate_analysis"]

    assert duplicate_analysis["exact_duplicate_rows"] == 1
    assert duplicate_analysis["normalized_duplicate_candidates"] == 1


def test_profiler_flags_missing_core_columns():
    df = pd.DataFrame(
        {
            "Name": ["Aarav", "Riya"],
            "Math": ["50", "60"],
            "Science": ["70", "80"],
        }
    )

    profile = profile_dataframe(df)

    assert profile["schema"]["core_schema_valid"] is False

    assert "Grade" in profile["schema"]["missing_core_columns"]
    assert "English" in profile["schema"]["missing_core_columns"]
    assert "Total" in profile["schema"]["missing_core_columns"]

    assert profile["input_status"] == "REQUIRES_HUMAN_REVIEW"


def test_profiler_checks_total_consistency():
    df = pd.DataFrame(
        {
            "Name": ["Aarav", "Riya"],
            "Grade": ["5", "5"],
            "Math": ["50", "60"],
            "Science": ["60", "70"],
            "English": ["70", "80"],
            "Total": ["180", "200"],
        }
    )

    profile = profile_dataframe(df)

    consistency = profile["cross_field_consistency"]["total_vs_subject_sum"]

    assert consistency["checked"] == 2
    assert consistency["mismatches"] == 1