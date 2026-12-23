"""Set 3: Discount Calculator (defect reproduction & fix + shared state reset)."""

from __future__ import annotations

# Shared module-level audit log to demonstrate autouse fixture state reset
APPLIED_DISCOUNT_HISTORY: list[float] = []
MAX_DISCOUNT_CAP = 0.40  # Maximum 40% combined discount


def calculate_final_price(
    base_price: float,
    coupon_rate: float = 0.0,
    loyalty_rate: float = 0.0,
) -> float:
    """
    Calculate final price after applying coupon and loyalty discounts once,
    capped at MAX_DISCOUNT_CAP (40%).

    Note: A previous defect applied the combined discount twice:
      buggy: price = base_price * (1 - total_rate); price = price * (1 - total_rate)
    Fixed: apply the capped combined rate exactly once.
    """
    if base_price < 0:
        raise ValueError("base_price cannot be negative")
    if not (0.0 <= coupon_rate <= 1.0):
        raise ValueError("coupon_rate must be between 0.0 and 1.0")
    if not (0.0 <= loyalty_rate <= 1.0):
        raise ValueError("loyalty_rate must be between 0.0 and 1.0")

    effective_rate = min(coupon_rate + loyalty_rate, MAX_DISCOUNT_CAP)
    final_price = round(base_price * (1.0 - effective_rate), 2)
    APPLIED_DISCOUNT_HISTORY.append(effective_rate)
    return final_price
