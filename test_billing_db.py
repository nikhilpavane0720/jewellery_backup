import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from billing_db import BillingDB
from db_connection import Database
from invoice_ui import _cell_text, _column_widths, build_invoice_html


class BillingDBTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db = BillingDB.__new__(BillingDB)
        self.db.db_name = os.path.join(self.temp_dir.name, "billing.db")
        database = Database.__new__(Database)
        database.db_name = self.db.db_name
        database.create_tables()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_table_has_required_columns_and_crud_works(self):
        conn = sqlite3.connect(self.db.db_name)
        try:
            columns = conn.execute(
                'PRAGMA table_info("Billing_info")'
            ).fetchall()
        finally:
            conn.close()
        self.assertEqual(
            [column[1] for column in columns],
            ["ID", "Shop Name", "Shop Address", "Contact No", "GST No"],
        )

        billing_id = self.db.add_billing_info(
            "Gold & Co", "Main Road", "9876543210", "GST-123"
        )
        self.assertEqual(self.db.get_billing_info()[0], billing_id)

        self.db.update_billing_info(
            billing_id, "Gold House", "Market Street", "1234567890", "GST-456"
        )
        self.assertEqual(
            self.db.get_billing_info(),
            (billing_id, "Gold House", "Market Street", "1234567890", "GST-456"),
        )

        self.db.delete_billing_info(billing_id)
        self.assertIsNone(self.db.get_billing_info())

    def test_invoice_includes_shop_and_customer_information(self):
        billing_info = (1, "Gold & Co", "Main Road", "9876543210", "GST-123")
        order = ("ORD1", "Customer", "2026-10-13", 0, 0, 0, 0, 0, 0, "1234567890")

        with patch("invoice_ui.BillingDB") as billing_db:
            billing_db.return_value.get_billing_info.return_value = billing_info
            html = build_invoice_html(order, [])

        self.assertIn("Gold &amp; Co", html)
        self.assertIn("Main Road", html)
        self.assertIn("9876543210", html)
        self.assertIn("GST-123", html)
        self.assertIn("Customer Information", html)
        self.assertIn("Customer", html)
        self.assertIn("word-wrap: break-word", html)

    def test_invoice_allocates_more_width_and_breaks_long_item_values(self):
        item = (
            1, "ORD1", "BARCODE1",
            "ExtraordinarilyLongProductNameWithoutAnySpaces123456789",
            "Gold", "PurityGradeWithLongUnbrokenCode12345",
            5.5, 120000.0, 1000.0, 0,
            None, None, 0, 0, 121000.0,
        )
        widths = _column_widths([item])
        with patch("invoice_ui.BillingDB") as billing_db:
            billing_db.return_value.get_billing_info.return_value = None
            html = build_invoice_html(
                ("ORD1", "Customer", "2026-10-13", 121000, 0, 0, 121000, 0, 121000, ""),
                [item],
            )

        self.assertEqual(sum(widths), 100)
        self.assertGreater(widths[1], 25)
        self.assertGreater(widths[2], 9)
        self.assertIn(_cell_text(item[3], 20), html)
        self.assertIn(_cell_text(item[5], 10), html)
        self.assertIn(f'width="{widths[1]}%" class="product-name"', html)
        self.assertIn("size: A4", html)
        self.assertIn("margin: 12mm", html)


if __name__ == "__main__":
    unittest.main()
