"""Pure business logic for vehicle care (no database dependencies)."""

from datetime import date

from .config import SERVICE_ALERT_DAYS, SERVICE_ALERT_KM


def days_until_expiry(expires_on: date, today: date) -> int:
    """Return days remaining until a document expires (negative if expired)."""
    return (expires_on - today).days


def doc_alert_level(days: int) -> str:
    """Return 'red' for <= 7 days, 'amber' for <= 30 days, otherwise 'ok'."""
    if days <= 7:
        return "red"
    if days <= 30:
        return "amber"
    return "ok"


def is_service_due(
    today: date,
    current_odometer: int,
    next_due_on: date | None,
    next_due_odometer: int | None,
    days_ahead: int = SERVICE_ALERT_DAYS,
    km_ahead: int = SERVICE_ALERT_KM,
) -> bool:
    """Return True if either the next service date or odometer threshold is within alert range."""
    if next_due_on is not None and (next_due_on - today).days <= days_ahead:
        return True
    if next_due_odometer is not None and (next_due_odometer - current_odometer) <= km_ahead:
        return True
    return False


def summarize_vehicle_costs(
    services: list[dict],
    fuel_logs: list[dict],
    documents: list[dict],
) -> dict[str, int]:
    """Sum service, fuel, and document renewal costs (integer rupees/paise)."""
    service_cost = sum(int(s.get("cost") or 0) for s in services)
    fuel_cost = sum(int(f.get("amount") or 0) for f in fuel_logs)
    doc_cost = sum(int(d.get("cost") or 0) for d in documents)
    return {
        "service_cost": service_cost,
        "fuel_cost": fuel_cost,
        "document_cost": doc_cost,
        "total_cost": service_cost + fuel_cost + doc_cost,
    }
