from decimal import Decimal

from django.test import SimpleTestCase

from .pricing import calculate_price


class PriceTests(SimpleTestCase):
    def test_price_uses_base_fare_and_distance(self):
        price = calculate_price(Decimal("10000"), Decimal("2500"), Decimal("3.5"))
        self.assertEqual(price, Decimal("18750"))

    def test_half_som_rounds_up(self):
        price = calculate_price(Decimal("10000"), Decimal("1"), Decimal("0.5"))
        self.assertEqual(price, Decimal("10001"))
