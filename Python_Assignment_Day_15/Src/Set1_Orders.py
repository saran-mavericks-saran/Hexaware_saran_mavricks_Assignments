from dataclasses import dataclass          # Lets us create clean data-holding classes with minimal code
from datetime import date                  # Used to check whether a coupon expiry date has passed
from functools import partial, reduce      # partial() pre-fills function args; reduce() combines a list into one value
from typing import Callable, Generic, TypeVar  # Type hints for callables and our generic Result wrapper


@dataclass
class Order:                               # Represents one e-commerce order
    order_id: str                          # Unique ID like "O001"
    amount: float                     # Order total before tax
    pincode: str                           # 6-digit Indian postal code stored as text to preserve leading zeros
    in_stock: bool                         # True if all items are available in inventory
    coupon_expiry: date | None             # Expiry date if a coupon was applied, or None if no coupon was used
    payment_mode: str

ALLOWED_PAYMENTS = {"UPI", "CARD", "NETBANKING"}
is_amount_positive: Callable[[Order], bool] = lambda order: order.amount > 0
is_valid_pincode: Callable[[Order], bool] = lambda order: len(order.pincode) == 6 and order.pincode.isdigit()
is_stock_available: Callable[[Order], bool] = lambda order: order.in_stock
is_coupon_not_expired: Callable[[Order], bool] = (
    lambda order: order.coupon_expiry is None or order.coupon_expiry >= date.today()
)
is_payment_allowed: Callable[[Order], bool] = lambda order: order.payment_mode in ALLOWED_PAYMENTS

def and_(*rules: Callable[[Order], bool]) -> Callable[[Order], bool]:
    # Returns a new rule that is True only if EVERY passed rule returns True
    return lambda order: all(rule(order) for rule in rules)


def or_(*rules: Callable[[Order], bool]) -> Callable[[Order], bool]:
    # Returns a new rule that is True if AT LEAST ONE passed rule returns True
    return lambda order: any(rule(order) for rule in rules)


def negate(rule: Callable[[Order], bool]) -> Callable[[Order], bool]:
    # Returns a new rule that flips True to False and False to True
    return lambda order: not rule(order)


# 10 sample orders covering valid cases and each possible failure reason
orders: list[Order] = [
    Order("O001", 1500.0, "600001", True,  date(2099, 12, 31), "UPI"),        # Valid
    Order("O002",    0.0, "600002", True,  None,               "CARD"),       # Fails: amount <= 0
    Order("O003", 3200.0, "56001",  True,  None,               "UPI"),        # Fails: 5-digit pincode
    Order("O004",  850.0, "400001", False, None,               "CARD"),       # Fails: out of stock
    Order("O005", 2400.0, "110001", True,  date(2024, 1, 1),   "UPI"),        # Fails: expired coupon
    Order("O006", 4500.0, "500001", True,  None,               "CRYPTO"),     # Fails: unsupported payment
    Order("O007", 5000.0, "600096", True,  date(2099, 6, 30),  "NETBANKING"), # Valid
    Order("O008", 1200.0, "700001", True,  None,               "CARD"),       # Valid
    Order("O009", -250.0, "682001", True,  None,               "UPI"),        # Fails: negative amount
    Order("O010", 2800.0, "380001", True,  date(2099, 1, 15),  "UPI"),        # Valid
]

# Combine all 5 rules into one reusable validator for standard checkout
standard_order_rule = and_(
    is_amount_positive,
    is_valid_pincode,
    is_stock_available,
    is_coupon_not_expired,
    is_payment_allowed,
)

# Apply the combined rule to all 10 orders using filter()
valid_orders = list(filter(standard_order_rule, orders))

# Use negate() to capture every rejected order without rewriting any rule
invalid_orders = list(filter(negate(standard_order_rule), orders))

# Use or_() to find valid orders that are either high-value (>= 3000) or paid by UPI
priority_rule = or_(lambda o: o.amount >= 3000, lambda o: o.payment_mode == "UPI")
priority_valid_orders = list(filter(and_(standard_order_rule, priority_rule), orders))

