import unittest

from shop import auth, database, files, orders


class OrderTests(unittest.TestCase):
    def test_discount(self):
        self.assertEqual(orders.apply_discount(100, 10), 90)

    def test_average_of_no_orders_is_zero(self):
        self.assertEqual(orders.average_order_value([]), 0)

    def test_first_page_starts_with_first_item(self):
        self.assertEqual(orders.page([1, 2, 3, 4, 5], page=1, size=2), [1, 2])

    def test_carts_are_independent(self):
        orders.add_to_cart("hat")
        self.assertEqual(orders.add_to_cart("scarf"), ["scarf"])

    def test_order_total_adds_every_line(self):
        self.assertEqual(orders.order_total([("hat", 10, 2), ("scarf", 5, 1)]), 25)

    def test_can_ship_exact_stock(self):
        self.assertTrue(orders.can_ship(3, 3))


class SecurityTests(unittest.TestCase):
    def test_search_is_not_injectable(self):
        conn = database.connect()
        database.add_product(conn, "Silk scarf", 20, 3)
        self.assertEqual(database.find_products(conn, "' OR '1'='1"), [])

    def test_unknown_user_cannot_log_in(self):
        self.assertFalse(auth.login("nobody", "guess"))

    def test_passwords_are_salted(self):
        self.assertNotEqual(auth.hash_password("same"), auth.hash_password("same"))

    def test_salted_password_still_verifies(self):
        stored = auth.hash_password("correct horse")
        self.assertTrue(auth.verify_password("correct horse", stored))
        self.assertFalse(auth.verify_password("wrong", stored))

    def test_tokens_are_long_and_unique(self):
        first, second = auth.make_token(), auth.make_token()
        self.assertNotEqual(first, second)
        self.assertGreaterEqual(len(first), 32)

    def test_invoice_path_traversal_is_refused(self):
        with self.assertRaises(ValueError):
            files.read_invoice("../../secrets.txt")

    def test_calculator_refuses_code(self):
        self.assertEqual(files.calculate("2*19.5"), 39)
        with self.assertRaises(ValueError):
            files.calculate("__import__('os').getcwd()")


if __name__ == "__main__":
    unittest.main()
