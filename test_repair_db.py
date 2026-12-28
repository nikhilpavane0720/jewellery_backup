import os
import sqlite3
import tempfile
import unittest

from repair_db import RepairDB


class RepairDBTests(unittest.TestCase):
    def test_delete_repair_removes_record_and_linked_payments(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db = RepairDB.__new__(RepairDB)
            db.db_name = os.path.join(temp_dir, "test_repair.db")
            db.create_table()

            repair_id = db.add_repair(
                customer_id=None,
                product_name="Ring",
                gross_weight=5,
                net_weight=4,
                in_date="2026-10-23",
                out_date="2026-10-24",
                repair_amount=100,
                paid_amount=25,
                status="Incomplete",
            )
            db.add_repair_payment(repair_id, 10, "Advance")
            db.delete_repair(repair_id)

            conn = sqlite3.connect(db.db_name)
            try:
                repair_count = conn.execute(
                    "SELECT COUNT(*) FROM repairs WHERE repair_id=?",
                    (repair_id,),
                ).fetchone()[0]
                payment_count = conn.execute(
                    "SELECT COUNT(*) FROM repair_payments WHERE repair_id=?",
                    (repair_id,),
                ).fetchone()[0]
            finally:
                conn.close()

            self.assertEqual(repair_count, 0)
            self.assertEqual(payment_count, 0)

    def test_delete_repair_reports_missing_record(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db = RepairDB.__new__(RepairDB)
            db.db_name = os.path.join(temp_dir, "test_repair.db")
            db.create_table()

            with self.assertRaisesRegex(ValueError, "Repair record not found"):
                db.delete_repair(999)


if __name__ == "__main__":
    unittest.main()
