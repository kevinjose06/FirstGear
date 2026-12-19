"""Configuration constants for the licensing module."""

WAIT_DAYS = 30
VALID_MONTHS = 6
RETEST_WAIT_DAYS = 7
TEST_DURATION_MIN = 90
EXPIRY_ALERT_DAYS = (30, 7)

STAGES = (
    "documents_pending",
    "documents_collected",
    "ll_test_scheduled",
    "ll_issued",
    "test_eligible",
    "test_booked",
    "test_passed",
    "test_failed",
    "ll_expired",
)

EXPIRABLE_STAGES = ("ll_issued", "test_eligible", "test_booked")

DEFAULT_RTO_FEES = {
    "ll_fee": 200,
    "test_fee": 350,
    "licence_fee": 200,
}
