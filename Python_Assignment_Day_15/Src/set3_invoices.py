from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

# Reusable IANA time-zone definitions
TZ_UTC = ZoneInfo("UTC")
TZ_IST = ZoneInfo("Asia/Kolkata")       # Fixed UTC+05:30 (no Daylight Saving Time)
TZ_NY = ZoneInfo("America/New_York")    # Switches between EST (UTC-05:00) and EDT (UTC-04:00)


@dataclass
class Invoice:
    invoice_id: str
    customer: str
    amount: float
    issued_at_utc: datetime  # Stored internally as timezone-aware UTC
    paid: bool = False


# ---------------------------------------------------------------------------
# Task 1: Due Date (+30 days) and Overdue Days Calculation
# ---------------------------------------------------------------------------
def calculate_due_date(invoice_date: date, net_days: int = 30) -> date:
    """Returns invoice_date + 30 calendar days."""
    return invoice_date + timedelta(days=net_days)


def calculate_overdue_days(due_date: date, as_of: date) -> int:
    """Returns number of days past due_date, or 0 if not yet overdue."""
    return max(0, (as_of - due_date).days)


# ---------------------------------------------------------------------------
# Task 2: Time-Zone Conversion between UTC, Asia/Kolkata, and America/New_York
# ---------------------------------------------------------------------------
def convert_timestamp(dt: datetime, target_tz: ZoneInfo) -> datetime:
    """Safely converts an aware datetime into target_tz."""
    # Guard clause: reject naive datetimes before conversion
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("Naive datetime is not allowed; attach a ZoneInfo first.")
    return dt.astimezone(target_tz)


def format_across_zones(dt_utc: datetime) -> dict[str, str]:
    """Formats one UTC timestamp across UTC, Asia/Kolkata, and America/New_York."""
    return {
        "UTC": convert_timestamp(dt_utc, TZ_UTC).isoformat(),
        "Asia/Kolkata": convert_timestamp(dt_utc, TZ_IST).isoformat(),
        "America/New_York": convert_timestamp(dt_utc, TZ_NY).isoformat(),
    }


# ---------------------------------------------------------------------------
# Task 3: Next Working Day (Skipping Weekends and Supplied Holidays)
# ---------------------------------------------------------------------------
def next_working_day(start_date: date, holidays: list[date] | set[date]) -> date:
    """Returns the next business day after start_date, skipping Sat/Sun and holidays."""
    holiday_set = set(holidays)
    candidate = start_date + timedelta(days=1)

    # weekday(): Monday=0 ... Friday=4, Saturday=5, Sunday=6
    while candidate.weekday() >= 5 or candidate in holiday_set:
        candidate += timedelta(days=1)

    return candidate


# ---------------------------------------------------------------------------
# Task 4: Optional (Invoice | None) Lookup with Flat Guard Clauses
# ---------------------------------------------------------------------------
def find_invoice_by_id(invoices: list[Invoice], invoice_id: str) -> Invoice | None:
    """Returns the matching Invoice if found, otherwise None."""
    return next((inv for inv in invoices if inv.invoice_id == invoice_id), None)


def get_invoice_summary(invoices: list[Invoice], invoice_id: str, as_of: date) -> str:
    """Builds a status summary using flat guard clauses instead of nested ifs."""
    invoice = find_invoice_by_id(invoices, invoice_id)

    # Guard clause 1: invoice does not exist
    if invoice is None:
        return f"Invoice {invoice_id}: Not found"

    # Guard clause 2: invoice has already been paid
    if invoice.paid:
        return f"Invoice {invoice_id}: Paid in full"

    due = calculate_due_date(invoice.issued_at_utc.date())
    overdue = calculate_overdue_days(due, as_of)

    # Guard clause 3: invoice is not yet past its due date
    if overdue == 0:
        return f"Invoice {invoice_id}: Due on {due} (not overdue)"

    return f"Invoice {invoice_id}: OVERDUE by {overdue} days (Amount: ${invoice.amount:,.2f})"


# ---------------------------------------------------------------------------
# Task 5: Sort Overdue Invoices by Days Overdue and Amount using lambda key
# ---------------------------------------------------------------------------
def list_overdue_invoices(invoices: list[Invoice], as_of: date) -> list[tuple[Invoice, int]]:
    """Returns unpaid overdue invoices sorted by (days_overdue, amount) descending."""
    overdue_pairs = [
        (inv, days)
        for inv in invoices
        if not inv.paid
        and (days := calculate_overdue_days(calculate_due_date(inv.issued_at_utc.date()), as_of)) > 0
    ]

    return sorted(
        overdue_pairs,
        key=lambda pair: (pair[1], pair[0].amount),
        reverse=True,
    )


