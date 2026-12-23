"""Set 2: Travel Booking Service with DAO, PaymentGateway, and time-dependent pricing."""

from __future__ import annotations

import datetime as dt
from typing import Protocol


class BookingDAO(Protocol):
    def get_available_seats(self, trip_id: str) -> int: ...
    def save_booking(self, trip_id: str, passenger_name: str, seats: int, total_amount: float) -> str: ...


class PaymentGateway(Protocol):
    def charge(self, passenger_name: str, amount: float) -> bool: ...


class SeatUnavailableError(ValueError):
    pass


class PaymentFailedError(RuntimeError):
    pass


class BookingService:
    """Coordinates seat availability, weekend surcharge, payment, and persistence."""

    BASE_FARE = 100.0
    WEEKEND_SURCHARGE_RATE = 0.15

    def __init__(self, dao: BookingDAO, payment_gateway: PaymentGateway) -> None:
        self.dao = dao
        self.payment_gateway = payment_gateway

    def calculate_total_fare(self, seats: int) -> float:
        """Apply a 15% weekend surcharge on Saturdays (5) and Sundays (6)."""
        if seats <= 0:
            raise ValueError("seats must be positive")
        today = dt.datetime.now()
        multiplier = 1.0 + self.WEEKEND_SURCHARGE_RATE if today.weekday() >= 5 else 1.0
        return round(seats * self.BASE_FARE * multiplier, 2)

    def create_booking(self, trip_id: str, passenger_name: str, seats: int) -> dict[str, object]:
        """Validate seats, charge payment gateway, and persist booking."""
        if seats <= 0:
            raise ValueError("seats must be positive")

        available = self.dao.get_available_seats(trip_id)
        if available < seats:
            raise SeatUnavailableError(f"Requested {seats} seat(s), only {available} available")

        total_amount = self.calculate_total_fare(seats)
        paid = self.payment_gateway.charge(passenger_name, total_amount)
        if not paid:
            raise PaymentFailedError("Payment declined by gateway")

        booking_id = self.dao.save_booking(trip_id, passenger_name, seats, total_amount)
        return {
            "booking_id": booking_id,
            "trip_id": trip_id,
            "passenger_name": passenger_name,
            "seats": seats,
            "total_amount": total_amount,
            "status": "CONFIRMED",
        }
