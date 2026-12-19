"""Fleet module configuration constants."""

from decimal import Decimal

DEFAULT_HOURLY_PAY = Decimal("250.00")

VALID_SHIFTS = ("morning", "evening", "full")
VALID_VEHICLE_KINDS = ("car", "scooter")
VALID_VEHICLE_STATUSES = ("available", "garage", "breakdown")
VALID_DOWNTIME_REASONS = ("garage", "service", "other")
VALID_FINE_STATUSES = ("open", "paid", "contested")