# ---------------------------------------------------------------------------
# Deliverable: 6 Time-Zone & Boundary Cases + Full Verification Output
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("=== 1. Time-Zone & Calendar Boundary Cases ===")

    # Case 1: Standard Winter UTC -> IST (+05:30) and NY EST (-05:00)
    c1 = format_across_zones(datetime(2026, 1, 15, 12, 0, tzinfo=TZ_UTC))
    assert c1["Asia/Kolkata"] == "2026-01-15T17:30:00+05:30"
    assert c1["America/New_York"] == "2026-01-15T07:00:00-05:00"
    print("Case 1 (Winter Standard)     :", c1)

    # Case 2: Midnight rollover FORWARD into the next calendar day in Kolkata
    c2 = format_across_zones(datetime(2026, 3, 1, 20, 0, tzinfo=TZ_UTC))
    assert c2["Asia/Kolkata"] == "2026-03-02T01:30:00+05:30"
    print("Case 2 (IST Next-Day Rollover):", c2)

    # Case 3: Midnight rollover BACKWARD into the previous day in NY (Summer EDT -04:00)
    c3 = format_across_zones(datetime(2026, 7, 10, 2, 0, tzinfo=TZ_UTC))
    assert c3["America/New_York"] == "2026-07-09T22:00:00-04:00"
    print("Case 3 (NY Prev-Day EDT)      :", c3)

    # Case 4: US DST Spring-Forward Boundary (March 8, 2026 — 02:00 AM is skipped in NY)
    before_dst = convert_timestamp(datetime(2026, 3, 8, 6, 30, tzinfo=TZ_UTC), TZ_NY)
    after_dst = convert_timestamp(datetime(2026, 3, 8, 7, 30, tzinfo=TZ_UTC), TZ_NY)
    assert before_dst.isoformat() == "2026-03-08T01:30:00-05:00"
    assert after_dst.isoformat() == "2026-03-08T03:30:00-04:00"
    print("Case 4 (US DST Spring-Forward):", before_dst.isoformat(), "->", after_dst.isoformat())

    # Case 5: Year-End Boundary (Dec 31 UTC -> Jan 1 next year in IST)
    c5 = format_across_zones(datetime(2026, 12, 31, 22, 0, tzinfo=TZ_UTC))
    assert c5["Asia/Kolkata"] == "2027-01-01T03:30:00+05:30"
    assert c5["America/New_York"] == "2026-12-31T17:00:00-05:00"
    print("Case 5 (Year-End Rollover)    :", c5)

    # Case 6: Leap-year vs Non-leap-year 30-day due-date calculation
    due_leap = calculate_due_date(date(2024, 1, 30))
    due_non_leap = calculate_due_date(date(2026, 1, 30))
    assert due_leap == date(2024, 2, 29)
    assert due_non_leap == date(2026, 3, 1)
    print(f"Case 6 (30-Day Due Boundary)  : 2024-01-30 -> {due_leap} | 2026-01-30 -> {due_non_leap}")

    # Verify Naive Datetime Guard Clause
    try:
        convert_timestamp(datetime(2026, 5, 1, 10, 0), TZ_IST)
        assert False, "Should have raised ValueError"
    except ValueError as err:
        print("Naive Guard Clause Check      :", err)

    print("\n=== 2. Next Working Day Calculation ===")
    # Thursday Oct 1, 2026 -> skips Friday Oct 2 (holiday), Saturday Oct 3, Sunday Oct 4 -> Monday Oct 5
    holidays = [date(2026, 10, 2), date(2026, 12, 25)]
    next_bday = next_working_day(date(2026, 10, 1), holidays)
    assert next_bday == date(2026, 10, 5)
    print(f"Next working day after 2026-10-01 (with Oct 2 holiday): {next_bday}")

    print("\n=== 3. Guard-Clause Invoice Lookup Summaries ===")
    as_of_date = date(2026, 10, 20)
    sample_invoices = [
        Invoice("INV-101", "Acme Corp",  1200.0, datetime(2026, 9, 1, 10, 0, tzinfo=TZ_UTC)),              # Due Oct 1 -> 19d overdue
        Invoice("INV-102", "Beta Ltd",   4500.0, datetime(2026, 9, 1, 15, 0, tzinfo=TZ_UTC)),              # Due Oct 1 -> 19d overdue
        Invoice("INV-103", "Gamma Inc",   900.0, datetime(2026, 8, 25, 9, 0, tzinfo=TZ_UTC)),              # Due Sep 24 -> 26d overdue
        Invoice("INV-104", "Delta Co",   3000.0, datetime(2026, 10, 5, 12, 0, tzinfo=TZ_UTC)),             # Due Nov 4 -> 0d overdue
        Invoice("INV-105", "Omega LLC",  2100.0, datetime(2026, 8, 10, 8, 0, tzinfo=TZ_UTC), paid=True),   # Already paid
    ]

    for inv_id in ("INV-103", "INV-104", "INV-105", "INV-999"):
        print(get_invoice_summary(sample_invoices, inv_id, as_of_date))

    print("\n=== 4. Overdue Invoices (Sorted by Days Overdue, Then Amount) ===")
    ranked = list_overdue_invoices(sample_invoices, as_of_date)
    assert [inv.invoice_id for inv, _ in ranked] == ["INV-103", "INV-102", "INV-101"]
    for inv, days in ranked:
        print(f"{inv.invoice_id} | {inv.customer:<10} | {days} days overdue | ${inv.amount:,.2f}")

    print("\nSet 3: All assertions passed!")