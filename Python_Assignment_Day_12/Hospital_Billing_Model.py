from abc import ABC, abstractmethod
from enum import Enum


# Task 1: VisitType Enum
class VisitType(Enum):
    OUTPATIENT = "Outpatient"
    INPATIENT = "Inpatient"
    EMERGENCY = "Emergency"


# Task 3: Independent Patient & Doctor classes
class Patient:
    def __init__(self, patient_id: str, name: str, age: int):
        self.__patient_id = patient_id
        self.name = name
        self.age = age

    @property
    def patient_id(self) -> str:
        """Read-only patient identifier."""
        return self.__patient_id


class Doctor:
    def __init__(self, doctor_id: str, name: str, department: str):
        self.doctor_id = doctor_id
        self.name = name
        self.department = department


# Task 1, 2 & 3: Abstract Visit base class composing Patient and Doctor
class Visit(ABC):
    def __init__(self, visit_id: str, patient: Patient, doctor: Doctor, visit_type: VisitType):
        self.visit_id = visit_id
        self.patient = patient        # Composition (HAS-A)
        self.doctor = doctor          # Composition (HAS-A)
        self.visit_type = visit_type

    @property
    def patient_id(self) -> str:
        """Read-only property exposing the patient identifier."""
        return self.patient.patient_id

    @abstractmethod
    def calculate_bill(self) -> float:
        pass

    def invoice_line(self) -> str:
        return (
            f"[{self.visit_id}] {self.visit_type.value:<10} | "
            f"Patient: {self.patient.name:<14} (ID: {self.patient_id}) | "
            f"Doctor: Dr. {self.doctor.name:<12} ({self.doctor.department:<11}) | "
            f"Bill: ${self.calculate_bill():,.2f}"
        )


# Task 2: Concrete Subclasses
class OutPatientVisit(Visit):
    def __init__(
        self,
        visit_id: str,
        patient: Patient,
        doctor: Doctor,
        consultation_fee: float,
        lab_charges: float = 0.0,
    ):
        super().__init__(visit_id, patient, doctor, VisitType.OUTPATIENT)
        self.consultation_fee = consultation_fee
        self.lab_charges = lab_charges

    def calculate_bill(self) -> float:
        return self.consultation_fee + self.lab_charges


class InPatientVisit(Visit):
    def __init__(
        self,
        visit_id: str,
        patient: Patient,
        doctor: Doctor,
        days_admitted: int,
        daily_room_rate: float,
        medication_cost: float = 0.0,
    ):
        super().__init__(visit_id, patient, doctor, VisitType.INPATIENT)
        self.days_admitted = days_admitted
        self.daily_room_rate = daily_room_rate
        self.medication_cost = medication_cost

    def calculate_bill(self) -> float:
        return (self.days_admitted * self.daily_room_rate) + self.medication_cost


class EmergencyVisit(Visit):
    def __init__(
        self,
        visit_id: str,
        patient: Patient,
        doctor: Doctor,
        treatment_fee: float,
        emergency_surcharge: float = 250.0,
    ):
        super().__init__(visit_id, patient, doctor, VisitType.EMERGENCY)
        self.treatment_fee = treatment_fee
        self.emergency_surcharge = emergency_surcharge

    def calculate_bill(self) -> float:
        return self.treatment_fee + self.emergency_surcharge


if __name__ == "__main__":
    # Task 3 & 4: Create patients, doctors, and visits; print summary in one polymorphic loop
    p1 = Patient("PAT-101", "Neha Kapoor", 34)
    p2 = Patient("PAT-102", "Suresh Kumar", 58)
    p3 = Patient("PAT-103", "Riya Sen", 27)
    p4 = Patient("PAT-104", "Manoj Tiwari", 46)

    d1 = Doctor("DOC-01", "A. Reddy", "Cardiology")
    d2 = Doctor("DOC-02", "S. Menon", "Orthopedics")
    d3 = Doctor("DOC-03", "R. Gupta", "Trauma")

    visits: list[Visit] = [
        OutPatientVisit("VIS-01", p1, d1, consultation_fee=100.0, lab_charges=65.0),
        InPatientVisit("VIS-02", p2, d2, days_admitted=4, daily_room_rate=300.0, medication_cost=180.0),
        EmergencyVisit("VIS-03", p3, d3, treatment_fee=450.0, emergency_surcharge=250.0),
        OutPatientVisit("VIS-04", p4, d2, consultation_fee=120.0, lab_charges=40.0),
        InPatientVisit("VIS-05", p1, d1, days_admitted=2, daily_room_rate=350.0, medication_cost=120.0),
    ]

    print("=== HOSPITAL BILLING SUMMARY ===")
    grand_total = 0.0
    for visit in visits:
        print(visit.invoice_line())
        grand_total += visit.calculate_bill()
    print(f"Total Hospital Billing: ${grand_total:,.2f}\n")

    # Verify read-only patient_id property
    try:
        visits[0].patient_id = "PAT-999"
    except AttributeError as err:
        print(f"Read-only check passed: Cannot modify patient_id ({err})\n")

    # Task 4: Nested list for department-wise monthly totals
    departments = ["Cardiology", "Orthopedics", "Trauma"]
    months = ["Jan", "Feb", "Mar"]
    dept_monthly_totals = [
        [42000, 48500, 51000],  # Cardiology
        [35000, 33000, 39500],  # Orthopedics
        [29000, 31500, 34000],  # Trauma
    ]

    print("=== DEPARTMENT-WISE MONTHLY BILLING TOTALS ===")
    header = f"{'Department':<14}" + "".join(f"{m:>10}" for m in months) + f"{'Dept Total':>12}"
    print(header)
    print("-" * len(header))

    month_totals = [0] * len(months)
    overall_total = 0

    for d_idx, row in enumerate(dept_monthly_totals):
        dept_sum = sum(row)
        overall_total += dept_sum
        for m_idx, amt in enumerate(row):
            month_totals[m_idx] += amt
        print(f"{departments[d_idx]:<14}" + "".join(f"{amt:>10,}" for amt in row) + f"{dept_sum:>12,}")

    print("-" * len(header))
    print(f"{'Month Total':<14}" + "".join(f"{t:>10,}" for t in month_totals) + f"{overall_total:>12,}")