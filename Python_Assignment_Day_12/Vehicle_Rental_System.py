from abc import ABC, abstractmethod
from enum import Enum


# Task 1: VehicleType Enum
class VehicleType(Enum):
    CAR = "Car"
    BIKE = "Bike"
    VAN = "Van"


# Task 1 & 2: Abstract Vehicle with private (__) attributes & validated properties
class Vehicle(ABC):
    def __init__(self, reg_number: str, model: str, mileage: float, vehicle_type: VehicleType):
        self.__reg_number = ""
        self.__mileage = 0.0
        self.reg_number = reg_number  # Calls setter
        self.model = model
        self.mileage = mileage        # Calls setter
        self.vehicle_type = vehicle_type

    @property
    def reg_number(self) -> str:
        return self.__reg_number

    @reg_number.setter
    def reg_number(self, value: str) -> None:
        if not value or len(value.strip()) < 4:
            raise ValueError("Registration number must be at least 4 characters.")
        self.__reg_number = value.strip().upper()

    @property
    def mileage(self) -> float:
        return self.__mileage

    @mileage.setter
    def mileage(self, value: float) -> None:
        if value < 0:
            raise ValueError("Mileage cannot be negative.")
        self.__mileage = value

    @abstractmethod
    def daily_rate(self) -> float:
        pass

    @abstractmethod
    def late_fee(self, days: int) -> float:
        pass


# Task 2: Concrete Subclasses
class Car(Vehicle):
    def __init__(self, reg_number: str, model: str, mileage: float, seats: int = 5):
        super().__init__(reg_number, model, mileage, VehicleType.CAR)
        self.seats = seats

    def daily_rate(self) -> float:
        return 50.0

    def late_fee(self, days: int) -> float:
        return max(0, days) * 25.0


class Bike(Vehicle):
    def __init__(self, reg_number: str, model: str, mileage: float, engine_cc: int = 150):
        super().__init__(reg_number, model, mileage, VehicleType.BIKE)
        self.engine_cc = engine_cc

    def daily_rate(self) -> float:
        return 20.0

    def late_fee(self, days: int) -> float:
        return max(0, days) * 10.0


class Van(Vehicle):
    def __init__(self, reg_number: str, model: str, mileage: float, cargo_capacity_kg: int = 1000):
        super().__init__(reg_number, model, mileage, VehicleType.VAN)
        self.cargo_capacity_kg = cargo_capacity_kg

    def daily_rate(self) -> float:
        return 85.0

    def late_fee(self, days: int) -> float:
        if days <= 0:
            return 0.0
        return 30.0 + (days * 40.0)  # $30 admin surcharge + $40/day


class Customer:
    def __init__(self, customer_id: str, name: str, license_no: str):
        self.customer_id = customer_id
        self.name = name
        self.license_no = license_no


# ==============================================================================
# Task 5: BEFORE (Anti-pattern "God Class" doing rental, billing, and printing)
# ==============================================================================
class GodRentalSystem:
    """Anti-pattern: tightly couples rental data, tax calculation, and console I/O."""
    def __init__(self, rental_id, vehicle, customer, days, late_days=0):
        self.rental_id = rental_id
        self.vehicle = vehicle
        self.customer = customer
        self.days = days
        self.late_days = late_days

    def process_and_print(self):
        subtotal = (self.vehicle.daily_rate() * self.days) + self.vehicle.late_fee(self.late_days)
        tax = subtotal * 0.10
        total = subtotal + tax
        print(f"{self.rental_id} | {self.customer.name} | Total: ${total:.2f}")


# ==============================================================================
# Task 3 & 5: AFTER (Refactored into 3 single-responsibility classes)
# ==============================================================================

# 1. Rental: Composes Vehicle & Customer (HAS-A) and handles core rental cost
class Rental:
    def __init__(self, rental_id: str, vehicle: Vehicle, customer: Customer, days: int, late_days: int = 0):
        if days <= 0:
            raise ValueError("Rental duration must be at least 1 day.")
        self.rental_id = rental_id
        self.vehicle = vehicle      # Composition (HAS-A)
        self.customer = customer    # Composition (HAS-A)
        self.days = days
        self.late_days = late_days

    def calculate_amount(self) -> float:
        return (self.vehicle.daily_rate() * self.days) + self.vehicle.late_fee(self.late_days)


# 2. BillingCalculator: Handles tax and financial calculations
class BillingCalculator:
    TAX_RATE = 0.10

    def compute_subtotal(self, rental: Rental) -> float:
        return rental.calculate_amount()

    def compute_tax(self, rental: Rental) -> float:
        return self.compute_subtotal(rental) * self.TAX_RATE

    def compute_grand_total(self, rental: Rental) -> float:
        return self.compute_subtotal(rental) + self.compute_tax(rental)


# 3. ReceiptPrinter: Handles presentation / formatting only
class ReceiptPrinter:
    def print_receipt(self, rental: Rental, calculator: BillingCalculator) -> None:
        subtotal = calculator.compute_subtotal(rental)
        tax = calculator.compute_tax(rental)
        total = calculator.compute_grand_total(rental)
        print(
            f"[{rental.rental_id}] {rental.vehicle.vehicle_type.value:<4} "
            f"({rental.vehicle.reg_number} - {rental.vehicle.model:<15}) | "
            f"Customer: {rental.customer.name:<12} | Days: {rental.days} (Late: {rental.late_days}) | "
            f"Subtotal: ${subtotal:>6.2f} | Tax: ${tax:>5.2f} | Total: ${total:>7.2f}"
        )


if __name__ == "__main__":
    # Task 4: Hold rentals in a list and compute total revenue in one loop
    c1 = Customer("C01", "Arjun Mehta", "DL-8821")
    c2 = Customer("C02", "Divya Singh", "DL-4490")
    c3 = Customer("C03", "Karan Roy", "DL-9012")

    rentals: list[Rental] = [
        Rental("RNT-01", Car("TN01AB1234", "Honda City", 24500.5), c1, days=4, late_days=0),
        Rental("RNT-02", Bike("KA05XY9876", "Royal Enfield", 8200.0), c2, days=3, late_days=2),
        Rental("RNT-03", Van("MH12CD4567", "Ford Transit", 51200.0), c3, days=5, late_days=1),
        Rental("RNT-04", Car("DL04EF7890", "Toyota Camry", 18000.0), c2, days=2, late_days=1),
    ]

    calculator = BillingCalculator()
    printer = ReceiptPrinter()

    print("=== VEHICLE RENTAL REVENUE REPORT ===")
    total_revenue = 0.0
    for rental in rentals:
        printer.print_receipt(rental, calculator)
        total_revenue += calculator.compute_grand_total(rental)

    print(f"\nTotal Rental Revenue (incl. 10% tax): ${total_revenue:,.2f}")