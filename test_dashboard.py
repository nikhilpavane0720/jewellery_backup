import os
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtWidgets import QApplication, QMessageBox

from dashboard import Dashboard
from db_connection import Database
from rate_db import RateDB


class DashboardSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": folder}))
        self.db_path = Path(folder) / "JewelleryShop" / "jewellery.db"
        self.db_path.parent.mkdir()
        self.db_path.touch()
        self.db = Database()

    def test_navigation_with_empty_transaction_tables(self):
        expected = [
            ("Dashboard", "QWidget"),
            ("Customers", "CustomerPage"),
            ("Customer Detail", "CustomerDetailPage"),
            ("Vendor", "VendorPage"),
            ("Inventory", "InventoryPage"),
            ("Stock Details", "StockDetailsPage"),
            ("Customers List", "CustomerListPage"),
            ("Vendor List", "VendorListPage"),
            ("Pre Orders List", "PreOrderListPage"),
            ("Repairs List", "RepairListPage"),
            ("Pre Order", "PreOrderPage"),
            ("Orders", "OrdersPage"),
            ("Order Lists", "OrderListsPage"),
            ("Repair", "RepairPage"),
            ("Reports", "QLabel"),
            ("Settings", None),
            ("Rates", "RatePage"),
            ("Billing Info", "BillerInfoPage"),
        ]
        with patch.object(QMessageBox, "warning") as warning:
            window = Dashboard("Test")
            self.addCleanup(window.close)
            window.show()
            self.app.processEvents()
            self.assertEqual([button.text() for button in window.nav_buttons], [label for label, _ in expected])
            for button, (label, page_type) in zip(window.nav_buttons, expected):
                with self.subTest(page=label):
                    self.assertTrue(button.isVisible())
                    previous_page = window.pages.currentWidget()
                    button.click()
                    self.app.processEvents()
                    current_page = window.pages.currentWidget()
                    if page_type is None:
                        self.assertIs(current_page, previous_page)
                    else:
                        self.assertEqual(type(current_page).__name__, page_type)
                        self.assertTrue(button.property("active"))
            warning.assert_not_called()
        self.assertEqual(window.db.get_gold_inventory(), 0)
        self.assertEqual(window.db.get_silver_inventory(), 0)

    def test_order_list_displays_null_amounts_with_missing_customer(self):
        window = Dashboard("Test")
        self.addCleanup(window.close)
        with closing(self.db.connect()) as conn, conn:
            conn.execute("INSERT INTO orders (order_id, customer_id) VALUES ('ORD000001', 123)")
        with patch.object(QMessageBox, "warning") as warning:
            window.order_lists_page.load_orders()
            warning.assert_not_called()
        table = window.order_lists_page.table
        self.assertEqual(table.rowCount(), 1)
        self.assertEqual(table.item(0, 1).text(), "")
        self.assertEqual(table.item(0, 8).text(), "\u20b9 0.00")

    def test_initialization_preserves_existing_credentials_and_legacy_rate_logs(self):
        with closing(self.db.connect()) as conn, conn:
            conn.execute("UPDATE users SET id = 9, username = 'owner', password = 'changed'")
            conn.execute("""
                CREATE TABLE rates_logs (
                    log_id INTEGER PRIMARY KEY, metal_name TEXT NOT NULL,
                    old_purity TEXT NOT NULL, new_purity TEXT NOT NULL,
                    old_rate REAL, new_rate REAL NOT NULL, updated_at TEXT NOT NULL
                )
            """)
            conn.execute("INSERT INTO rates_logs VALUES (17, 'Gold', '20', '22', 100, 110, '2026-11-29')")

        self.assertIsNotNone(Database().validate_login("owner", "changed"))
        self.assertIsNone(Database().validate_login("admin", "admin123"))
        RateDB()
        RateDB().add_or_update_rate("Gold", "22", 120)
        with closing(self.db.connect()) as conn:
            log = conn.execute("""
                SELECT log_id, old_purity, new_purity, purity, old_price, new_price
                FROM rates_logs WHERE log_id = 17
            """).fetchone()
            self.assertEqual(log, (17, "20", "22", "22", 100, 110))
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM rates_logs").fetchone()[0], 2)
            self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")


if __name__ == "__main__":
    unittest.main()