# Extract just the float amounts from each valid Order object
valid_amounts = list(map(lambda order: order.amount, valid_orders))

# Compute total payable by accumulating sums starting from 0.0
total_payable = reduce(lambda running_total, amt: running_total + amt, valid_amounts, 0.0)

# Compute highest order value by comparing pairs and keeping the larger one
highest_order_value = reduce(lambda a, b: a if a > b else b, valid_amounts) if valid_amounts else 0.0

def calculate_tax(amount: float, rate: float, cess: float = 0.0) -> float:
    # Computes tax = amount * (base_rate + cess), rounded to 2 decimal places
    return round(amount * (rate + cess), 2)


# Build three specialized state calculators from the single base function
tn_tax = partial(calculate_tax, rate=0.18)             # Tamil Nadu: 18% GST
mh_tax = partial(calculate_tax, rate=0.18, cess=0.01)  # Maharashtra: 18% GST + 1% cess
ka_tax = partial(calculate_tax, rate=0.12)             # Karnataka: 12% GST

# --- BEFORE (Anti-pattern: silent None hides why the operation failed) ---
def apply_discount_before(order: Order, percent: float):
    if order.amount > 0:
        if 0 <= percent <= 50:
            return round(order.amount * (1 - percent / 100), 2)
    return None  # Caller gets None with no explanation of what went wrong


# --- AFTER (Explicit Result wrapper + flat guard clauses) ---
T = TypeVar("T")  # Generic type variable so Result can wrap any value type


@dataclass(frozen=True)
class Result(Generic[T]):
    ok: bool                      # True if operation succeeded, False otherwise
    value: T | None = None        # Holds the success payload
    error: str | None = None      # Holds a clear error message on failure


def apply_discount_after(order: Order, percent: float) -> Result[float]:
    # Guard clause 1: fail fast on non-positive order amounts
    if order.amount <= 0:
        return Result(ok=False, error=f"Order {order.order_id} has non-positive amount: {order.amount}")

    # Guard clause 2: fail fast on out-of-range discount percentages
    if not (0 <= percent <= 50):
        return Result(ok=False, error=f"Discount {percent}% is outside allowed 0-50% range")

    discounted = round(order.amount * (1 - percent / 100), 2)
    return Result(ok=True, value=discounted)


def find_order_by_id(order_list: list[Order], order_id: str) -> Order | None:
    # Returns the first matching Order, or None if not found
    return next((order for order in order_list if order.order_id == order_id), None)

if __name__ == "__main__":
    # 1. Verify filtering (Valid orders: O001=1500, O007=5000, O008=1200, O010=2800)
    assert [o.order_id for o in valid_orders] == ["O001", "O007", "O008", "O010"]
    assert len(invalid_orders) == 6
    assert [o.order_id for o in priority_valid_orders] == ["O001", "O007", "O010"]

    # 2. Verify map() and reduce()
    assert total_payable == 10500.0
    assert highest_order_value == 5000.0

    # 3. Verify partial() state tax calculators
    assert tn_tax(1000.0) == 180.0
    assert mh_tax(1000.0) == 190.0
    assert ka_tax(1000.0) == 120.0

    # 4. Verify Before vs After None handling
    assert apply_discount_before(orders[1], 10) is None
    bad_result = apply_discount_after(orders[1], 10)
    assert not bad_result.ok and "non-positive" in (bad_result.error or "")

    good_result = apply_discount_after(orders[0], 10)
    assert good_result.ok and good_result.value == 1350.0

    # 5. Consume find_order_by_id() using the walrus operator (:=)
    for lookup_id in ("O007", "O999"):
        if (found := find_order_by_id(orders, lookup_id)) is not None:
            print(f"Found {found.order_id}: Rs.{found.amount} | TN Tax: Rs.{tn_tax(found.amount)}")
        else:
            print(f"Order {lookup_id} not found.")

    print(f"Valid orders ({len(valid_orders)}): {[o.order_id for o in valid_orders]}")
    print(f"Total Payable: Rs.{total_payable} | Highest Order: Rs.{highest_order_value}")
    print("Set 1: All assertions passed!")

