from abc import ABC, abstractmethod
from enum import Enum
import re


# Task 1: PolicyStatus Enum
class PolicyStatus(Enum):
    DRAFT = "Draft"
    ACTIVE = "Active"
    LAPSED = "Lapsed"
    CANCELLED = "Cancelled"


# Task 2: Abstract Base Class with @property validation
class Policy(ABC):
    def __init__(
        self,
        policy_number: str,
        holder_name: str,
        base_amount: float,
        status: PolicyStatus = PolicyStatus.ACTIVE,
    ):
        self.policy_number = policy_number  # Invokes validated setter
        self.holder_name = holder_name
        self.base_amount = base_amount
        self.status = status

    @property
    def policy_number(self) -> str:
        return self._policy_number

    @policy_number.setter
    def policy_number(self, value: str) -> None:
        if not isinstance(value, str) or not re.match(r"^POL-\d{4}$", value):
            raise ValueError(
                f"Invalid policy number '{value}'. Must match format 'POL-XXXX' (4 digits)."
            )
        self._policy_number = value

    @abstractmethod
    def calculate_premium(self) -> float:
        pass

    def summary(self) -> str:
        return (
            f"[{self.policy_number}] {self.__class__.__name__:<12} | "
            f"Holder: {self.holder_name:<15} | Status: {self.status.value:<9} | "
            f"Premium: ${self.calculate_premium():,.2f}"
        )


# Task 2: Three Concrete Subclasses
class MotorPolicy(Policy):
    def __init__(
        self,
        policy_number: str,
        holder_name: str,
        base_amount: float,
        vehicle_age: int,
        status: PolicyStatus = PolicyStatus.ACTIVE,
    ):
        super().__init__(policy_number, holder_name, base_amount, status)
        self.vehicle_age = vehicle_age

    def calculate_premium(self) -> float:
        return self.base_amount + (self.vehicle_age * 75.0)


class HealthPolicy(Policy):
    def __init__(
        self,
        policy_number: str,
        holder_name: str,
        base_amount: float,
        holder_age: int,
        pre_existing: bool = False,
        status: PolicyStatus = PolicyStatus.ACTIVE,
    ):
        super().__init__(policy_number, holder_name, base_amount, status)
        self.holder_age = holder_age
        self.pre_existing = pre_existing

    def calculate_premium(self) -> float:
        age_loading = 200.0 if self.holder_age > 45 else 50.0
        condition_loading = 350.0 if self.pre_existing else 0.0
        return self.base_amount + age_loading + condition_loading


class TravelPolicy(Policy):
    def __init__(
        self,
        policy_number: str,
        holder_name: str,
        base_amount: float,
        trip_days: int,
        international: bool = True,
        status: PolicyStatus = PolicyStatus.ACTIVE,
    ):
        super().__init__(policy_number, holder_name, base_amount, status)
        self.trip_days = trip_days
        self.international = international

    def calculate_premium(self) -> float:
        rate_per_day = 15.0 if self.international else 7.0
        return self.base_amount + (self.trip_days * rate_per_day)


# Task 5: New HomePolicy added without modifying any existing class
class HomePolicy(Policy):
    def __init__(
        self,
        policy_number: str,
        holder_name: str,
        base_amount: float,
        property_value: float,
        status: PolicyStatus = PolicyStatus.ACTIVE,
    ):
        super().__init__(policy_number, holder_name, base_amount, status)
        self.property_value = property_value

    def calculate_premium(self) -> float:
        return self.base_amount + (self.property_value * 0.002)


if __name__ == "__main__":
    # Task 3: List of 8 policies printed via a single polymorphic loop
    policies: list[Policy] = [
        MotorPolicy("POL-1001", "Aarav Sharma", 500.0, vehicle_age=3, status=PolicyStatus.ACTIVE),
        MotorPolicy("POL-1002", "Meera Nair", 600.0, vehicle_age=6, status=PolicyStatus.LAPSED),
        HealthPolicy("POL-1003", "Rohan Verma", 800.0, holder_age=52, pre_existing=True, status=PolicyStatus.ACTIVE),
        HealthPolicy("POL-1004", "Priya Menon", 750.0, holder_age=29, pre_existing=False, status=PolicyStatus.ACTIVE),
        TravelPolicy("POL-1005", "Kabir Das", 100.0, trip_days=14, international=True, status=PolicyStatus.ACTIVE),
        TravelPolicy("POL-1006", "Ananya Rao", 80.0, trip_days=5, international=False, status=PolicyStatus.DRAFT),
        HomePolicy("POL-1007", "Vikram Patel", 400.0, property_value=250000.0, status=PolicyStatus.ACTIVE),
        HomePolicy("POL-1008", "Sneha Iyer", 450.0, property_value=400000.0, status=PolicyStatus.CANCELLED),
    ]

    print("=== INSURANCE POLICY PREMIUM REPORT ===")
    total_premium = 0.0
    for policy in policies:
        print(policy.summary())
        total_premium += policy.calculate_premium()
    print(f"Total Portfolio Premium: ${total_premium:,.2f}\n")

    # Task 4: 2D list of monthly premium collections by region (row & column totals)
    regions = ["North", "South", "East", "West"]
    months = ["Jan", "Feb", "Mar", "Apr"]
    collections = [
        [12000, 14500, 13200, 15000],  # North
        [18000, 17500, 19200, 21000],  # South
        [9500,  10200, 11000, 10800],  # East
        [16000, 15800, 17400, 18900],  # West
    ]

    print("=== MONTHLY PREMIUM COLLECTION BY REGION ===")
    header = f"{'Region':<10}" + "".join(f"{m:>10}" for m in months) + f"{'Row Total':>12}"
    print(header)
    print("-" * len(header))

    col_totals = [0] * len(months)
    grand_total = 0

    for r_idx, row in enumerate(collections):
        row_total = sum(row)
        grand_total += row_total
        for c_idx, val in enumerate(row):
            col_totals[c_idx] += val
        row_str = f"{regions[r_idx]:<10}" + "".join(f"{val:>10,}" for val in row) + f"{row_total:>12,}"
        print(row_str)

    print("-" * len(header))
    footer = f"{'Col Total':<10}" + "".join(f"{t:>10,}" for t in col_totals) + f"{grand_total:>12,}"
    print(footer)