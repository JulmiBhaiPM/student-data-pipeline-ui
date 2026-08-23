import pandas as pd

from pipeline.pipeline import run_pipeline


def test_pipeline_returns_result_sets_for_valid_input():
    df = pd.DataFrame(
        {
            "Name": ["Aarav", "Riya"],
            "Status": ["Active", "Active"],
            "Grade": ["A", "B"],
            "Math": ["90", "80"],
            "Science": ["85", "75"],
            "English": ["88", "70"],
            "Total": [263, 225],
        }
    )

    result = run_pipeline(df)

    assert result["status"] == "READY_FOR_NEXT_STAGE"
    assert "results" in result

    assert set(result["results"].keys()) == {
        "shortlisted",
        "debarred",
        "not_shortlisted",
        "all_processed",
    }


def test_pipeline_preserves_all_processed_rows():
    df = pd.DataFrame(
        {
            "Name": ["Aarav", "Riya", "Kabir"],
            "Status": ["Active", "Active", "Debarred"],
            "Grade": ["A", "B", "C"],
            "Math": ["90", "80", "70"],
            "Science": ["85", "75", "65"],
            "English": ["88", "70", "60"],
            "Total": [263, 225, 195],
        }
    )

    result = run_pipeline(df)

    assert len(result["results"]["all_processed"]) == 3