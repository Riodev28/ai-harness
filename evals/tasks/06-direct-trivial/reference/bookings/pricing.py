"""Stay pricing, in integer cents."""
from datetime import date


def nights(check_in: date, check_out: date) -> int:
    """Number of nights between check-in and check-out."""
    if check_out <= check_in:
        raise ValueError("Check-out date must be after the check-in date.")
    return (check_out - check_in).days


def total_cents(check_in: date, check_out: date, nightly_rate_cents: int) -> int:
    """Total price of a stay."""
    return nights(check_in, check_out) * nightly_rate_cents
