import pandas as pd

from pipeline.exporter import export_audit_records
from pipeline.pipeline import run_pipeline
from pipeline.results import (
    AUTOMATIC_SELECTION,
    FINAL_SELECTION,
    HUMAN_REVIEW,
    build_result_sets,
    evaluate_selection,
    update_human_review,
    update_student_status,
)
from pipeline.rules import SelectionRules


def _processed_students():
    return pd.DataFrame(
        {
            "Name": ["Aarav", "Riya", "Kabir"],
            "Grade": [5, 5, 6],
            "Math": [80, 40, 99],
            "Science": [70, 40, 99],
            "English": [70, 40, 99],
            "Total": [220, 120, 297],
            "Status": ["Active", "Active", "Debarred"],
        }
    )


def test_status_and_selection_are_independent_and_debarred_is_exclusive():
    evaluated = evaluate_selection(_processed_students(), SelectionRules(200))
    results = build_result_sets(evaluated)

    assert evaluated["Status"].tolist() == ["Active", "Active", "Debarred"]
    assert evaluated[AUTOMATIC_SELECTION].tolist() == [
        "Shortlisted", "Not shortlisted", "Debarred"
    ]
    assert results["shortlisted"]["Name"].tolist() == ["Aarav"]
    assert results["not_shortlisted"]["Name"].tolist() == ["Riya"]
    assert results["debarred"]["Name"].tolist() == ["Kabir"]


def test_status_transitions_recalculate_without_recleaning():
    rules = SelectionRules(200)
    evaluated = evaluate_selection(_processed_students(), rules)
    debarred, audit = update_student_status(evaluated, 0, "Debarred", rules)
    debarred = evaluate_selection(debarred, rules)
    assert audit and debarred.at[0, FINAL_SELECTION] == "Debarred"

    active, audit = update_student_status(debarred, 0, "Active", rules)
    active = evaluate_selection(active, rules)
    assert audit and active.at[0, FINAL_SELECTION] == "Shortlisted"


def test_human_removal_preserves_automatic_selection_and_is_auditable(tmp_path):
    evaluated = evaluate_selection(_processed_students(), SelectionRules(200))
    reviewed, audit = update_human_review(evaluated, 0, "Removed")
    reviewed = evaluate_selection(reviewed, SelectionRules(200))

    assert audit is not None
    assert reviewed.at[0, AUTOMATIC_SELECTION] == "Shortlisted"
    assert reviewed.at[0, HUMAN_REVIEW] == "Removed"
    assert reviewed.at[0, FINAL_SELECTION] == "Not shortlisted"
    assert 0 not in build_result_sets(reviewed)["shortlisted"].index

    exported = export_audit_records([audit], tmp_path)
    assert pd.read_csv(exported)["new_state"].tolist() == ["Removed"]


def test_pipeline_uses_cleaned_data_for_initial_selection_and_exports():
    raw = pd.DataFrame(
        {
            "Name": ["Aarav"],
            "Grade": ["Grade 5"],
            "Math": ["70 marks"],
            "Science": ["70 marks"],
            "English": ["70 marks"],
            "Total": ["210 marks"],
        }
    )
    result = run_pipeline(raw)

    processed = result["cleaned_data"]
    assert processed.at[0, "Status"] == "Active"
    assert processed.at[0, "Total"] == 210
    assert processed.at[0, AUTOMATIC_SELECTION] == "Shortlisted"
    assert result["results"]["shortlisted"].at[0, "Total"] == 210


def test_legacy_selection_label_is_not_retained_as_administrative_status():
    raw = pd.DataFrame(
        {
            "Name": ["Aarav"],
            "Status": ["Shortlisted"],
            "Grade": ["5"],
            "Math": ["70"],
            "Science": ["70"],
            "English": ["70"],
            "Total": ["210"],
        }
    )
    result = run_pipeline(raw)

    assert result["cleaned_data"].at[0, "Status"] == "Active"
    assert result["cleaned_data"].at[0, AUTOMATIC_SELECTION] == "Shortlisted"
    assert any(
        change.get("field") == "Status" for change in result["audit"]["changes"]
    )
