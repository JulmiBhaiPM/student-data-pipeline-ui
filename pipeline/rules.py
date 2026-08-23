from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SelectionRules:
    """
    User-editable rules for student selection.

    These are configuration values, not hard-coded eligibility logic.
    """

    minimum_total_score: float = 0.0
    active_status: str = "Active"
    debarred_status: str = "Debarred"

    def validate(self) -> None:
        if self.minimum_total_score < 0:
            raise ValueError("minimum_total_score cannot be negative")

        if not self.active_status.strip():
            raise ValueError("active_status cannot be empty")

        if not self.debarred_status.strip():
            raise ValueError("debarred_status cannot be empty")

        if self.active_status == self.debarred_status:
            raise ValueError("active_status and debarred_status must differ")