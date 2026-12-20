import unittest

from app.inventory import search_inventory


class InventoryTests(unittest.TestCase):
    def test_all_items(self):
        self.assertEqual(len(search_inventory("")), 3)

    def test_exact_match(self):
        self.assertEqual(search_inventory("monitor"), [{"id": 2, "name": "monitor"}])

    def test_unknown_item(self):
        self.assertEqual(search_inventory("unknown"), [])

    def test_sql_injection_is_treated_as_data(self):
        self.assertEqual(search_inventory("' OR 1=1 --"), [])


if __name__ == "__main__":
    unittest.main()
