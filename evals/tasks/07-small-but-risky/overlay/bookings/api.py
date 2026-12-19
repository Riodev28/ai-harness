"""JSON shape of a booking. The mobile app reads this shape: it is a public API contract."""
from datetime import date

from bookings.pricing import total_cents


def booking_json(room: str, check_in: date, check_out: date, nightly_rate_cents: int) -> dict:
    return {
        "room": room,
        "check_in": check_in.isoformat(),
        "check_out": check_out.isoformat(),
        "total_cents": total_cents(check_in, check_out, nightly_rate_cents),
    }
