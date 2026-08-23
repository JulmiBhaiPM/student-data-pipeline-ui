import pytest

from pipeline.rules import SelectionRules


def test_default_rules():
    rules = SelectionRules()

    assert rules.minimum_total_score == 0.0
    assert rules.active_status == "Active"
    assert rules.debarred_status == "Debarred"
    rules.validate()


def test_minimum_total_score_is_editable():
    rules = SelectionRules(minimum_total_score=200)

    assert rules.minimum_total_score == 200
    rules.validate()


def test_negative_threshold_is_rejected():
    rules = SelectionRules(minimum_total_score=-1)

    with pytest.raises(ValueError, match="cannot be negative"):
        rules.validate()


def test_empty_active_status_is_rejected():
    rules = SelectionRules(active_status="")

    with pytest.raises(ValueError, match="active_status cannot be empty"):
        rules.validate()


def test_empty_debarred_status_is_rejected():
    rules = SelectionRules(debarred_status="")

    with pytest.raises(ValueError, match="debarred_status cannot be empty"):
        rules.validate()


def test_active_and_debarred_status_must_differ():
    rules = SelectionRules(
        active_status="Active",
        debarred_status="Active",
    )

    with pytest.raises(ValueError, match="must differ"):
        rules.validate()