"""Set 3: Defect Reproduction & Fix + Boundary Tests + Autouse State Reset."""

from __future__ import annotations

import os
import sys

import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src import discount_calculator  # noqa: E402


@pytest.fixture(autouse=True)
def reset_discount_history() -> None:
    """Reset shared module-level state before and after every test."""
    discount_calculator.APPLIED_DISCOUNT_HISTORY.clear()
    yield
    discount_calculator.APPLIED_DISCOUNT_HISTORY.clear()


@pytest.mark.smoke
def test_coupon_and_loyalty_applied_once_not_twice() -> None:
    """
    Reproduces the reported defect:
    $100 with 10% coupon + 10% loyalty = 20% off => $80.00 (NOT $64.00).
    """
    final_price = discount_calculator.calculate_final_price(100.0, coupon_rate=0.10, loyalty_rate=0.10)
    assert final_price == 80.0
    assert discount_calculator.APPLIED_DISCOUNT_HISTORY == [pytest.approx(0.20)]


@pytest.mark.regression
@pytest.mark.parametrize(
    "coupon,loyalty,expected_price",
    [
        (0.20, 0.20, 60.0),  # Exact 40% cap
        (0.30, 0.25, 60.0),  # 55% combined -> capped at 40%
        (0.00, 0.00, 100.0), # 0% boundary
    ],
)
def test_discount_cap_boundaries(coupon: float, loyalty: float, expected_price: float) -> None:
    assert discount_calculator.calculate_final_price(100.0, coupon, loyalty) == expected_price


@pytest.mark.regression
@pytest.mark.parametrize(
    "base_price,coupon,loyalty",
    [
        (-10.0, 0.1, 0.1),
        (100.0, -0.05, 0.1),
        (100.0, 1.2, 0.1),
        (100.0, 0.1, 1.5),
    ],
)
def test_discount_invalid_inputs_raise_value_error(base_price: float, coupon: float, loyalty: float) -> None:
    with pytest.raises(ValueError):
        discount_calculator.calculate_final_price(base_price, coupon, loyalty)
