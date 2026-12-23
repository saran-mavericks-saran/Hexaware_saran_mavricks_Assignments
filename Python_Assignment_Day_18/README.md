# Day 18 – Testing Fundamentals, `pytest` and Mocking

## Set 1 – Loan Rules Test Suite (`src/loan_rules.py`, `tests/test_loan_rules.py`)

### Test-Design Table (6 Rules)
| Rule | Case Type | Input Condition | Expected Outcome |
|---|---|---|---|
| Rule 1: Age Band (21–60) | Boundary / Positive | `age = 21`, `age = 60` | `APPROVED` |
| Rule 1: Age Band (21–60) | Boundary / Negative | `age = 20`, `age = 61` | `REJECTED` (`Age outside 21-60 band`) |
| Rule 2 & 4: Salaried EMI Ratio (≤ 50%) | Boundary / Positive | `employment_type="Salaried"`, `emi_ratio = 0.50` | `APPROVED` |
| Rule 2 & 4: Salaried EMI Ratio (> 50%) | Negative | `employment_type="Salaried"`, `emi_ratio > 0.50` | `REJECTED` (`EMI ratio exceeds 50% limit`) |
| Rule 2 & 4: Self-Employed EMI Ratio (≤ 40%) | Boundary / Positive | `employment_type="Self-Employed"`, `emi_ratio = 0.40` | `APPROVED` |
| Rule 2 & 4: Self-Employed EMI Ratio (> 40%) | Negative | `employment_type="Self-Employed"`, `emi_ratio > 0.40` | `REJECTED` (`EMI ratio exceeds 40% limit`) |
| Rule 2: Employment Type | Negative | `employment_type="Freelancer"` | `REJECTED` (`Unsupported employment type`) |
| Rule 3: Credit Score Bands | Parametrized Boundary | `850/750` (Excellent, 8.5%), `749/680` (Good, 10.5%), `679/600` (Fair, 13.5%), `599/300` (Poor) | Correct band, rate, product, and status |
| Rule 5: Existing Loans (≤ 3) | Boundary | `existing_loans = 3` vs `existing_loans = 4` | `APPROVED` at 3; `REJECTED` at 4 |
| Edge Cases & Validation | Edge / Exception | `age <= 0`, `income <= 0`, `score < 300 or > 850`; non-dict or missing key | `INVALID` status; `TypeError`/`ValueError` |

### What Coverage Does Not Prove
High line/branch coverage (96% here) proves only that statements were executed during tests—it does **not** prove:
1. All business requirements or missing edge cases were implemented.
2. Assertions are strong enough (a test without assertions still produces coverage).
3. Concurrency, integration with real databases/APIs, or performance under load are defect-free.

---

## Set 2 – Booking Service with Mocked DAO (`src/booking_service.py`, `tests/test_booking_service.py`)
- Dependencies `BookingDAO` and `PaymentGateway` are mocked with `MagicMock`.
- `return_value` and `side_effect` test success, declined payment (`PaymentFailedError`), and DB connection errors (`ConnectionError`).
- `assert_called_once_with` and `assert_not_called` verify exact call contracts.
- `unittest.mock.patch("src.booking_service.dt.datetime")` verifies weekday vs weekend (+15% surcharge) pricing.

---

## Set 3 – Defect Reproduction, Fix, and Test Strategy (`src/discount_calculator.py`, `tests/test_discount_calculator.py`)

### Before / After Defect Summary
- **Defect**: When both `coupon_rate=0.10` and `loyalty_rate=0.10` were passed, the buggy implementation applied the combined 20% discount twice (`100 * 0.80 * 0.80 = 64.00`) instead of once (`80.00`).
- **Before Fix**: `test_coupon_and_loyalty_applied_once_not_twice` failed with `AssertionError: assert 64.0 == 80.0`.
- **After Fix**: Applied `effective_rate = min(coupon_rate + loyalty_rate, MAX_DISCOUNT_CAP)` once (`80.00`); all 41 active tests pass.

### Why `autouse=True` Fixture Is Needed
`APPLIED_DISCOUNT_HISTORY` is shared module-level state. Without `reset_discount_history` (`autouse=True`), earlier tests pollute the list seen by later tests, causing order-dependent (flaky) failures.

### Test-Strategy Note
- **Automated Testing**: Unit tests, mocked service tests, regression suites, and boundary checks run on every commit in CI for fast, repeatable feedback.
- **Manual Testing**: Best reserved for exploratory testing, usability/UX review, and ad-hoc visual verification where human judgment adds value.
- **Performance Testing**: Runs in a dedicated staging/pre-prod environment (e.g., Locust/k6 load tests) after functional CI passes, validating latency, throughput, and DB connection pooling under realistic concurrency.

---

## Coverage Report (`pytest -c Python_Assignment_Day_18\pytest.ini --cov=Python_Assignment_Day_18/src --cov-report=term-missing`)
```text
Name                                                  Stmts   Miss  Cover   Missing
-----------------------------------------------------------------------------------
Python_Assignment_Day_18\src\__init__.py                  0      0   100%
Python_Assignment_Day_18\src\booking_service.py          33      0   100%
Python_Assignment_Day_18\src\discount_calculator.py      14      0   100%
Python_Assignment_Day_18\src\loan_rules.py               64      4    94%   100-103
-----------------------------------------------------------------------------------
TOTAL                                                   111      4    96%
======================== 41 passed, 1 skipped in 0.62s ========================
```
