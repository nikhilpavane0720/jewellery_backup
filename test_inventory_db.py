import os
import sqlite3
import tempfile
import unittest

from inventory_db import InventoryDB


class InventoryDBTests(unittest.TestCase):
    def test_quantity_five_creates_one_inventory_record(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = os.path.join(temp_dir, "test_inventory.db")
            db = InventoryDB.__new__(InventoryDB)
            db.db_name = db_path
            db.create_table()

            db.add_inventory(
                product_name="Necklace",
                metal="Gold",
                net_weight=4.25,
                quantity=5,
            )

            conn = sqlite3.connect(db_path)
            try:
                inventory_rows = conn.execute(
                    "SELECT product_id, quantity FROM inventory"
                ).fetchall()
                barcode_count = conn.execute(
                    "SELECT COUNT(*) FROM barcode_items"
                ).fetchone()[0]
            finally:
                conn.close()

            self.assertEqual(inventory_rows, [("GO_Necklace0001", 5)])
            self.assertEqual(barcode_count, 5)

    def test_product_ids_are_sequential_per_metal_and_product_name(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = os.path.join(temp_dir, "test_inventory.db")
            db = InventoryDB.__new__(InventoryDB)
            db.db_name = db_path
            db.create_table()

            db.add_inventory("Ring", metal="Gold")
            db.add_inventory("Ring", metal="Gold")
            db.add_inventory("Ring", metal="Silver")
            db.add_inventory("Coin", metal="Silver")

            product_ids = [row[0] for row in db.get_inventory()]

            self.assertEqual(product_ids, [
                "SI_Coin0001",
                "SI_Ring0001",
                "GO_Ring0002",
                "GO_Ring0001",
            ])

    def test_get_inventory_reports_sales_and_available_metal_weight(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = os.path.join(temp_dir, "test_inventory.db")
            db = InventoryDB.__new__(InventoryDB)
            db.db_name = db_path
            db.create_table()

            barcodes = db.add_inventory(
                product_name="Ring",
                metal="Gold",
                net_weight=2.5,
                quantity=3,
                size="7",
            )

            conn = sqlite3.connect(db_path)
            try:
                conn.execute("""
                    CREATE TABLE order_items (
                        barcode_id TEXT
                    )
                """)
                conn.execute(
                    "UPDATE barcode_items SET status='SOLD' WHERE barcode_id=?",
                    (barcodes[0],),
                )
                conn.execute(
                    "INSERT INTO order_items (barcode_id) VALUES (?)",
                    (barcodes[0],),
                )
                conn.execute(
                    "UPDATE inventory SET quantity=2 WHERE product_id=?",
                    ("GO_Ring0001",),
                )
                conn.commit()
            finally:
                conn.close()

            row = next(
                row for row in db.get_inventory()
                if row[0] == "GO_Ring0001"
            )

            self.assertEqual(row[7], "")
            self.assertEqual(row[8], "7")
            self.assertEqual(row[9], 2)
            self.assertEqual(row[10], 1)
            self.assertEqual(row[13], 5.0)

    def test_add_inventory_casts_quantity_to_integer(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = os.path.join(temp_dir, "test_inventory.db")
            db = InventoryDB.__new__(InventoryDB)
            db.db_name = db_path
            db.create_table()

            barcodes = db.add_inventory(
                product_name="Ring",
                metal="Gold",
                purity="24K",
                gross_weight=5.5,
                net_weight=5.0,
                quantity=2.8,
                price=100.0,
                price_per_gram=20.0,
            )

            self.assertEqual(len(barcodes), 2)

            conn = sqlite3.connect(db_path)
            try:
                row = conn.execute("SELECT quantity FROM inventory").fetchone()
                inventory_count = conn.execute(
                    "SELECT COUNT(*) FROM inventory"
                ).fetchone()[0]
                barcode_count = conn.execute(
                    "SELECT COUNT(*) FROM barcode_items"
                ).fetchone()[0]
            finally:
                conn.close()

            self.assertEqual(row[0], 2)
            self.assertEqual(inventory_count, 1)
            self.assertEqual(barcode_count, 2)

    def test_update_inventory_updates_metal_purity_and_price_per_gram(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = os.path.join(temp_dir, "test_inventory.db")
            db = InventoryDB.__new__(InventoryDB)
            db.db_name = db_path
            db.create_table()

            db.add_inventory(
                product_name="Ring",
                metal="Gold",
                purity="24K",
                gross_weight=5.5,
                net_weight=5.0,
                quantity=1,
                price=100.0,
                price_per_gram=20.0,
            )

            product_id = db.get_inventory()[0][0]

            db.update_inventory(
                product_id,
                quantity=2,
                total_price=150.0,
                metal="Silver",
                purity="925 (Silver)",
                price_per_gram=15.5,
            )

            conn = sqlite3.connect(db_path)
            try:
                row = conn.execute(
                    "SELECT metal, purity, quantity, price, price_per_gram FROM inventory WHERE product_id=?",
                    (product_id,),
                ).fetchone()
            finally:
                conn.close()

            self.assertEqual(row[0], "Silver")
            self.assertEqual(row[1], "925 (Silver)")
            self.assertEqual(row[2], 2)
            self.assertEqual(row[3], 150.0)
            self.assertEqual(row[4], 15.5)

    def test_add_inventory_stores_vendor_name(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = os.path.join(temp_dir, "test_inventory.db")
            db = InventoryDB.__new__(InventoryDB)
            db.db_name = db_path
            db.create_table()

            db.add_inventory(
                product_name="Ring",
                product_type="Plain",
                metal="Gold",
                purity="24K",
                gross_weight=5.5,
                net_weight=5.0,
                size="7",
                quantity=1,
                no_of_pieces=1,
                compartment_no="A1",
                vendor_name="Vendor Alpha",
                price=100.0,
                price_per_gram=20.0,
            )

            conn = sqlite3.connect(db_path)
            try:
                row = conn.execute(
                    "SELECT vendor_name FROM inventory WHERE product_name=?",
                    ("Ring",),
                ).fetchone()
            finally:
                conn.close()

            self.assertEqual(row[0], "Vendor Alpha")

    def test_update_inventory_updates_vendor_name(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = os.path.join(temp_dir, "test_inventory.db")
            db = InventoryDB.__new__(InventoryDB)
            db.db_name = db_path
            db.create_table()

            db.add_inventory(
                product_name="Ring",
                product_type="Plain",
                metal="Gold",
                purity="24K",
                gross_weight=5.5,
                net_weight=5.0,
                size="7",
                quantity=1,
                no_of_pieces=1,
                compartment_no="A1",
                vendor_name="Vendor Alpha",
                price=100.0,
                price_per_gram=20.0,
            )

            product_id = db.get_inventory()[0][0]

            db.update_inventory(
                product_id,
                quantity=1,
                total_price=100.0,
                vendor_name="Vendor Beta",
            )

            conn = sqlite3.connect(db_path)
            try:
                row = conn.execute(
                    "SELECT vendor_name FROM inventory WHERE product_id=?",
                    (product_id,),
                ).fetchone()
            finally:
                conn.close()

            self.assertEqual(row[0], "Vendor Beta")


if __name__ == "__main__":
    unittest.main()
