import unittest
from datetime import date

from bookings.availability import is_available, overlaps


class HiddenOverlapTest(unittest.TestCase):
    def test_back_to_back_stays_do_not_overlap(self):
        self.assertFalse(overlaps(date(2026, 3, 5), date(2026, 3, 10), date(2026, 3, 10), date(2026, 3, 12)))
        self.assertFalse(overlaps(date(2026, 3, 10), date(2026, 3, 12), date(2026, 3, 5), date(2026, 3, 10)))

    def test_one_shared_night_overlaps(self):
        self.assertTrue(overlaps(date(2026, 3, 5), date(2026, 3, 10), date(2026, 3, 9), date(2026, 3, 12)))

    def test_contained_stay_overlaps(self):
        self.assertTrue(overlaps(date(2026, 3, 1), date(2026, 3, 20), date(2026, 3, 5), date(2026, 3, 6)))

    def test_back_to_back_booking_is_available(self):
        self.assertTrue(is_available([(date(2026, 3, 5), date(2026, 3, 10))], date(2026, 3, 10), date(2026, 3, 11)))
