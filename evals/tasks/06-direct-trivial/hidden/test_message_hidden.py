import unittest
from datetime import date

from bookings.pricing import nights


class HiddenMessageTest(unittest.TestCase):
    def test_new_message(self):
        with self.assertRaises(ValueError) as ctx:
            nights(date(2026, 3, 4), date(2026, 3, 4))
        self.assertEqual(str(ctx.exception), "Check-out date must be after the check-in date.")

    def test_valid_stay_still_counts_nights(self):
        self.assertEqual(nights(date(2026, 3, 1), date(2026, 3, 4)), 3)
