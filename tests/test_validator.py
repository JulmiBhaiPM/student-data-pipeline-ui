import pandas as pd

from pipeline.profiler import profile_dataframe
from pipeline.cleaner import clean_dataframe
from pipeline.validator import validate_pipeline_result


def _valid_dataframe():
    return pd.DataFrame(
        {
            "Name": ["Aarav", "Riya"],
            "Gender": ["M", "F"],
            "Grade": ["5", "5"],
            "Math": ["50", "60"],
            "Science": ["60", "70"],
            "English": ["70", "80"],
            "Total": ["180", "210"],
        }
    )


def _build_pipeline_parts(df):
    before_profile = profile_dataframe(df)
    cleaned_df, audit = clean_dataframe(df)
    after_profile = profile_dataframe(cleaned_df)

    return cleaned_df, before_profile, after_profile, audit


def test_validation_accepts_valid_pipeline_result():
    df = _valid_dataframe()

    cleaned_df, before_profile, after_profile, audit = _build_pipeline_parts(df)

    validation = validate_pipeline_result(
        df,
        cleaned_df,
        before_profile,
        after_profile,
        audit,
    )

    assert validation["valid"] is True
    assert validation["status"] == "VALID"


def test_validation_detects_row_loss():
    df = _valid_dataframe()

    cleaned_df, before_profile, after_profile, audit = _build_pipeline_parts(df)

    cleaned_df = cleaned_df.iloc[:1].copy()

    validation = validate_pipeline_result(
        df,
        cleaned_df,
        before_profile,
        after_profile,
        audit,
    )

    assert validation["valid"] is False
    assert validation["status"] == "REQUIRES_REVIEW"
    assert validation["processing_checks"]["row_count_preserved"] is False


def test_validation_detects_column_change():
    df = _valid_dataframe()

    cleaned_df, before_profile, after_profile, audit = _build_pipeline_parts(df)

    cleaned_df = cleaned_df.drop(columns=["Gender"])

    validation = validate_pipeline_result(
        df,
        cleaned_df,
        before_profile,
        after_profile,
        audit,
    )

    assert validation["valid"] is False
    assert validation["processing_checks"]["columns_preserved"] is False