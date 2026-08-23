import pandas as pd
import pytest

from pipeline.exporter import export_result_sets


def _results():
    df = pd.DataFrame(
        {
            "Name": ["Aarav", "Riya", "Kabir"],
            "Status": [
                "Shortlisted",
                "Debarred",
                "Not Shortlisted",
            ],
        }
    )

    return {
        "shortlisted": df.iloc[[0]].copy(),
        "debarred": df.iloc[[1]].copy(),
        "not_shortlisted": df.iloc[[2]].copy(),
        "all_processed": df.copy(),
    }


def test_export_result_sets_creates_all_csv_files(tmp_path):
    exported = export_result_sets(_results(), tmp_path)

    assert len(exported) == 4

    for path in exported.values():
        assert path.exists()
        assert path.suffix == ".csv"


def test_exported_csv_preserves_data(tmp_path):
    export_result_sets(_results(), tmp_path)

    shortlisted = pd.read_csv(
        tmp_path / "shortlisted_students.csv"
    )

    assert shortlisted["Name"].tolist() == ["Aarav"]
    assert shortlisted["Status"].tolist() == ["Shortlisted"]


def test_exporter_rejects_missing_result_set(tmp_path):
    results = _results()
    del results["debarred"]

    with pytest.raises(ValueError, match="Missing result sets"):
        export_result_sets(results, tmp_path)


def test_exporter_rejects_non_dataframe_result(tmp_path):
    results = _results()
    results["shortlisted"] = ["Aarav"]

    with pytest.raises(TypeError):
        export_result_sets(results, tmp_path)