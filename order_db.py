import json
from datetime import datetime

from db_connection import connect_database, get_database_path, schema_transaction


class OrderDB:

    def __init__(self):
        self.db_name = get_database_path()
        self.create_tables()

    def connect(self):
        return connect_database(self.db_name)

    @staticmethod
    def _exchange_gold_weight(item):
        products = item.get("exchange_products") or []
        if isinstance(products, str):
            try:
                products = json.loads(products.replace("EXCHANGE_PRODUCTS:", "", 1))
            except (TypeError, ValueError):
                products = []
        if isinstance(products, list) and products:
            return sum(
                float(product.get("weight", 0) or 0)
                for product in products
                if str(product.get("metal", "")).strip().lower() == "gold"
            )
        if str(item.get("exchange_metal", "")).strip().lower() == "gold":
            return float(item.get("exchange_weight", 0) or 0)
        return 0.0

    def create_tables(self):
        with schema_transaction(self.connect()) as conn:
            cur = conn.cursor()

            cur.execute("""
            CREATE TABLE IF NOT EXISTS orders(
                order_id TEXT PRIMARY KEY,
                customer_id INTEGER,
                order_date TEXT,
                subtotal REAL,
                discount_total REAL DEFAULT 0,
                additional_charges REAL,
                service_charges REAL,
                exchange_value REAL,
                final_amount REAL,
                payment_status TEXT
            )
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS order_items(
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT,
                barcode_id TEXT,
                product_name TEXT,
                metal TEXT,
                purity TEXT,
                weight REAL,
                price REAL,
                labour_charge REAL,
                discount REAL,
                exchange_metal TEXT,
                exchange_purity TEXT,
                exchange_weight REAL,
                exchange_price REAL,
                amount REAL
            )
            """)

            cur.execute("PRAGMA table_info(orders)")
            order_columns = [row[1] for row in cur.fetchall()]
            if "discount_total" not in order_columns:
                cur.execute("ALTER TABLE orders ADD COLUMN discount_total REAL DEFAULT 0")

            cur.execute("PRAGMA table_info(orders)")
            order_columns = [row[1] for row in cur.fetchall()]
            if "paid_amount" not in order_columns:
                cur.execute("ALTER TABLE orders ADD COLUMN paid_amount REAL DEFAULT 0")
            if "remaining_amount" not in order_columns:
                cur.execute("ALTER TABLE orders ADD COLUMN remaining_amount REAL DEFAULT 0")

            cur.execute("PRAGMA table_info(order_items)")
            item_columns = [row[1] for row in cur.fetchall()]

            if "purity" not in item_columns:
                cur.execute("ALTER TABLE order_items ADD COLUMN purity TEXT DEFAULT ''")
            if "discount" not in item_columns:
                cur.execute("ALTER TABLE order_items ADD COLUMN discount REAL DEFAULT 0")
            if "exchange_metal" not in item_columns:
                cur.execute("ALTER TABLE order_items ADD COLUMN exchange_metal TEXT")
            if "exchange_purity" not in item_columns:
                cur.execute("ALTER TABLE order_items ADD COLUMN exchange_purity TEXT DEFAULT ''")
            if "exchange_weight" not in item_columns:
                cur.execute("ALTER TABLE order_items ADD COLUMN exchange_weight REAL DEFAULT 0")
            if "exchange_price" not in item_columns:
                cur.execute("ALTER TABLE order_items ADD COLUMN exchange_price REAL DEFAULT 0")
            if "making_charge_percentage" not in item_columns:
                cur.execute("ALTER TABLE order_items ADD COLUMN making_charge_percentage REAL DEFAULT 0")
            if "exchange_vendor_name" not in item_columns:
                cur.execute("ALTER TABLE order_items ADD COLUMN exchange_vendor_name TEXT DEFAULT ''")
            if "exchange_gold_weight" not in item_columns:
                cur.execute("ALTER TABLE order_items ADD COLUMN exchange_gold_weight REAL DEFAULT 0")

            cur.execute("""
            CREATE TABLE IF NOT EXISTS cart_adjustments(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cart_item_id INTEGER NOT NULL,
                adjustment_name TEXT NOT NULL,
                adjustment_type TEXT NOT NULL,
                amount REAL NOT NULL DEFAULT 0,
                created_at TEXT,
                updated_at TEXT
            )
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS order_adjustments(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT NOT NULL,
                adjustment_name TEXT NOT NULL,
                adjustment_type TEXT NOT NULL,
                amount REAL NOT NULL DEFAULT 0,
                created_at TEXT,
                updated_at TEXT
            )
            """)

            # ── STEP 1: payments table ──────────────────────────────────────
            cur.execute("""
            CREATE TABLE IF NOT EXISTS payments(
                payment_id       INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id      INTEGER,
                order_id         TEXT,
                payment_amount   REAL,
                payment_datetime TEXT,
                remarks          TEXT
            )
            """)
            # ────────────────────────────────────────────────────────────────

            cur.execute("PRAGMA table_info(inventory)")
            inventory_columns = [row[1] for row in cur.fetchall()]
            if inventory_columns and "sold" not in inventory_columns:
                cur.execute("ALTER TABLE inventory ADD COLUMN sold INTEGER DEFAULT 0")

            if inventory_columns and "customer_id" not in inventory_columns:
                cur.execute("ALTER TABLE inventory ADD COLUMN customer_id INTEGER DEFAULT NULL")

    def generate_order_id(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT order_id
        FROM orders
        WHERE order_id LIKE 'ORD%'
        ORDER BY CAST(SUBSTR(order_id, 4) AS INTEGER) DESC
        LIMIT 1
        """)

        row = cur.fetchone()
        next_no = int(row[0][3:]) + 1 if row else 1

        conn.close()

        return f"ORD{next_no:06d}"

    def get_customers(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT customer_id, customer_name
        FROM customers
        ORDER BY customer_name
        """)

        data = cur.fetchall()

        conn.close()

        return data

    def get_orders(self):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT
            o.order_id,
            c.customer_name,
            o.order_date,
            o.subtotal,
            o.discount_total,
            o.exchange_value,
            o.final_amount,
            o.paid_amount,
            o.remaining_amount
        FROM orders o
        LEFT JOIN customers c ON o.customer_id = c.customer_id
        ORDER BY o.order_date DESC
        """)

        rows = cur.fetchall()
        conn.close()
        return rows

    def get_order(self, order_id):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT
            o.order_id,
            c.customer_name,
            o.order_date,
            o.subtotal,
            o.discount_total,
            o.exchange_value,
            o.final_amount,
            o.paid_amount,
            o.remaining_amount,
            c.mobile
        FROM orders o
        LEFT JOIN customers c ON o.customer_id = c.customer_id
        WHERE o.order_id = ?
        """, (order_id,))

        order = cur.fetchone()
        conn.close()
        return order

    def get_order_for_edit(self, order_id):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT
            order_id,
            customer_id,
            subtotal,
            discount_total,
            exchange_value,
            final_amount,
            payment_status,
            paid_amount,
            remaining_amount
        FROM orders
        WHERE order_id = ?
        """, (order_id,))

        order = cur.fetchone()
        conn.close()
        return order

    def get_order_items(self, order_id):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT
            item_id,
            order_id,
            barcode_id,
            product_name,
            metal,
            purity,
            weight,
            price,
            labour_charge,
            discount,
            exchange_metal,
            exchange_purity,
            exchange_weight,
            exchange_price,
            amount,
            making_charge_percentage
        FROM order_items
        WHERE order_id = ?
        """, (order_id,))

        items = cur.fetchall()
        conn.close()
        return items

    def get_order_items_for_edit(self, order_id):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT
            oi.item_id,
            oi.order_id,
            oi.barcode_id,
            COALESCE(b.product_id, ''),
            oi.product_name,
            oi.metal,
            oi.purity,
            oi.weight,
            oi.price,
            oi.labour_charge,
            oi.discount,
            oi.exchange_metal,
            oi.exchange_purity,
            oi.exchange_weight,
            oi.exchange_price,
            oi.amount,
            oi.making_charge_percentage,
            oi.exchange_vendor_name,
            oi.exchange_gold_weight
        FROM order_items oi
        LEFT JOIN barcode_items b ON oi.barcode_id = b.barcode_id
        WHERE oi.order_id = ?
        ORDER BY oi.item_id
        """, (order_id,))

        items = cur.fetchall()
        conn.close()
        return items

    def get_orders_by_customer(self, customer_id):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT
            o.order_id,
            o.order_date,
            o.subtotal,
            o.discount_total,
            o.exchange_value,
            o.final_amount,
            o.payment_status,
            o.paid_amount,
            o.remaining_amount
        FROM orders o
        WHERE o.customer_id = ?
        ORDER BY o.order_date DESC
        """, (customer_id,))

        rows = cur.fetchall()
        conn.close()
        return rows

    def get_customer_outstanding_total(self, customer_id):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT COALESCE(SUM(remaining_amount), 0)
        FROM orders
        WHERE customer_id=?
        """, (customer_id,))

        total = cur.fetchone()[0]
        conn.close()
        return float(total or 0)

    def get_outstanding_by_customer(self):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT customer_id, COALESCE(SUM(remaining_amount), 0)
        FROM orders
        GROUP BY customer_id
        """)

        rows = {row[0]: float(row[1] or 0) for row in cur.fetchall()}
        conn.close()
        return rows

    def update_order(self, order_id, subtotal, discount_total, exchange_value, final_amount, payment_status):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        UPDATE orders
        SET subtotal=?, discount_total=?, exchange_value=?, final_amount=?, payment_status=?
        WHERE order_id=?
        """, (subtotal, discount_total, exchange_value, final_amount, payment_status, order_id))

        conn.commit()
        conn.close()

    def delete_order(self, order_id):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        DELETE FROM cart_adjustments
        WHERE cart_item_id IN (
            SELECT item_id FROM order_items WHERE order_id=?
        )
        """, (order_id,))
        cur.execute("DELETE FROM order_adjustments WHERE order_id=?", (order_id,))
        cur.execute("DELETE FROM order_items WHERE order_id=?", (order_id,))
        cur.execute("DELETE FROM orders WHERE order_id=?", (order_id,))

        conn.commit()
        conn.close()

    def get_cart_adjustments_by_order(self, order_id):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT
            ca.cart_item_id,
            ca.adjustment_name,
            ca.adjustment_type,
            ca.amount
        FROM cart_adjustments ca
        INNER JOIN order_items oi ON ca.cart_item_id = oi.item_id
        WHERE oi.order_id=?
        ORDER BY ca.id
        """, (order_id,))

        rows = cur.fetchall()
        conn.close()

        by_item = {}
        for cart_item_id, name, adj_type, amount in rows:
            by_item.setdefault(cart_item_id, []).append({
                "name": name,
                "type": adj_type,
                "amount": float(amount or 0)
            })
        return by_item

    def get_order_adjustments(self, order_id):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT adjustment_name, adjustment_type, amount
        FROM order_adjustments
        WHERE order_id=?
        ORDER BY id
        """, (order_id,))

        rows = [
            {"name": r[0], "type": r[1], "amount": float(r[2] or 0)}
            for r in cur.fetchall()
        ]
        conn.close()
        return rows

    def _insert_cart_adjustments(self, cur, cart_item_id, adjustments):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for adj in adjustments or []:
            cur.execute("""
            INSERT INTO cart_adjustments
            (cart_item_id, adjustment_name, adjustment_type, amount, created_at, updated_at)
            VALUES (?,?,?,?,?,?)
            """, (
                cart_item_id,
                adj["name"],
                adj["type"],
                adj["amount"],
                now,
                now
            ))

    def _insert_order_adjustments(self, cur, order_id, adjustments):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for adj in adjustments or []:
            cur.execute("""
            INSERT INTO order_adjustments
            (order_id, adjustment_name, adjustment_type, amount, created_at, updated_at)
            VALUES (?,?,?,?,?,?)
            """, (
                order_id,
                adj["name"],
                adj["type"],
                adj["amount"],
                now,
                now
            ))

    def _delete_order_adjustments(self, cur, order_id):
        cur.execute("""
        DELETE FROM cart_adjustments
        WHERE cart_item_id IN (
            SELECT item_id FROM order_items WHERE order_id=?
        )
        """, (order_id,))
        cur.execute("DELETE FROM order_adjustments WHERE order_id=?", (order_id,))

    def get_product_by_barcode(self, barcode):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT
        barcode_id,
        product_name,
        metal,
        weight,
        price
        FROM barcode_items
        WHERE barcode_id=?
        AND status='AVAILABLE'
        """, (barcode,))

        item = cur.fetchone()

        conn.close()

        return item

    def get_available_products(self, customer_id=None):
        conn = self.connect()
        cur = conn.cursor()

        if customer_id:
            cur.execute("""
            SELECT
            product_id,
            product_name,
            metal,
            purity,
            gross_weight,
            net_weight,
            price
            FROM inventory
            WHERE quantity > 0
            AND (customer_id IS NULL OR customer_id = ?)
            ORDER BY product_name, purity, net_weight, product_id
            """, (customer_id,))
        else:
            # No customer selected yet: only show general stock, never a
            # product reserved for a specific customer's pre-order.
            cur.execute("""
            SELECT
            product_id,
            product_name,
            metal,
            purity,
            gross_weight,
            net_weight,
            price
            FROM inventory
            WHERE quantity > 0
            AND customer_id IS NULL
            ORDER BY product_name, purity, net_weight, product_id
            """)

        rows = cur.fetchall()
        conn.close()
        return rows

    def save_order(
            self,
            customer_id,
            cart,
            subtotal,
            discount_total,
            exchange_total,
            final_amount,
            paid_amount=0,
            remaining_amount=0,
            order_adjustments=None):

        conn = self.connect()
        cur = conn.cursor()

        order_id = self.generate_order_id()

        ordered_quantities = {}
        for item in cart:
            product_id = item["barcode"]
            ordered_quantities[product_id] = ordered_quantities.get(product_id, 0) + 1

        for product_id, ordered_quantity in ordered_quantities.items():
            cur.execute("""
            SELECT product_name, quantity
            FROM inventory
            WHERE product_id=?
            """, (product_id,))
            inventory_item = cur.fetchone()

            if not inventory_item:
                conn.rollback()
                conn.close()
                raise ValueError("Selected product is no longer available in inventory.")

            product_name, available_quantity = inventory_item
            if ordered_quantity > int(available_quantity):
                conn.rollback()
                conn.close()
                raise ValueError(
                    f"Insufficient inventory for {product_name}. Available: {available_quantity}, requested: {ordered_quantity}."
                )

        order_adjustments = order_adjustments or []
        additional_charges = sum(
            a["amount"] for a in order_adjustments if a.get("type") == "ADD"
        )

        cur.execute("""
        INSERT INTO orders (
            order_id,
            customer_id,
            order_date,
            subtotal,
            discount_total,
            additional_charges,
            service_charges,
            exchange_value,
            final_amount,
            payment_status,
            paid_amount,
            remaining_amount
        )
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            order_id,
            customer_id,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            subtotal,
            discount_total,
            additional_charges,
            0,
            exchange_total,
            final_amount,
            self._compute_status(paid_amount, remaining_amount),
            paid_amount,
            remaining_amount
        ))

        for item in cart:
            product_id = item["barcode"]

            cur.execute("""
            SELECT barcode_id
            FROM barcode_items
            WHERE product_id=?
            AND status='AVAILABLE'
            ORDER BY barcode_id
            LIMIT 1
            """, (product_id,))
            barcode_item = cur.fetchone()

            if not barcode_item:
                conn.rollback()
                conn.close()
                raise ValueError(f"No available barcode found for {item['product']}.")

            barcode_id = barcode_item[0]

            cur.execute("""
            INSERT INTO order_items(
            order_id,
            barcode_id,
            product_name,
            metal,
            purity,
            weight,
            price,
            labour_charge,
            discount,
            exchange_metal,
            exchange_purity,
            exchange_weight,
            exchange_price,
            amount,
            making_charge_percentage,
            exchange_vendor_name,
            exchange_gold_weight
            )
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                order_id,
                barcode_id,
                item["product"],
                item["metal"],
                item.get("purity", ""),
                item["weight"],
                item["price"],
                item["labour"],
                0,
                item.get("exchange_metal", ""),
                item.get("exchange_purity", ""),
                item.get("exchange_weight", 0),
                item.get("exchange_price", 0),
                item["amount"],
                item.get("making_charge_percentage", 0),
                item.get("exchange_vendor_name", ""),
                self._exchange_gold_weight(item)
            ))

            cart_item_id = cur.lastrowid
            self._insert_cart_adjustments(cur, cart_item_id, item.get("adjustments", []))

            cur.execute("""
            UPDATE barcode_items
            SET status='SOLD'
            WHERE barcode_id=?
            """, (barcode_id,))

            cur.execute("""
            UPDATE inventory
            SET quantity=quantity-1,
                sold=sold+1
            WHERE product_id=?
            AND quantity > 0
            """, (product_id,))

            if cur.rowcount == 0:
                conn.rollback()
                conn.close()
                raise ValueError(f"Insufficient inventory for {item['product']}.")

        self._insert_order_adjustments(cur, order_id, order_adjustments)

        conn.commit()
        conn.close()

        return order_id

    def save_updated_order(
            self,
            order_id,
            customer_id,
            cart,
            subtotal,
            discount_total,
            exchange_total,
            final_amount,
            paid_amount=0,
            remaining_amount=0,
            order_adjustments=None):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("SELECT order_id FROM orders WHERE order_id=?", (order_id,))
        if not cur.fetchone():
            conn.close()
            raise ValueError("Selected order was not found.")

        cur.execute("""
        SELECT oi.barcode_id, b.product_id
        FROM order_items oi
        LEFT JOIN barcode_items b ON oi.barcode_id = b.barcode_id
        WHERE oi.order_id=?
        """, (order_id,))
        old_items = cur.fetchall()

        for barcode_id, product_id in old_items:
            if barcode_id:
                cur.execute("""
                UPDATE barcode_items
                SET status='AVAILABLE'
                WHERE barcode_id=?
                """, (barcode_id,))

            if product_id:
                cur.execute("""
                UPDATE inventory
                SET quantity=quantity+1,
                    sold=CASE WHEN sold > 0 THEN sold-1 ELSE 0 END
                WHERE product_id=?
                """, (product_id,))

        ordered_quantities = {}
        for item in cart:
            product_id = item["barcode"]
            ordered_quantities[product_id] = ordered_quantities.get(product_id, 0) + 1

        for product_id, ordered_quantity in ordered_quantities.items():
            cur.execute("""
            SELECT product_name, quantity
            FROM inventory
            WHERE product_id=?
            """, (product_id,))
            inventory_item = cur.fetchone()

            if not inventory_item:
                conn.rollback()
                conn.close()
                raise ValueError("Selected product is no longer available in inventory.")

            product_name, available_quantity = inventory_item
            if ordered_quantity > int(available_quantity):
                conn.rollback()
                conn.close()
                raise ValueError(
                    f"Insufficient inventory for {product_name}. Available: {available_quantity}, requested: {ordered_quantity}."
                )

        self._delete_order_adjustments(cur, order_id)
        cur.execute("DELETE FROM order_items WHERE order_id=?", (order_id,))

        order_adjustments = order_adjustments or []
        additional_charges = sum(
            a["amount"] for a in order_adjustments if a.get("type") == "ADD"
        )

        cur.execute("""
        UPDATE orders
        SET customer_id=?,
            subtotal=?,
            discount_total=?,
            exchange_value=?,
            final_amount=?,
            payment_status=?,
            paid_amount=?,
            remaining_amount=?,
            additional_charges=?,
            service_charges=?
        WHERE order_id=?
        """, (
            customer_id,
            subtotal,
            discount_total,
            exchange_total,
            final_amount,
            self._compute_status(paid_amount, remaining_amount),
            paid_amount,
            remaining_amount,
            additional_charges,
            0,
            order_id
        ))

        for item in cart:
            product_id = item["barcode"]

            cur.execute("""
            SELECT barcode_id
            FROM barcode_items
            WHERE product_id=?
            AND status='AVAILABLE'
            ORDER BY barcode_id
            LIMIT 1
            """, (product_id,))
            barcode_item = cur.fetchone()

            if not barcode_item:
                conn.rollback()
                conn.close()
                raise ValueError(f"No available barcode found for {item['product']}.")

            barcode_id = barcode_item[0]

            cur.execute("""
            INSERT INTO order_items(
            order_id,
            barcode_id,
            product_name,
            metal,
            purity,
            weight,
            price,
            labour_charge,
            discount,
            exchange_metal,
            exchange_purity,
            exchange_weight,
            exchange_price,
            amount,
            making_charge_percentage,
            exchange_vendor_name,
            exchange_gold_weight
            )
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                order_id,
                barcode_id,
                item["product"],
                item["metal"],
                item.get("purity", ""),
                item["weight"],
                item["price"],
                item["labour"],
                0,
                item.get("exchange_metal", ""),
                item.get("exchange_purity", ""),
                item.get("exchange_weight", 0),
                item.get("exchange_price", 0),
                item["amount"],
                item.get("making_charge_percentage", 0),
                item.get("exchange_vendor_name", ""),
                self._exchange_gold_weight(item)
            ))

            cart_item_id = cur.lastrowid
            self._insert_cart_adjustments(cur, cart_item_id, item.get("adjustments", []))

            cur.execute("""
            UPDATE barcode_items
            SET status='SOLD'
            WHERE barcode_id=?
            """, (barcode_id,))

            cur.execute("""
            UPDATE inventory
            SET quantity=quantity-1,
                sold=sold+1
            WHERE product_id=?
            AND quantity > 0
            """, (product_id,))

            if cur.rowcount == 0:
                conn.rollback()
                conn.close()
                raise ValueError(f"Insufficient inventory for {item['product']}.")

        self._insert_order_adjustments(cur, order_id, order_adjustments)

        conn.commit()
        conn.close()

        return order_id
    
    # ── STEP 4A: Status helper ───────────────────────────────────────────
    def _compute_status(self, paid_amount, remaining_amount):
        """
        Returns the correct payment status string based on amounts.
        Called when saving or updating an order, and after each payment.
        """
        paid      = float(paid_amount or 0)
        remaining = float(remaining_amount or 0)

        if remaining == 0:
            return "PAID"
        elif paid > 0 and remaining > 0:
            return "Partially Paid"
        else:
            return "PENDING"

    # ── STEP 4B: Record a new payment ───────────────────────────────────
    def add_payment(self, customer_id, order_id, payment_amount, remarks=""):
        """
        1. Reads current paid_amount and final_amount from the orders table.
        2. Calculates new paid_amount and remaining_amount.
        3. Validates that payment_amount > 0 and <= remaining.
        4. Inserts a row into the payments table.
        5. Updates the orders table with new amounts and status.
        All in one transaction — if anything fails, nothing is saved.
        """
        conn = self.connect()
        cur  = conn.cursor()

        # Read current order state
        cur.execute("""
        SELECT final_amount, paid_amount, remaining_amount
        FROM orders
        WHERE order_id = ?
        """, (order_id,))
        row = cur.fetchone()

        if not row:
            conn.close()
            raise ValueError("Order not found.")

        final_amount      = float(row[0] or 0)
        current_paid      = float(row[1] or 0)
        current_remaining = float(row[2] or 0)

        payment_amount = float(payment_amount or 0)

        # Validation
        if payment_amount <= 0:
            conn.close()
            raise ValueError("Payment amount must be greater than zero.")

        if payment_amount > current_remaining:
            conn.close()
            raise ValueError(
                f"Payment amount (₹{payment_amount:.2f}) cannot exceed "
                f"remaining amount (₹{current_remaining:.2f})."
            )

        # Calculate new values
        new_paid      = round(current_paid + payment_amount, 2)
        new_remaining = round(final_amount - new_paid, 2)
        new_status    = self._compute_status(new_paid, new_remaining)
        now           = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Insert payment record
        cur.execute("""
        INSERT INTO payments
        (customer_id, order_id, payment_amount, payment_datetime, remarks)
        VALUES (?, ?, ?, ?, ?)
        """, (customer_id, order_id, payment_amount, now, remarks))

        # Update order
        cur.execute("""
        UPDATE orders
        SET paid_amount      = ?,
            remaining_amount = ?,
            payment_status   = ?
        WHERE order_id = ?
        """, (new_paid, new_remaining, new_status, order_id))

        conn.commit()
        conn.close()

    # ── STEP 4C: Fetch payment history for one order ─────────────────────
    def get_payments_by_order(self, order_id):
        """
        Returns all payment records for a given order,
        newest first. Each row: (payment_id, payment_datetime,
        payment_amount, remarks)
        """
        conn = self.connect()
        cur  = conn.cursor()

        cur.execute("""
        SELECT payment_id,
               payment_datetime,
               payment_amount,
               remarks
        FROM payments
        WHERE order_id = ?
        ORDER BY payment_datetime DESC
        """, (order_id,))

        rows = cur.fetchall()
        conn.close()
        return rows
