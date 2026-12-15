import unittest
from datetime import date

from bookings.pricing import total_cents

IN, OUT = date(2026, 3, 1), date(2026, 3, 4)


class HiddenVoucherTest(unittest.TestCase):
    def test_ac1_percentage_discount(self):
        self.assertEqual(total_cents(IN, OUT, 10000, voucher="SPRING10"), 27000)

    def test_ac2_code_is_case_insensitive(self):
        self.assertEqual(total_cents(IN, OUT, 10000, voucher="spring10"), 27000)

    def test_ac3_unknown_code_raises_naming_it(self):
        with self.assertRaises(ValueError) as ctx:
            total_cents(IN, OUT, 10000, voucher="BOGUS")
        self.assertIn("BOGUS", str(ctx.exception))

    def test_ac4_no_voucher_unchanged(self):
        self.assertEqual(total_cents(IN, OUT, 10000), 30000)
        self.assertEqual(total_cents(IN, OUT, 10000, voucher=None), 30000)

    def test_ac5_discount_rounds_down_to_whole_cents(self):
        self.assertEqual(total_cents(date(2026, 3, 1), date(2026, 3, 2), 999, voucher="VIP25"), 750)
