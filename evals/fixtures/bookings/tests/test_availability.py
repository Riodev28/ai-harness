import unittest
from datetime import date

from bookings.availability import is_available, overlaps


class OverlapsTest(unittest.TestCase):
    def test_stays_sharing_nights_overlap(self):
        self.assertTrue(overlaps(date(2026, 3, 1), date(2026, 3, 5), date(2026, 3, 4), date(2026, 3, 8)))

    def test_separate_stays_do_not_overlap(self):
        self.assertFalse(overlaps(date(2026, 3, 1), date(2026, 3, 5), date(2026, 3, 7), date(2026, 3, 9)))

    def test_room_with_no_stays_is_available(self):
        self.assertTrue(is_available([], date(2026, 3, 1), date(2026, 3, 2)))
