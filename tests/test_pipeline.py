import pandas as pd
import pytest

from pipeline.pipeline import run_pipeline


def _valid_student_dataframe():
    return pd.DataFrame(
        {
            "Name": ["Aarav", "Riya", "Kabir"],
            "Gender": ["M", "F", "M"],
            "Grade": ["5", "5", "6"],
            "Math": ["50", "60", "75"],
            "Science": ["60", "70", "80"],
            "English": ["70", "80", "90"],
            "Total": ["180", "210", "245"],
        }
    )


def test_run_pipeline_returns_expected_sections():
    result = run_pipeline(_valid_student_dataframe())

    assert isinstance(result, dict)
    assert {
        "status",
        "before_profile",
        "cleaned_data",
        "audit",
        "after_profile",
        "validation",
    }.issubset(result.keys())


def test_run_pipeline_preserves_row_count():
    df = _valid_student_dataframe()

    result = run_pipeline(df)

    assert result["validation"]["rows_before"] == 3
    assert result["validation"]["rows_after"] == 3
    assert result["validation"]["row_count_preserved"] is True


def test_run_pipeline_produces_processable_result_for_valid_input():
    result = run_pipeline(_valid_student_dataframe())

    assert result["status"] == "READY_FOR_NEXT_STAGE"
    assert result["validation"]["structure_valid_after_cleaning"] is True


def test_run_pipeline_rejects_non_dataframe_input():
    with pytest.raises(TypeError):
        run_pipeline(["not", "a", "dataframe"])
def test_run_pipeline_handles_real_student_dataset():
    df = pd.read_csv(
        "data/raw/RM_Student_Selection_Dataset - Sheet1.csv"
    )

    result = run_pipeline(df)

    assert result["validation"]["rows_before"] == 3000
    assert result["validation"]["rows_after"] == 3000
    assert result["validation"]["row_count_preserved"] is True

    assert result["before_profile"]["schema"]["core_schema_valid"] is True
    assert result["after_profile"]["schema"]["core_schema_valid"] is True

    assert result["after_profile"]["cross_field_consistency"][
        "total_vs_subject_sum"
    ]["mismatches"] == 0