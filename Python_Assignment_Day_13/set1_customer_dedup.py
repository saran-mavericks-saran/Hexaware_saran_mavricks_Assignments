import sys
from dataclasses import dataclass, FrozenInstanceError
from typing import NamedTuple, Protocol


# 1, 3, 5: Customer Class with Dunder Methods, String Cleaning, @classmethod & @staticmethod
class Customer:
    def __init__(self, full_name: str, email: str, phone: str):
        self.full_name = self.clean_name(full_name)
        self.first_name, self.last_name = self.split_name(self.full_name)
        self.email = self.normalise_email(email)
        self.phone = phone.strip()

    @staticmethod
    def clean_name(name: str) -> str:
        return " ".join(name.strip().title().split())

    @staticmethod
    def split_name(full_name: str) -> tuple[str, str]:
        parts = full_name.split(" ", 1)
        return parts[0], parts[1] if len(parts) > 1 else ""

    @staticmethod
    def normalise_email(email: str) -> str:
        return email.strip().lower()

    def masked_phone(self) -> str:
        digits = "".join(ch for ch in self.phone if ch.isdigit())
        return f"******{digits[-4:]}" if len(digits) >= 4 else "****"

    @staticmethod
    def is_valid_email(email: str) -> bool:
        clean = email.strip()
        return "@" in clean and "." in clean.split("@")[-1]

    @classmethod
    def from_csv_line(cls, line: str) -> "Customer":
        name, email, phone = [part.strip() for part in line.split(",")]
        if not cls.is_valid_email(email):
            raise ValueError(f"Invalid email format: {email}")
        return cls(name, email, phone)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Customer):
            return NotImplemented
        return self.email == other.email

    def __hash__(self) -> int:
        return hash(self.email)

    def __repr__(self) -> str:
        return f"Customer(full_name={self.full_name!r}, email={self.email!r}, phone={self.phone!r})"

    def __str__(self) -> str:
        return f"{self.full_name} <{self.email}> ({self.masked_phone()})"


# 2: Frozen Dataclass vs NamedTuple
@dataclass(frozen=True)
class CustomerFrozen:
    full_name: str
    email: str
    phone: str


class CustomerTuple(NamedTuple):
    full_name: str
    email: str
    phone: str


# 4: Structural Subtyping with typing.Protocol
class Notifier(Protocol):
    def send(self, recipient: str, message: str) -> str:
        ...


class EmailNotifier:
    def send(self, recipient: str, message: str) -> str:
        return f"[EMAIL] To: {recipient} | Body: {message}"


class SmsNotifier:
    def send(self, recipient: str, message: str) -> str:
        return f"[SMS] To: {recipient} | Body: {message}"


def notify_customer(notifier: Notifier, recipient: str, message: str) -> None:
    print(notifier.send(recipient, message))


if __name__ == "__main__":
    # Task 1 & 5: De-duplication across 3 channels
    channel_records = [
        Customer.from_csv_line("  arjun sharma , ARJUN.Sharma@Example.com , 9876543210 "),
        Customer("Arjun S.", "arjun.sharma@example.com ", "+91-9876543210"),  # Duplicate email
        Customer("Priya Nair", "priya.nair@example.com", "9123456789"),
    ]
    unique_customers = set(channel_records)
    print(f"Total records: {len(channel_records)} | Unique records: {len(unique_customers)}")
    for c in unique_customers:
        print(" ->", str(c), "| repr:", repr(c))

    # Task 2: Comparison of Frozen Dataclass vs NamedTuple
    cf = CustomerFrozen("Priya Nair", "priya.nair@example.com", "9123456789")
    ct = CustomerTuple("Priya Nair", "priya.nair@example.com", "9123456789")
    print(f"\nMemory -> Frozen Dataclass: {sys.getsizeof(cf)}B | NamedTuple: {sys.getsizeof(ct)}B")
    try:
        cf.email = "new@example.com"  # type: ignore
    except FrozenInstanceError as e:
        print(f"Frozen Dataclass immutability enforced: {e}")

    # Task 3: String Immutability & Interning
    s1 = "arjun.sharma@example.com"
    s2 = "  ARJUN.SHARMA@EXAMPLE.COM  ".strip().lower()
    interned_s1 = sys.intern(s1)
    interned_s2 = sys.intern(s2)
    print(f"\nBefore interning: id(s1)={id(s1)}, id(s2)={id(s2)}, is_same={s1 is s2}")
    print(f"After sys.intern: id={id(interned_s1)}, is_same={interned_s1 is interned_s2}")

    # Task 4: Protocol Usage
    print()
    notify_customer(EmailNotifier(), "arjun.sharma@example.com", "Welcome to CRM!")
    notify_customers_sms = notify_customer(SmsNotifier(), "******3210", "Your profile is active.")