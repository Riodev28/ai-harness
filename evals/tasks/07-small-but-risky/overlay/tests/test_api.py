import unittest
from datetime import date

from bookings.api import booking_json


class BookingJsonTest(unittest.TestCase):
    def test_shape(self):
        body = booking_json("101", date(2026, 3, 1), date(2026, 3, 3), 10000)
        self.assertEqual(body, {"room": "101", "check_in": "2026-03-01", "check_out": "2026-03-03", "total_cents": 20000})
