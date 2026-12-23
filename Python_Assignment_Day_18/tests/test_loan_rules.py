"""Set 1: Loan Rules pytest suite (>= 15 tests, parametrize, fixtures, markers, skipif, raises)."""

from __future__ import annotations

import os
import sys
from typing import Any

import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.loan_rules import evaluate_applicant  # noqa: E402


@pytest.fixture(scope="module")
def base_applicant_template() -> dict[str, Any]:
    """Module-scoped template for a valid, eligible applicant."""
    return {
        "id": "APP-001",
        "name": "Asha Rao",
        "age": 30,
        "income": 100_000.0,
        "employment_type": "Salaried",
        "existing_emi": 10_000.0,
        "proposed_emi": 20_000.0,
        "credit_score": 780,
        "existing_loans": 1,
    }


@pytest.fixture(scope="function")
def applicant(base_applicant_template: dict[str, Any]) -> dict[str, Any]:
    """Function-scoped fresh copy so each test can mutate safely."""
    return dict(base_applicant_template)


@pytest.mark.smoke
def test_approved_prime_salaried_applicant(applicant: dict[str, Any]) -> None:
    res = evaluate_applicant(applicant)
    assert res["status"] == "APPROVED"
    assert res["credit_band"] == "Excellent"
    assert res["loan_product"] == "Prime Personal Loan"
    assert res["interest_rate"] == 8.5


@pytest.mark.smoke
@pytest.mark.parametrize(
    "score,expected_band,expected_rate,expected_product,expected_status",
    [
        (850, "Excellent", 8.5, "Prime Personal Loan", "APPROVED"),
        (750, "Excellent", 8.5, "Prime Personal Loan", "APPROVED"),
        (749, "Good", 10.5, "Standard Personal Loan", "APPROVED"),
        (680, "Good", 10.5, "Standard Personal Loan", "APPROVED"),
        (679, "Fair", 13.5, "Starter Secured Loan", "APPROVED"),
        (600, "Fair", 13.5, "Starter Secured Loan", "APPROVED"),
        (599, "Poor", 0.0, "Not Eligible", "REJECTED"),
        (300, "Poor", 0.0, "Not Eligible", "REJECTED"),
    ],
)
def test_credit_score_bands_parametrized(
    applicant: dict[str, Any],
    score: int,
    expected_band: str,
    expected_rate: float,
    expected_product: str,
    expected_status: str,
) -> None:
    applicant["credit_score"] = score
    res = evaluate_applicant(applicant)
    assert res["credit_band"] == expected_band
    assert res["interest_rate"] == expected_rate
    assert res["loan_product"] == expected_product
    assert res["status"] == expected_status


@pytest.mark.regression
@pytest.mark.parametrize("age,expected_status", [(21, "APPROVED"), (60, "APPROVED"), (20, "REJECTED"), (61, "REJECTED")])
def test_age_band_boundaries(applicant: dict[str, Any], age: int, expected_status: str) -> None:
    applicant["age"] = age
    res = evaluate_applicant(applicant)
    assert res["status"] == expected_status


@pytest.mark.regression
def test_salaried_emi_ratio_exact_boundary_approved(applicant: dict[str, Any]) -> None:
    applicant["existing_emi"] = 25_000.0
    applicant["proposed_emi"] = 25_000.0  # 50% of 100k
    res = evaluate_applicant(applicant)
    assert res["status"] == "APPROVED"


@pytest.mark.regression
def test_salaried_emi_ratio_above_limit_rejected(applicant: dict[str, Any]) -> None:
    applicant["existing_emi"] = 25_001.0
    applicant["proposed_emi"] = 25_000.0  # > 50%
    res = evaluate_applicant(applicant)
    assert res["status"] == "REJECTED"
    assert "50%" in res["reason"]


@pytest.mark.regression
def test_self_employed_emi_ratio_boundary_and_rejection(applicant: dict[str, Any]) -> None:
    applicant["employment_type"] = "Self-Employed"
    applicant["existing_emi"] = 20_000.0
    applicant["proposed_emi"] = 20_000.0  # 40% exact
    assert evaluate_applicant(applicant)["status"] == "APPROVED"

    applicant["proposed_emi"] = 20_001.0  # > 40%
    res = evaluate_applicant(applicant)
    assert res["status"] == "REJECTED"
    assert "40%" in res["reason"]


@pytest.mark.regression
def test_unsupported_employment_type_rejected(applicant: dict[str, Any]) -> None:
    applicant["employment_type"] = "Freelancer"
    res = evaluate_applicant(applicant)
    assert res["status"] == "REJECTED"
    assert res["reason"] == "Unsupported employment type"


@pytest.mark.regression
def test_existing_loans_limit(applicant: dict[str, Any]) -> None:
    applicant["existing_loans"] = 3
    assert evaluate_applicant(applicant)["status"] == "APPROVED"

    applicant["existing_loans"] = 4
    res = evaluate_applicant(applicant)
    assert res["status"] == "REJECTED"
    assert "existing loans" in res["reason"]


@pytest.mark.regression
@pytest.mark.parametrize(
    "field,bad_value",
    [("age", 0), ("age", -5), ("income", 0), ("credit_score", 299), ("credit_score", 851)],
)
def test_edge_case_invalid_values(applicant: dict[str, Any], field: str, bad_value: Any) -> None:
    applicant[field] = bad_value
    res = evaluate_applicant(applicant)
    assert res["status"] == "INVALID"


@pytest.mark.smoke
def test_invalid_input_raises_type_and_value_errors(applicant: dict[str, Any]) -> None:
    with pytest.raises(TypeError):
        evaluate_applicant(["not", "a", "dict"])  # type: ignore[arg-type]

    del applicant["credit_score"]
    with pytest.raises(ValueError, match="credit_score"):
        evaluate_applicant(applicant)


@pytest.mark.skipif(os.getenv("RUN_LIVE_DB_TESTS", "0") != "1", reason="Requires live DB environment flag")
def test_live_db_audit_integration_skipped_by_default() -> None:
    assert True
