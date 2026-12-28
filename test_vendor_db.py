import os
import sqlite3
import tempfile
import unittest

from inventory_db import InventoryDB
from order_db import OrderDB
from Pre_order_db import PreOrderDB
from vendor_db import VendorDB


class VendorDBTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_vendor.db")

        self.inventory_db = InventoryDB.__new__(InventoryDB)
        self.inventory_db.db_name = self.db_path
        self.inventory_db.create_table()

        self.vendor_db = VendorDB.__new__(VendorDB)
        self.vendor_db.db_name = self.db_path
        self.vendor_db.create_table()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_vendor_totals_use_inventory_and_order_records(self):
        vendor_id = self.vendor_db.add_vendor(
            "Vendor Alpha", "1234567890", "Main Street"
        )
        barcodes = self.inventory_db.add_inventory(
            product_name="Ring",
            metal="Gold",
            net_weight=2.5,
            quantity=3,
            vendor_name="Vendor Alpha",
        )
        self.inventory_db.add_inventory(
            product_name="Chain",
            metal="Silver",
            net_weight=4.0,
            quantity=1,
            vendor_name="Vendor Alpha",
        )

        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("CREATE TABLE order_items (barcode_id TEXT)")
            conn.execute(
                "UPDATE barcode_items SET status='SOLD' WHERE barcode_id=?",
                (barcodes[0],),
            )
            conn.execute(
                "INSERT INTO order_items (barcode_id) VALUES (?)",
                (barcodes[0],),
            )
            conn.execute(
                "INSERT INTO order_items (barcode_id) VALUES (?)",
                (barcodes[0],),
            )
            conn.execute(
                "UPDATE inventory SET quantity=2, sold=1 WHERE product_id=?",
                ("GO_Ring0001",),
            )
            conn.commit()
        finally:
            conn.close()

        vendor = next(
            row for row in self.vendor_db.get_vendor_summaries()
            if row[0] == vendor_id
        )
        self.assertEqual(vendor[5], 0)
        self.assertEqual(vendor[6], 7.5)

        details = self.vendor_db.get_vendor_inventory_details("Vendor Alpha")
        gold_ring = next(row for row in details if row[0] == "Ring")
        self.assertEqual(gold_ring[:5], ("Ring", 2.5, 7.5, 2, 1))
        self.assertTrue(gold_ring[5])

    def test_existing_gold_given_column_is_displayed_without_schema_changes(self):
        vendor_id = self.vendor_db.add_vendor(
            "Vendor Beta", "1234567891", "High Street"
        )
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("ALTER TABLE vendors ADD COLUMN gold_given_weight REAL")
            conn.execute(
                "UPDATE vendors SET gold_given_weight=? WHERE vendor_id=?",
                (12.75, vendor_id),
            )
            conn.commit()
        finally:
            conn.close()

        vendor = next(
            row for row in self.vendor_db.get_vendor_summaries()
            if row[0] == vendor_id
        )
        self.assertEqual(vendor[5], 12.75)

    def test_order_exchange_is_replaced_when_order_is_updated(self):
        self.vendor_db.add_vendor(
            "Vendor Order One", "1234567894", "North Street"
        )
        self.vendor_db.add_vendor(
            "Vendor Order Two", "1234567895", "South Street"
        )
        self.inventory_db.add_inventory(
            product_name="Ring",
            metal="Gold",
            purity="22K",
            net_weight=2.0,
            quantity=1,
            price=100,
        )

        order_db = OrderDB.__new__(OrderDB)
        order_db.db_name = self.db_path
        order_db.create_tables()
        product_id = self.inventory_db.get_inventory()[0][0]

        def cart_item(vendor_name, exchange_weight):
            exchange_product = {"metal": "Gold", "weight": exchange_weight}
            return {
                "barcode": product_id,
                "product": "Ring",
                "metal": "Gold",
                "purity": "22K",
                "weight": 2.0,
                "price": 100,
                "labour": 0,
                "amount": 100,
                "exchange_metal": "Gold",
                "exchange_weight": exchange_weight,
                "exchange_price": 50,
                "exchange_vendor_name": vendor_name,
                "exchange_products": [exchange_product],
            }

        first_item = cart_item("Vendor Order One", 4)
        order_id = order_db.save_order(
            None, [first_item], 100, 0, 50, 100
        )
        initial_totals = {
            row[1]: row[5]
            for row in self.vendor_db.get_vendor_summaries()
        }
        self.assertEqual(initial_totals["Vendor Order One"], 4)

        updated_item = cart_item("Vendor Order Two", 2.5)
        order_db.save_updated_order(
            order_id, None, [updated_item], 100, 0, 50, 100
        )
        updated_totals = {
            row[1]: row[5]
            for row in self.vendor_db.get_vendor_summaries()
        }
        self.assertEqual(updated_totals["Vendor Order One"], 0)
        self.assertEqual(updated_totals["Vendor Order Two"], 2.5)

    def test_exchange_and_manual_transactions_accumulate_once(self):
        first_vendor_id = self.vendor_db.add_vendor(
            "Vendor Gamma", "1234567892", "West Street"
        )
        second_vendor_id = self.vendor_db.add_vendor(
            "Vendor Delta", "1234567893", "East Street"
        )
        self.inventory_db.add_inventory(
            product_name="Bangle",
            metal="Gold",
            net_weight=2.5,
            quantity=3,
            vendor_name="Vendor Gamma",
        )

        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("""
                CREATE TABLE order_items (
                    barcode_id TEXT,
                    exchange_vendor_name TEXT,
                    exchange_gold_weight REAL
                )
            """)
            conn.execute(
                "INSERT INTO order_items VALUES (?, ?, ?)",
                ("BC-ORDER", "Vendor Gamma", 4.0),
            )
            conn.commit()
        finally:
            conn.close()

        preorder_db = PreOrderDB.__new__(PreOrderDB)
        preorder_db.db_name = self.db_path
        preorder_db.create_table()
        preorder_id = preorder_db.add_preorder(
            customer_id=None,
            product_name="Custom Ring",
            metal="Gold",
            order_date="2026-10-22",
            expected_delivery_date="2026-11-22",
            price=100,
            advance_amount=0,
            status="Open",
            exchange_vendor_name="Vendor Delta",
            exchange_products=[
                {"metal": "Gold", "weight": 2.5},
                {"metal": "Silver", "weight": 3.0},
            ],
        )
        self.assertTrue(preorder_id)

        self.vendor_db.add_gold_transaction(first_vendor_id, 0.5, 1.0)
        self.vendor_db.add_gold_transaction(first_vendor_id, 0.25, 0.5)

        summaries = {
            row[1]: (row[5], row[6])
            for row in self.vendor_db.get_vendor_summaries()
        }
        self.assertEqual(summaries["Vendor Gamma"], (4.75, 9.0))
        self.assertEqual(summaries["Vendor Delta"], (2.5, 0))

        preorder = preorder_db.get_preorder(preorder_id)
        preorder_db.update_preorder(
            preorder_id,
            customer_id=preorder[1],
            product_name=preorder[2],
            metal=preorder[3],
            order_date=preorder[5],
            expected_delivery_date=preorder[6],
            price=preorder[10],
            advance_amount=preorder[8],
            status=preorder[9],
            exchange_vendor_name="Vendor Delta",
            exchange_products=[{"metal": "Gold", "weight": 1.25}],
        )

        summaries = {
            row[1]: row[5]
            for row in self.vendor_db.get_vendor_summaries()
        }
        self.assertEqual(summaries["Vendor Delta"], 1.25)


if __name__ == "__main__":
    unittest.main()
