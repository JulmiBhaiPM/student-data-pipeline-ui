import pandas as pd
import pytest

from pipeline.results import build_result_sets


def _student_data():
    return pd.DataFrame(
        {
            "Name": ["Aarav", "Riya", "Kabir", "Meera"],
            "Total": [250, 180, 270, 290],
            "Status": ["Active", "Active", "Debarred", "Debarred"],
        }
    )


def test_build_result_sets():
    df = _student_data()

    shortlisted = df.loc[
        (df["Total"] >= 200) & (df["Status"] == "Active")
    ].copy()

    results = build_result_sets(df, shortlisted)

    assert set(results.keys()) == {
        "shortlisted",
        "debarred",
        "not_shortlisted",
        "all_processed",
    }

    assert results["shortlisted"]["Name"].tolist() == ["Aarav"]
    assert results["debarred"]["Name"].tolist() == ["Kabir", "Meera"]
    assert results["not_shortlisted"]["Name"].tolist() == ["Riya"]
    assert len(results["all_processed"]) == 4


def test_result_sets_preserve_original_data():
    df = _student_data()

    shortlisted = df.iloc[[0]].copy()

    results = build_result_sets(df, shortlisted)

    pd.testing.assert_frame_equal(results["all_processed"], df)


def test_result_generation_requires_status():
    df = pd.DataFrame(
        {
            "Name": ["Aarav"],
            "Total": [250],
        }
    )

    with pytest.raises(ValueError, match="Status"):
        build_result_sets(df, df)


def test_result_generation_rejects_invalid_input():
    with pytest.raises(TypeError):
        build_result_sets([], pd.DataFrame())