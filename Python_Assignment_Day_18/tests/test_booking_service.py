"""Set 2: BookingService unit tests using Mock/MagicMock, patch(datetime), and parametrize."""

from __future__ import annotations

import datetime as dt
import os
import sys
from unittest.mock import MagicMock, patch

import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.booking_service import (  # noqa: E402
    BookingService,
    PaymentFailedError,
    SeatUnavailableError,
)


@pytest.fixture
def mock_dao() -> MagicMock:
    dao = MagicMock()
    dao.get_available_seats.return_value = 5
    dao.save_booking.return_value = "BK-1001"
    return dao


@pytest.fixture
def mock_gateway() -> MagicMock:
    gw = MagicMock()
    gw.charge.return_value = True
    return gw


@pytest.mark.smoke
def test_create_booking_success_weekday(mock_dao: MagicMock, mock_gateway: MagicMock) -> None:
    service = BookingService(mock_dao, mock_gateway)
    # Wednesday 2026-12-23
    weekday_dt = dt.datetime(2026, 12, 23, 10, 0, 0)
    with patch("src.booking_service.dt.datetime") as mock_dt:
        mock_dt.now.return_value = weekday_dt
        result = service.create_booking("TRIP-1", "Saran", 2)

    assert result["status"] == "CONFIRMED"
    assert result["total_amount"] == 200.0
    assert result["booking_id"] == "BK-1001"
    mock_dao.get_available_seats.assert_called_once_with("TRIP-1")
    mock_gateway.charge.assert_called_once_with("Saran", 200.0)
    mock_dao.save_booking.assert_called_once_with("TRIP-1", "Saran", 2, 200.0)


@pytest.mark.regression
def test_create_booking_weekend_surcharge(mock_dao: MagicMock, mock_gateway: MagicMock) -> None:
    service = BookingService(mock_dao, mock_gateway)
    # Saturday 2026-12-26
    weekend_dt = dt.datetime(2026, 12, 26, 10, 0, 0)
    with patch("src.booking_service.dt.datetime") as mock_dt:
        mock_dt.now.return_value = weekend_dt
        result = service.create_booking("TRIP-2", "Priya", 2)

    assert result["total_amount"] == 230.0  # 200 + 15%
    mock_gateway.charge.assert_called_once_with("Priya", 230.0)


@pytest.mark.regression
def test_create_booking_payment_failure_skips_save(mock_dao: MagicMock, mock_gateway: MagicMock) -> None:
    mock_gateway.charge.return_value = False
    service = BookingService(mock_dao, mock_gateway)

    weekday_dt = dt.datetime(2026, 12, 23, 10, 0, 0)
    with patch("src.booking_service.dt.datetime") as mock_dt:
        mock_dt.now.return_value = weekday_dt
        with pytest.raises(PaymentFailedError, match="declined"):
            service.create_booking("TRIP-1", "Saran", 2)

    mock_gateway.charge.assert_called_once_with("Saran", 200.0)
    mock_dao.save_booking.assert_not_called()


@pytest.mark.regression
def test_create_booking_database_failure_via_side_effect(mock_dao: MagicMock, mock_gateway: MagicMock) -> None:
    mock_dao.save_booking.side_effect = ConnectionError("DB connection lost")
    service = BookingService(mock_dao, mock_gateway)

    weekday_dt = dt.datetime(2026, 12, 23, 10, 0, 0)
    with patch("src.booking_service.dt.datetime") as mock_dt:
        mock_dt.now.return_value = weekday_dt
        with pytest.raises(ConnectionError, match="DB connection lost"):
            service.create_booking("TRIP-1", "Saran", 1)

    mock_gateway.charge.assert_called_once_with("Saran", 100.0)


@pytest.mark.regression
@pytest.mark.parametrize(
    "available,requested,should_succeed",
    [(5, 5, True), (5, 1, True), (5, 6, False), (0, 1, False)],
)
def test_seat_availability_parametrized(
    mock_dao: MagicMock,
    mock_gateway: MagicMock,
    available: int,
    requested: int,
    should_succeed: bool,
) -> None:
    mock_dao.get_available_seats.return_value = available
    service = BookingService(mock_dao, mock_gateway)

    weekday_dt = dt.datetime(2026, 12, 23, 10, 0, 0)
    with patch("src.booking_service.dt.datetime") as mock_dt:
        mock_dt.now.return_value = weekday_dt
        if should_succeed:
            res = service.create_booking("TRIP-9", "Alex", requested)
            assert res["seats"] == requested
        else:
            with pytest.raises(SeatUnavailableError):
                service.create_booking("TRIP-9", "Alex", requested)
            mock_gateway.charge.assert_not_called()
            mock_dao.save_booking.assert_not_called()


@pytest.mark.regression
def test_invalid_seat_count_raises_value_error(mock_dao: MagicMock, mock_gateway: MagicMock) -> None:
    service = BookingService(mock_dao, mock_gateway)
    with pytest.raises(ValueError, match="positive"):
        service.create_booking("TRIP-1", "Alex", 0)
    with pytest.raises(ValueError, match="positive"):
        service.calculate_total_fare(-1)
