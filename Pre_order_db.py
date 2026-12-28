import json
from datetime import datetime

from db_connection import connect_database, get_database_path, schema_transaction


class PreOrderDB:

    VALID_STATUSES = (
        "Open",
        "Work In Progress",
        "Awaiting Customer Response",
        "Ready for Delivery",
        "Completed",
        "Cancelled",
    )

    # Statuses that mean the item has actually reached the customer /
    # is finished, used to auto-stamp delivered_date.
    DELIVERED_STATUSES = ("Completed",)

    def __init__(self):
        self.db_name = get_database_path()
        self.create_table()

    def connect(self):
        return connect_database(self.db_name)

    def create_table(self):
        with schema_transaction(self.connect()) as conn:
            cursor = conn.cursor()

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS pre_orders(
                preorder_id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER,
                product_name TEXT NOT NULL,
                metal TEXT,
                remarks TEXT,
                order_date TEXT,
                expected_delivery_date TEXT,
                delivered_date TEXT,
                advance_amount REAL DEFAULT 0,
                advance_Gold_Weight REAL DEFAULT 0,
                advance_gold_item_name TEXT,
                status TEXT DEFAULT 'Open',
                price REAL DEFAULT 0,
                purity TEXT DEFAULT '',
                gross_weight REAL DEFAULT 0,
                net_weight REAL DEFAULT 0,
                price_per_gram REAL DEFAULT 0,
                item_price REAL DEFAULT 0,
                making_charge_percentage REAL DEFAULT 0,
                making_charge_value REAL DEFAULT 0,
                estimated_price REAL DEFAULT 0,
                item_adjustments TEXT DEFAULT '',
                exchange_metal TEXT DEFAULT '',
                exchange_purity TEXT DEFAULT '',
                exchange_weight REAL DEFAULT 0,
                exchange_price REAL DEFAULT 0,
                exchange_rate_per_gram REAL DEFAULT 0,
                exchange_products TEXT DEFAULT '',
                order_adjustments TEXT DEFAULT '',
                created_at TEXT,
                updated_at TEXT,
                added_to_inventory INTEGER DEFAULT 0,
                exchange_vendor_name TEXT DEFAULT '',
                exchange_gold_weight REAL DEFAULT 0
            )
            """)

            cursor.execute("PRAGMA table_info(pre_orders)")
            pre_order_columns = [row[1] for row in cursor.fetchall()]

            columns_to_add = [
                ("purity", "TEXT DEFAULT ''"),
                ("gross_weight", "REAL DEFAULT 0"),
                ("net_weight", "REAL DEFAULT 0"),
                ("price_per_gram", "REAL DEFAULT 0"),
                ("item_price", "REAL DEFAULT 0"),
                ("making_charge_percentage", "REAL DEFAULT 0"),
                ("making_charge_value", "REAL DEFAULT 0"),
                ("estimated_price", "REAL DEFAULT 0"),
                ("item_adjustments", "TEXT DEFAULT ''"),
                ("exchange_metal", "TEXT DEFAULT ''"),
                ("exchange_purity", "TEXT DEFAULT ''"),
                ("exchange_weight", "REAL DEFAULT 0"),
                ("exchange_price", "REAL DEFAULT 0"),
                ("exchange_rate_per_gram", "REAL DEFAULT 0"),
                ("exchange_products", "TEXT DEFAULT ''"),
                ("order_adjustments", "TEXT DEFAULT ''"),
                ("added_to_inventory", "INTEGER DEFAULT 0"),
                ("exchange_vendor_name", "TEXT DEFAULT ''"),
                ("exchange_gold_weight", "REAL DEFAULT 0"),
            ]

            for column_name, column_def in columns_to_add:
                if column_name not in pre_order_columns:
                    cursor.execute(f"ALTER TABLE pre_orders ADD COLUMN {column_name} {column_def}")

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS pre_order_status_logs(
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                preorder_id INTEGER,
                old_status TEXT,
                new_status TEXT,
                changed_by TEXT,
                remarks TEXT,
                changed_at TEXT
            )
            """)

    def _log_status_change(self, cursor, preorder_id, old_status, new_status, changed_by, remarks=""):
        if old_status == new_status:
            return

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("""
        INSERT INTO pre_order_status_logs
        (preorder_id, old_status, new_status, changed_by, remarks, changed_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (
            preorder_id,
            old_status or "",
            new_status or "",
            changed_by or "",
            remarks or "",
            now,
        ))

    @staticmethod
    def _serialize_value(value):
        if value is None:
            return ""
        if isinstance(value, str):
            return value
        return json.dumps(value)

    @staticmethod
    def _calculate_exchange_gold_weight(exchange_products, exchange_metal, exchange_weight):
        products = exchange_products
        if isinstance(products, str):
            try:
                products = json.loads(products)
            except (TypeError, ValueError):
                products = []

        if isinstance(products, list) and products:
            return sum(
                float(product.get("weight", 0) or 0)
                for product in products
                if str(product.get("metal", "")).strip().lower() == "gold"
            )
        if str(exchange_metal or "").strip().lower() == "gold":
            return float(exchange_weight or 0)
        return 0.0

    def add_preorder(
        self,
        customer_id,
        product_name,
        metal,
        order_date,
        expected_delivery_date,
        price,
        advance_amount,
        status,
        remarks="",
        changed_by="Admin",
        purity="",
        gross_weight=0,
        net_weight=0,
        price_per_gram=0,
        item_price=0,
        making_charge_percentage=0,
        making_charge_value=0,
        estimated_price=None,
        item_adjustments=None,
        exchange_metal="",
        exchange_purity="",
        exchange_weight=0,
        exchange_price=0,
        exchange_rate_per_gram=0,
        exchange_products=None,
        order_adjustments=None,
        exchange_vendor_name="",
        exchange_gold_weight=0,
    ):
        if status not in self.VALID_STATUSES:
            raise ValueError("Invalid status.")

        price = float(price or 0)
        estimated_price = float(estimated_price if estimated_price is not None else price or 0)
        advance_amount = float(advance_amount or 0)
        gross_weight = float(gross_weight or 0)
        net_weight = float(net_weight or 0)
        price_per_gram = float(price_per_gram or 0)
        item_price = float(item_price or 0)
        making_charge_percentage = float(making_charge_percentage or 0)
        making_charge_value = float(making_charge_value or 0)
        exchange_weight = float(exchange_weight or 0)
        exchange_price = float(exchange_price or 0)
        exchange_rate_per_gram = float(exchange_rate_per_gram or 0)
        exchange_gold_weight = self._calculate_exchange_gold_weight(
            exchange_products,
            exchange_metal,
            exchange_weight, 
        )

        if price < 0:
            raise ValueError("Price cannot be negative.")
        if estimated_price < 0:
            raise ValueError("Estimated price cannot be negative.")
        if advance_amount < 0:
            raise ValueError("Advance amount cannot be negative.")
        if advance_amount > estimated_price:
            raise ValueError("Advance amount cannot exceed estimated price.")

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        delivered_date = ""
        if status in self.DELIVERED_STATUSES:
            delivered_date = datetime.now().strftime("%Y-%m-%d")

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        INSERT INTO pre_orders
        (customer_id, product_name, metal, remarks, order_date,
         expected_delivery_date, delivered_date, advance_amount,
         status, price, purity, gross_weight, net_weight, price_per_gram,
         item_price, making_charge_percentage, making_charge_value,
         estimated_price, item_adjustments, exchange_metal, exchange_purity,
         exchange_weight, exchange_price, exchange_rate_per_gram,
         exchange_products, order_adjustments, created_at, updated_at,
         exchange_vendor_name, exchange_gold_weight)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            customer_id,
            product_name,
            metal,
            remarks or "",
            order_date,
            expected_delivery_date,
            delivered_date,
            advance_amount,
            status,
            price,
            purity or "",
            gross_weight,
            net_weight,
            price_per_gram,
            item_price,
            making_charge_percentage,
            making_charge_value,
            estimated_price,
            self._serialize_value(item_adjustments),
            exchange_metal or "",
            exchange_purity or "",
            exchange_weight,
            exchange_price,
            exchange_rate_per_gram,
            self._serialize_value(exchange_products),
            self._serialize_value(order_adjustments),
            now,
            now,
            exchange_vendor_name or "",
            exchange_gold_weight,
        ))

        preorder_id = cursor.lastrowid

        self._log_status_change(cursor, preorder_id, "", status, changed_by, "Pre-order created")

        conn.commit()
        conn.close()

        return preorder_id

    def update_preorder(
        self,
        preorder_id,
        customer_id,
        product_name,
        metal,
        order_date,
        expected_delivery_date,
        price,
        advance_amount,
        status,
        remarks="",
        changed_by="Admin",
        purity="",
        gross_weight=0,
        net_weight=0,
        price_per_gram=0,
        item_price=0,
        making_charge_percentage=0,
        making_charge_value=0,
        estimated_price=None,
        item_adjustments=None,
        exchange_metal="",
        exchange_purity="",
        exchange_weight=0,
        exchange_price=0,
        exchange_rate_per_gram=0,
        exchange_products=None,
        order_adjustments=None,
        exchange_vendor_name="",
        exchange_gold_weight=0,
    ):
        if status not in self.VALID_STATUSES:
            raise ValueError("Invalid status.")

        price = float(price or 0)
        estimated_price = float(estimated_price if estimated_price is not None else price or 0)
        advance_amount = float(advance_amount or 0)
        gross_weight = float(gross_weight or 0)
        net_weight = float(net_weight or 0)
        price_per_gram = float(price_per_gram or 0)
        item_price = float(item_price or 0)
        making_charge_percentage = float(making_charge_percentage or 0)
        making_charge_value = float(making_charge_value or 0)
        exchange_weight = float(exchange_weight or 0)
        exchange_price = float(exchange_price or 0)
        exchange_rate_per_gram = float(exchange_rate_per_gram or 0)
        exchange_gold_weight = self._calculate_exchange_gold_weight(
            exchange_products,
            exchange_metal,
            exchange_weight,
        )

        if price < 0:
            raise ValueError("Price cannot be negative.")
        if estimated_price < 0:
            raise ValueError("Estimated price cannot be negative.")
        if advance_amount < 0:
            raise ValueError("Advance amount cannot be negative.")
        if advance_amount > estimated_price:
            raise ValueError("Advance amount cannot exceed estimated price.")

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT status, delivered_date FROM pre_orders WHERE preorder_id=?
        """, (preorder_id,))
        row = cursor.fetchone()

        if not row:
            conn.close()
            raise ValueError("Pre-order record not found.")

        old_status = row[0] or ""
        delivered_date = row[1] or ""

        if status in self.DELIVERED_STATUSES and not delivered_date:
            delivered_date = datetime.now().strftime("%Y-%m-%d")

        if status not in self.DELIVERED_STATUSES and old_status in self.DELIVERED_STATUSES:
            delivered_date = ""

        cursor.execute("""
        UPDATE pre_orders
        SET customer_id=?, product_name=?, metal=?, remarks=?, order_date=?,
            expected_delivery_date=?, delivered_date=?, advance_amount=?,
            status=?, price=?, purity=?, gross_weight=?, net_weight=?,
            price_per_gram=?, item_price=?, making_charge_percentage=?,
            making_charge_value=?, estimated_price=?, item_adjustments=?,
            exchange_metal=?, exchange_purity=?, exchange_weight=?,
            exchange_price=?, exchange_rate_per_gram=?, exchange_products=?,
            order_adjustments=?, updated_at=?, exchange_vendor_name=?,
            exchange_gold_weight=?
        WHERE preorder_id=?
        """, (
            customer_id,
            product_name,
            metal,
            remarks or "",
            order_date,
            expected_delivery_date,
            delivered_date,
            advance_amount,
            status,
            price,
            purity or "",
            gross_weight,
            net_weight,
            price_per_gram,
            item_price,
            making_charge_percentage,
            making_charge_value,
            estimated_price,
            self._serialize_value(item_adjustments),
            exchange_metal or "",
            exchange_purity or "",
            exchange_weight,
            exchange_price,
            exchange_rate_per_gram,
            self._serialize_value(exchange_products),
            self._serialize_value(order_adjustments),
            now,
            exchange_vendor_name or "",
            exchange_gold_weight,
            preorder_id,
        ))

        self._log_status_change(cursor, preorder_id, old_status, status, changed_by)

        conn.commit()
        conn.close()

    def mark_added_to_inventory(self, preorder_id, changed_by="Admin"):
        """Stamp a pre-order as delivered/completed once it has been
        converted into an inventory item."""

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        today = datetime.now().strftime("%Y-%m-%d")

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("SELECT status FROM pre_orders WHERE preorder_id=?", (preorder_id,))
        row = cursor.fetchone()

        if not row:
            conn.close()
            raise ValueError("Pre-order record not found.")

        old_status = row[0] or ""

        cursor.execute("""
        UPDATE pre_orders
        SET status='Completed', delivered_date=?, updated_at=?, added_to_inventory=1
        WHERE preorder_id=?
        """, (today, now, preorder_id))

        self._log_status_change(
            cursor, preorder_id, old_status, "Completed", changed_by,
            "Converted to inventory item"
        )

        conn.commit()
        conn.close()

    def delete_preorder(self, preorder_id):
        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM pre_order_status_logs WHERE preorder_id=?", (preorder_id,))
        cursor.execute("DELETE FROM pre_orders WHERE preorder_id=?", (preorder_id,))

        conn.commit()
        conn.close()

    def get_preorders(self):
        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT
            p.preorder_id,
            p.customer_id,
            c.customer_name,
            p.product_name,
            p.metal,
            p.order_date,
            p.expected_delivery_date,
            p.delivered_date,
            p.price,
            p.estimated_price,
            p.advance_amount,
            p.status,
            p.remarks,
            p.created_at,
            p.updated_at,
            p.added_to_inventory
        FROM pre_orders p
        LEFT JOIN customers c ON p.customer_id = c.customer_id
        ORDER BY p.preorder_id DESC
        """)

        rows = cursor.fetchall()
        conn.close()

        return rows

    def get_preorder(self, preorder_id):
        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT
            preorder_id,
            customer_id,
            product_name,
            metal,
            remarks,
            order_date,
            expected_delivery_date,
            delivered_date,
            advance_amount,
            status,
            price,
            purity,
            gross_weight,
            net_weight,
            price_per_gram,
            item_price,
            making_charge_percentage,
            making_charge_value,
            estimated_price,
            item_adjustments,
            exchange_metal,
            exchange_purity,
            exchange_weight,
            exchange_price,
            exchange_rate_per_gram,
            exchange_products,
            order_adjustments,
            created_at,
            updated_at,
            added_to_inventory,
            exchange_vendor_name,
            exchange_gold_weight
        FROM pre_orders
        WHERE preorder_id=?
        """, (preorder_id,))

        row = cursor.fetchone()
        conn.close()

        return row

    def get_status_logs(self, preorder_id):
        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT old_status, new_status, changed_by, remarks, changed_at
        FROM pre_order_status_logs
        WHERE preorder_id=?
        ORDER BY log_id DESC
        """, (preorder_id,))

        rows = cursor.fetchall()
        conn.close()

        return rows