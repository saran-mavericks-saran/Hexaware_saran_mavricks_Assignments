"""Set 1: Loan Eligibility Rules Engine (adapted from Day 11)."""

from __future__ import annotations

from typing import Any

REQUIRED_FIELDS = (
    "id",
    "name",
    "age",
    "income",
    "employment_type",
    "existing_emi",
    "proposed_emi",
    "credit_score",
    "existing_loans",
)


def evaluate_applicant(applicant: dict[str, Any]) -> dict[str, Any]:
    """Evaluate an applicant against the 6 bank loan-eligibility rules."""
    if not isinstance(applicant, dict):
        raise TypeError("applicant must be a dictionary")

    missing = [field for field in REQUIRED_FIELDS if field not in applicant]
    if missing:
        raise ValueError(f"Missing required applicant fields: {', '.join(missing)}")

    app_id: str = applicant["id"]
    name: str = applicant["name"]
    age: int = applicant["age"]
    income: float = applicant["income"]
    employment_type: str = applicant["employment_type"]
    existing_emi: float = applicant["existing_emi"]
    proposed_emi: float = applicant["proposed_emi"]
    credit_score: int = applicant["credit_score"]
    existing_loans: int = applicant["existing_loans"]

    status: str = "REJECTED"
    reason: str = "Eligible"
    credit_band: str = "N/A"
    interest_rate: float = 0.0
    loan_product: str = "Not Eligible"

    # Rule 0 (Edge-Case Validation)
    if age <= 0 or income <= 0 or credit_score < 300 or credit_score > 850:
        return {
            "id": app_id,
            "name": name,
            "credit_band": credit_band,
            "loan_product": loan_product,
            "interest_rate": interest_rate,
            "status": "INVALID",
            "reason": "Edge case: Invalid age, income, or credit score",
        }

    # Rule 1: Age Band (21 to 60)
    if age < 21 or age > 60:
        reason = "Age outside 21-60 band"
    else:
        # Rule 2 & Rule 4: Employment Type & Income-to-EMI Ratio
        emi_ratio = (existing_emi + proposed_emi) / income
        if employment_type == "Salaried":
            if emi_ratio > 0.50:
                reason = "EMI ratio exceeds 50% limit (Salaried)"
        elif employment_type == "Self-Employed":
            if emi_ratio > 0.40:
                reason = "EMI ratio exceeds 40% limit (Self-Employed)"
        else:
            reason = "Unsupported employment type"

    # Rule 3: Credit-Score Band
    if reason == "Eligible":
        if credit_score >= 750:
            credit_band = "Excellent"
        elif credit_score >= 680:
            credit_band = "Good"
        elif credit_score >= 600:
            credit_band = "Fair"
        else:
            credit_band = "Poor"
            reason = "Credit score below 600"

    # Rule 5: Existing-Loan Limit (Max 3 active loans)
    if reason == "Eligible" and existing_loans > 3:
        reason = "Exceeds maximum 3 existing loans"

    # Rule 6: Product mapping & Final Decision
    if reason == "Eligible":
        match credit_band:
            case "Excellent":
                interest_rate = 8.5
                loan_product = "Prime Personal Loan"
            case "Good":
                interest_rate = 10.5
                loan_product = "Standard Personal Loan"
            case "Fair":
                interest_rate = 13.5
                loan_product = "Starter Secured Loan"
            case _:
                interest_rate = 0.0
                loan_product = "Not Eligible"
                reason = "Unmapped credit band"

    if reason == "Eligible":
        status = "APPROVED"

    return {
        "id": app_id,
        "name": name,
        "credit_band": credit_band,
        "loan_product": loan_product,
        "interest_rate": interest_rate,
        "status": status,
        "reason": reason,
    }
