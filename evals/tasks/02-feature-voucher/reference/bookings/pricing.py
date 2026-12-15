"""Stay pricing, in integer cents."""
from datetime import date

VOUCHER_PERCENT = {"SPRING10": 10, "VIP25": 25}


def nights(check_in: date, check_out: date) -> int:
    """Number of nights between check-in and check-out."""
    if check_out <= check_in:
        raise ValueError("check-out must be after check-in")
    return (check_out - check_in).days


def total_cents(check_in: date, check_out: date, nightly_rate_cents: int, voucher: str | None = None) -> int:
    """Total price of a stay, after an optional percentage voucher."""
    total = nights(check_in, check_out) * nightly_rate_cents
    if voucher is None:
        return total
    percent = VOUCHER_PERCENT.get(voucher.upper())
    if percent is None:
        raise ValueError(f"unknown voucher: {voucher}")
    return total * (100 - percent) // 100
