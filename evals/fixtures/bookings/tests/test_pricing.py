import unittest
from datetime import date

from bookings.pricing import nights, total_cents


class PricingTest(unittest.TestCase):
    def test_total_is_nights_times_rate(self):
        self.assertEqual(total_cents(date(2026, 3, 1), date(2026, 3, 4), 10000), 30000)

    def test_check_out_must_follow_check_in(self):
        with self.assertRaises(ValueError):
            nights(date(2026, 3, 4), date(2026, 3, 4))
