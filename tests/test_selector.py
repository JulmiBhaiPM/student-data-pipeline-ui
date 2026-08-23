import pandas as pd
import pytest

from pipeline.rules import SelectionRules
from pipeline.selector import select_students


def test_selects_active_students_above_threshold():
    df = pd.DataFrame(
        {
            "Name": ["Aarav", "Riya", "Kabir"],
            "Total": [240, 180, 260],
            "Status": ["Active", "Active", "Debarred"],
        }
    )

    rules = SelectionRules(minimum_total_score=200)

    result = select_students(df, rules)

    assert result["Name"].tolist() == ["Aarav"]


def test_debarred_student_is_excluded():
    df = pd.DataFrame(
        {
            "Name": ["Aarav", "Riya"],
            "Total": [250, 280],
            "Status": ["Active", "Debarred"],
        }
    )

    rules = SelectionRules(minimum_total_score=200)

    result = select_students(df, rules)

    assert result["Name"].tolist() == ["Aarav"]


def test_threshold_is_editable():
    df = pd.DataFrame(
        {
            "Name": ["Aarav", "Riya"],
            "Total": [200, 250],
            "Status": ["Active", "Active"],
        }
    )

    rules = SelectionRules(minimum_total_score=240)

    result = select_students(df, rules)

    assert result["Name"].tolist() == ["Riya"]


def test_missing_required_column_fails_clearly():
    df = pd.DataFrame(
        {
            "Name": ["Aarav"],
            "Total": [250],
        }
    )

    rules = SelectionRules(minimum_total_score=200)

    with pytest.raises(ValueError, match="Selection requires columns"):
        select_students(df, rules)


def test_invalid_rules_are_rejected():
    rules = SelectionRules(
        minimum_total_score=-1,
        active_status="Active",
        debarred_status="Debarred",
    )

    with pytest.raises(ValueError):
        rules.validate()