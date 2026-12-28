import os
import sqlite3
import tempfile
import unittest

from Dashboard_db import DashboardDB


class DashboardDBTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "dashboard.db")
        self.db = DashboardDB.__new__(DashboardDB)
        self.db.db_name = self.db_path

        conn = sqlite3.connect(self.db_path)
        try:
            conn.executescript("""
                CREATE TABLE inventory (
                    product_id TEXT,
                    metal TEXT,
                    net_weight REAL,
                    quantity INTEGER,
                    price REAL
                );
                CREATE TABLE barcode_items (
                    barcode_id TEXT,
                    product_id TEXT
                );
                CREATE TABLE orders (
                    order_id TEXT,
                    order_date TEXT,
                    paid_amount REAL,
                    remaining_amount REAL
                );
                CREATE TABLE order_items (
                    order_id TEXT,
                    barcode_id TEXT,
                    metal TEXT,
                    weight REAL
                );
                CREATE TABLE repairs (repair_id INTEGER);
                CREATE TABLE vendors (vendor_id INTEGER);
            """)
            conn.executemany(
                "INSERT INTO inventory VALUES (?, ?, ?, ?, ?)",
                [
                    ("GOLD-1", "Gold", 2.0, 3, 30.0),
                    ("GOLD-2", "Gold", 1.0, 0, 10.0),
                    ("SILVER-1", "Silver", 5.0, 2, 20.0),
                ],
            )
            conn.executemany(
                "INSERT INTO barcode_items VALUES (?, ?)",
                [
                    ("BC-GOLD-1", "GOLD-1"),
                    ("BC-GOLD-2", "GOLD-1"),
                    ("BC-GOLD-3", "GOLD-1"),
                    ("BC-SILVER-1", "SILVER-1"),
                ],
            )
            conn.executemany(
                "INSERT INTO orders VALUES (?, ?, ?, ?)",
                [
                    ("ORDER-1", "2026-03-05 10:00:00", 100.0, 50.0),
                    ("ORDER-2", "2026-04-01 10:00:00", 50.0, 10.0),
                ],
            )
            conn.executemany(
                "INSERT INTO order_items VALUES (?, ?, ?, ?)",
                [
                    ("ORDER-1", "BC-GOLD-1", "Gold", 2.0),
                    ("ORDER-1", "BC-SILVER-1", "Silver", 4.0),
                    ("ORDER-1", "BC-GOLD-2", "Gold", 1.0),
                    ("ORDER-2", "BC-GOLD-3", "Gold", 2.0),
                ],
            )
            conn.executemany(
                "INSERT INTO repairs VALUES (?)",
                [(1,), (2,)],
            )
            conn.executemany(
                "INSERT INTO vendors VALUES (?)",
                [(1,), (2,), (3,)],
            )
            conn.commit()
        finally:
            conn.close()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_all_time_kpis_count_only_available_gold_stock(self):
        self.assertEqual(self.db.get_total_gold_in_stock(), 6.0)
        self.assertEqual(self.db.get_total_repairs(), 2)
        self.assertEqual(self.db.get_total_pending_amount(), 60.0)
        self.assertEqual(self.db.get_total_vendors(), 3)

    def test_date_filtered_kpis_count_order_totals_once_for_multiple_products(self):
        stats = self.db.get_date_filtered_kpis("2026-03-01", "2026-03-31")

        self.assertEqual(stats, {
            "sales": 100.0,
            "profit": 70.0,
            "gold_sold": 3.0,
        })

    def test_date_filtered_kpis_reject_reversed_range(self):
        with self.assertRaises(ValueError):
            self.db.get_date_filtered_kpis("2026-03-31", "2026-03-01")


if __name__ == "__main__":
    unittest.main()
