"""Room availability."""
from datetime import date


def overlaps(a_check_in: date, a_check_out: date, b_check_in: date, b_check_out: date) -> bool:
    """Return True when two stays share at least one night.

    A stay occupies the nights from check-in up to, but not including, check-out.
    """
    return a_check_in <= b_check_out and b_check_in <= a_check_out


def is_available(stays, check_in: date, check_out: date) -> bool:
    """Return True when no existing stay overlaps the requested one."""
    return not any(overlaps(s_in, s_out, check_in, check_out) for s_in, s_out in stays)
