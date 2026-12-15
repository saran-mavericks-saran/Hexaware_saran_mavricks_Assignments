from dataclasses import dataclass
from functools import reduce
from typing import Callable


class DiscountRule:
    def __init__(self, name: str, mode: str, value: float) -> None:
        # Validate mode early so invalid rules fail immediately upon creation
        if mode not in {"percent", "flat"}:
            raise ValueError("mode must be 'percent' or 'flat'")
        self.name = name    # Display name, e.g., "Early Bird"
        self.mode = mode    # Either "percent" or "flat"
        self.value = value  # Percentage (e.g., 10.0) or flat amount (e.g., 2000.0)

    def __call__(self, fee: float) -> float:
        # Makes the object callable like a function
        if self.mode == "percent":
            discounted = fee * (1 - self.value / 100)
        else:
            discounted = fee - self.value
        # Never allow a fee to drop below zero
        return round(max(0.0, discounted), 2)


# Configure three school discount rules
early_bird = DiscountRule("Early Bird", mode="percent", value=10.0)    # 10% off
sibling = DiscountRule("Sibling", mode="flat", value=2000.0)           # Rs. 2,000 flat off
scholarship = DiscountRule("Scholarship", mode="percent", value=25.0)  # 25% off

def apply_discount_chain(base_fee: float, rules: list[DiscountRule]) -> tuple[float, list[str]]:
    trace: list[str] = []  # Keeps a log proving the exact order of execution

    def step(current_fee: float, rule: DiscountRule) -> float:
        new_fee = rule(current_fee)  # Calls DiscountRule.__call__
        trace.append(f"{rule.name}: {current_fee:.2f} -> {new_fee:.2f}")
        return new_fee

    # reduce() feeds the output of each rule as the input to the next rule
    final_fee = reduce(step, rules, base_fee)
    return final_fee, trace

# --- ORIGINAL PROCEDURAL VERSION (Explicit loop + nested if statements) ---
def compute_net_fees_procedural(students: list[dict], discount_pct: float) -> list[tuple[str, float]]:
    results: list[tuple[str, float]] = []
    for student in students:
        if student["eligible"]:
            if student["base_fee"] > 0:
                net_fee = round(student["base_fee"] * (1 - discount_pct / 100), 2)
                results.append((student["name"], net_fee))
    return results


# --- REFACTORED FUNCTIONAL VERSION (Lambda + list comprehension) ---
def compute_net_fees_functional(students: list[dict], discount_pct: float) -> list[tuple[str, float]]:
    apply_pct = lambda fee: round(fee * (1 - discount_pct / 100), 2)
    return [
        (student["name"], apply_pct(student["base_fee"]))
        for student in students
        if student["eligible"] and student["base_fee"] > 0
    ]

@dataclass
class FeeAccount:
    student_name: str
    fee: float


class CurrencyFormatter:
    def __init__(self, symbol: str) -> None:
        self.symbol = symbol  # Stored on the instance

    def format_amount(self, amount: float) -> str:
        # Bound method: remembers self.symbol when passed as formatter.format_amount
        return f"{self.symbol}{amount:,.2f}"


class FeeRanker:
    def __init__(self, descending: bool = True) -> None:
        self.factor = -1 if descending else 1

    def sort_key(self, account: FeeAccount) -> float:
        # Bound method used as the key= callable inside sorted()
        return self.factor * account.fee


# 1. Constructor reference (FeeAccount) passed directly to map()
names = ["Aarav", "Diya", "Kabir"]
fees = [45000.0, 32000.0, 50000.0]
accounts = list(map(FeeAccount, names, fees))  # Calls FeeAccount(name, fee) for each pair

# 2. Bound method passed directly to map()
inr_formatter = CurrencyFormatter("Rs.")
formatted_fees = list(map(inr_formatter.format_amount, fees))

# 3. Bound method passed directly to sorted()
highest_first = FeeRanker(descending=True)
sorted_accounts = sorted(accounts, key=highest_first.sort_key)

# 4. Dictionary dispatch table mapping discount codes to callable objects
DISCOUNT_DISPATCH: dict[str, Callable[[float], float]] = {
    "EARLY": early_bird,       # DiscountRule callable instance
    "SIBLING": sibling,        # DiscountRule callable instance
    "SCHOLAR": scholarship,    # DiscountRule callable instance
    "NONE": lambda fee: fee,   # Identity lambda fallback
}

def build_buggy_discounts(rates: list[int]) -> list[Callable[[float], float]]:
    funcs = []
    for rate in rates:
        # BUG: 'rate' is looked up later when the lambda runs, so all lambdas see the last value (15)
        funcs.append(lambda fee: round(fee * (1 - rate / 100), 2))
    return funcs


def build_fixed_discounts(rates: list[int]) -> list[Callable[[float], float]]:
    funcs = []
    for rate in rates:
        # FIX: default argument r=rate snapshots the value of 'rate' during each loop iteration
        funcs.append(lambda fee, r=rate: round(fee * (1 - r / 100), 2))
    return funcs


if __name__ == "__main__":
    # Test Task 1 & 2: Verify chaining and order sensitivity on Rs. 50,000
    # Order A: 50000 -> (-10%) 45000 -> (-2000) 43000 -> (-25%) 32250.0
    fee_a, trace_a = apply_discount_chain(50000.0, [early_bird, sibling, scholarship])
    assert fee_a == 32250.0

    # Order B: 50000 -> (-2000) 48000 -> (-10%) 43200 -> (-25%) 32400.0
    fee_b, trace_b = apply_discount_chain(50000.0, [sibling, early_bird, scholarship])
    assert fee_b == 32400.0
    assert fee_a != fee_b  # Proves discount order changes the final fee

    # Test Task 3: Procedural and functional outputs match exactly
    sample_students = [
        {"name": "Aarav", "base_fee": 40000.0, "eligible": True},
        {"name": "Meera", "base_fee": 35000.0, "eligible": False},
        {"name": "Rohan", "base_fee": 0.0,     "eligible": True},
        {"name": "Ananya", "base_fee": 50000.0, "eligible": True},
    ]
    proc_out = compute_net_fees_procedural(sample_students, 10.0)
    func_out = compute_net_fees_functional(sample_students, 10.0)
    assert proc_out == func_out == [("Aarav", 36000.0), ("Ananya", 45000.0)]

    # Test Task 4: Constructor, bound methods, and dispatch table
    assert [a.student_name for a in accounts] == ["Aarav", "Diya", "Kabir"]
    assert formatted_fees == ["Rs.45,000.00", "Rs.32,000.00", "Rs.50,000.00"]
    assert [a.student_name for a in sorted_accounts] == ["Kabir", "Aarav", "Diya"]
    assert DISCOUNT_DISPATCH["SCHOLAR"](40000.0) == 30000.0

    # Test Task 5: Late-binding bug vs fix
    buggy = build_buggy_discounts([5, 10, 15])
    fixed = build_fixed_discounts([5, 10, 15])
    assert [fn(1000.0) for fn in buggy] == [850.0, 850.0, 850.0]  # All stuck at 15%
    assert [fn(1000.0) for fn in fixed] == [950.0, 900.0, 850.0]  # Correctly 5%, 10%, 15%

    print("Order A trace:", " | ".join(trace_a))
    print("Order B trace:", " | ".join(trace_b))
    print("Set 2: All assertions passed!")


