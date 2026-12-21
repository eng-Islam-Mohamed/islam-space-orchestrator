import unittest
from payment import charge

class Pricing(unittest.TestCase):
    def test_discount_applied_once(self):
        self.assertAlmostEqual(charge(100), 90)
