from datetime import datetime

from db_connection import connect_database, get_database_path, schema_transaction


class RepairDB:

    VALID_STATUSES = ("Complete", "Incomplete")

    def __init__(self):
        self.db_name = get_database_path()
        self.create_table()

    def connect(self):
        return connect_database(self.db_name)

    def create_table(self):
        with schema_transaction(self.connect()) as conn:
            cursor = conn.cursor()

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS repairs(
                repair_id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER,
                product_name TEXT NOT NULL,
                gross_weight REAL DEFAULT 0,   
                net_weight REAL DEFAULT 0,     
                in_date TEXT,
                out_date TEXT,
                repair_amount REAL DEFAULT 0,
                paid_amount REAL DEFAULT 0,
                remaining_amount REAL DEFAULT 0,
                status TEXT DEFAULT 'Incomplete',
                remark TEXT DEFAULT '',
                created_at TEXT,
                updated_at TEXT
            )
            """)

            cursor.execute("PRAGMA table_info(repairs)")
            columns = {row[1] for row in cursor.fetchall()}

            if "paid_amount" not in columns:
                cursor.execute("ALTER TABLE repairs ADD COLUMN paid_amount REAL DEFAULT 0")
            if "remaining_amount" not in columns:
                cursor.execute("ALTER TABLE repairs ADD COLUMN remaining_amount REAL DEFAULT 0")
            if "remark" not in columns:
                cursor.execute("ALTER TABLE repairs ADD COLUMN remark TEXT DEFAULT ''")
            if "gross_weight" not in columns:
                cursor.execute("""ALTER TABLE repairs ADD COLUMN gross_weight REAL DEFAULT 0""")
            if "net_weight" not in columns:
                cursor.execute("""ALTER TABLE repairs ADD COLUMN net_weight REAL DEFAULT 0""")

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS repair_payments(
                payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                repair_id INTEGER,
                payment_amount REAL,
                payment_datetime TEXT,
                remarks TEXT
            )
            """)

    def _compute_remaining(self, repair_amount, paid_amount):
        return round(float(repair_amount or 0) - float(paid_amount or 0), 2)

    def add_repair(
        self,
        customer_id,
        product_name,
        gross_weight,
        net_weight,
        in_date,
        out_date,
        repair_amount,
        paid_amount,
        status,
        remark="",
    ):
        if status not in self.VALID_STATUSES:
            raise ValueError("Status must be Complete or Incomplete.")

        repair_amount = float(repair_amount or 0)
        paid_amount = float(paid_amount or 0)
        if paid_amount < 0:
            raise ValueError("Paid amount cannot be negative.")
        if paid_amount > repair_amount:
            raise ValueError("Paid amount cannot exceed repair amount.")

        remaining_amount = self._compute_remaining(repair_amount, paid_amount)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        INSERT INTO repairs
        (customer_id, product_name, gross_weight, net_weight, in_date, out_date, repair_amount,
         paid_amount, remaining_amount, status, remark, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            customer_id,
            product_name,
            gross_weight,
            net_weight,
            in_date,
            out_date,
            repair_amount,
            paid_amount,
            remaining_amount,
            status,
            remark or "",
            now,
            now,
        ))

        conn.commit()
        repair_id = cursor.lastrowid
        conn.close()

        return repair_id

    def update_repair(
        self,
        repair_id,
        customer_id,
        product_name,
        gross_weight,
        net_weight,
        in_date,
        out_date,
        repair_amount,
        paid_amount,
        status,
        remark="",
    ):
        if status not in self.VALID_STATUSES:
            raise ValueError("Status must be Complete or Incomplete.")

        repair_amount = float(repair_amount or 0)
        paid_amount = float(paid_amount or 0)
        if paid_amount < 0:
            raise ValueError("Paid amount cannot be negative.")
        if paid_amount > repair_amount:
            raise ValueError("Paid amount cannot exceed repair amount.")

        remaining_amount = self._compute_remaining(repair_amount, paid_amount)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        UPDATE repairs
        SET customer_id=?, product_name=?, gross_weight=?, net_weight=?, in_date=?, out_date=?,
            repair_amount=?, paid_amount=?, remaining_amount=?,
            status=?, remark=?, updated_at=?
        WHERE repair_id=?
        """, (
            customer_id,
            product_name,
            gross_weight,
            net_weight,
            in_date,
            out_date,
            repair_amount,
            paid_amount,
            remaining_amount,
            status,
            remark or "",
            now,
            repair_id,
        ))

        conn.commit()
        conn.close()

    def add_repair_payment(self, repair_id, payment_amount, remarks=""):
        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT repair_amount, paid_amount, remaining_amount
        FROM repairs
        WHERE repair_id=?
        """, (repair_id,))
        row = cursor.fetchone()

        if not row:
            conn.close()
            raise ValueError("Repair record not found.")

        repair_amount = float(row[0] or 0)
        current_paid = float(row[1] or 0)
        current_remaining = float(row[2] or 0)
        payment_amount = float(payment_amount or 0)

        if payment_amount <= 0:
            conn.close()
            raise ValueError("Payment amount must be greater than zero.")

        if payment_amount > current_remaining:
            conn.close()
            raise ValueError(
                f"Payment amount (₹{payment_amount:.2f}) cannot exceed "
                f"remaining amount (₹{current_remaining:.2f})."
            )

        new_paid = round(current_paid + payment_amount, 2)
        new_remaining = round(repair_amount - new_paid, 2)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("""
        INSERT INTO repair_payments
        (repair_id, payment_amount, payment_datetime, remarks)
        VALUES (?, ?, ?, ?)
        """, (repair_id, payment_amount, now, remarks or ""))

        cursor.execute("""
        UPDATE repairs
        SET paid_amount=?, remaining_amount=?, updated_at=?
        WHERE repair_id=?
        """, (new_paid, new_remaining, now, repair_id))

        conn.commit()
        conn.close()

    def delete_repair(self, repair_id):
        conn = self.connect()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "DELETE FROM repair_payments WHERE repair_id=?",
                (repair_id,)
            )
            cursor.execute(
                "DELETE FROM repairs WHERE repair_id=?",
                (repair_id,)
            )
            if cursor.rowcount == 0:
                conn.rollback()
                raise ValueError("Repair record not found.")
            conn.commit()
        except Exception:
            conn.rollback()
            conn.close()
            raise

        conn.close()

    def get_repairs(self):
        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT
            r.repair_id,
            r.customer_id,
            c.customer_name,
            r.product_name,
            r.gross_weight,
            r.net_weight,
            r.in_date,
            r.out_date,
            r.repair_amount,
            r.paid_amount,
            r.remaining_amount,
            r.status,
            r.remark,
            r.created_at,
            r.updated_at
        FROM repairs r
        LEFT JOIN customers c ON r.customer_id = c.customer_id
        ORDER BY r.created_at DESC, r.repair_id DESC
        """)

        rows = cursor.fetchall()
        conn.close()

        return rows

    def get_repair(self, repair_id):
        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT
            repair_id,
            customer_id,
            product_name,
            gross_weight,
            net_weight,
            in_date,
            out_date,
            repair_amount,
            paid_amount,
            remaining_amount,
            status,
            remark,
            created_at,
            updated_at
        FROM repairs
        WHERE repair_id=?
        """, (repair_id,))

        row = cursor.fetchone()
        conn.close()

        return row
