from datetime import datetime

from db_connection import connect_database, get_database_path, schema_transaction


class InventoryDB:

    def __init__(self):
        self.db_name = get_database_path()
        self.create_table()

    def connect(self):
        return connect_database(self.db_name)

    def create_table(self):
        with schema_transaction(self.connect()) as conn:
            cursor = conn.cursor()

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory(
                inventory_id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT,
                product_name TEXT,
                type TEXT,
                metal TEXT,
                purity TEXT,
                gross_weight REAL,
                net_weight REAL,
                weight_difference REAL,
                size TEXT,
                quantity INTEGER,
                no_of_pieces INTEGER,
                compartment_no TEXT,
                vendor_name TEXT,
                sold INTEGER DEFAULT 0,
                price REAL,
                created_date TEXT
            )
            """)

            cursor.execute("PRAGMA table_info(inventory)")
            inventory_columns = [row[1] for row in cursor.fetchall()]
            if "gross_weight" not in inventory_columns:

                    cursor.execute("ALTER TABLE inventory ADD COLUMN gross_weight REAL DEFAULT 0")

            if "net_weight" not in inventory_columns:
                cursor.execute("ALTER TABLE inventory ADD COLUMN net_weight REAL DEFAULT 0")

            if "weight_difference" not in inventory_columns:
                cursor.execute("ALTER TABLE inventory ADD COLUMN weight_difference REAL DEFAULT 0")
            if "sold" not in inventory_columns:
                cursor.execute("ALTER TABLE inventory ADD COLUMN sold INTEGER DEFAULT 0")

            if "price_per_gram" not in inventory_columns:
                cursor.execute("ALTER TABLE inventory ADD COLUMN price_per_gram REAL DEFAULT 0")

            if "customer_id" not in inventory_columns:
                cursor.execute("ALTER TABLE inventory ADD COLUMN customer_id INTEGER DEFAULT NULL")

            if "weight" in inventory_columns:
                if "net_weight" not in inventory_columns:
                    cursor.execute("UPDATE inventory SET net_weight = COALESCE(weight, 0)")
                if "gross_weight" not in inventory_columns:
                    cursor.execute("UPDATE inventory SET gross_weight = COALESCE(weight, 0)")
                if "weight_difference" not in inventory_columns:
                    cursor.execute("""
                        UPDATE inventory
                        SET weight_difference = COALESCE(gross_weight, 0) - COALESCE(net_weight, 0)
                    """)
            if "type" not in inventory_columns:
                cursor.execute("ALTER TABLE inventory ADD COLUMN type TEXT")
            if "size" not in inventory_columns:
                cursor.execute("ALTER TABLE inventory ADD COLUMN size TEXT")
            if "no_of_pieces" not in inventory_columns:
                cursor.execute("ALTER TABLE inventory ADD COLUMN no_of_pieces INTEGER DEFAULT 1")
            if "compartment_no" not in inventory_columns:
                cursor.execute("ALTER TABLE inventory ADD COLUMN compartment_no TEXT")
            if "vendor_name" not in inventory_columns:
                cursor.execute("ALTER TABLE inventory ADD COLUMN vendor_name TEXT")


            cursor.execute("""
            CREATE TABLE IF NOT EXISTS barcode_items(
                barcode_id TEXT PRIMARY KEY,
                product_id TEXT,
                product_name TEXT,
                metal TEXT,
                purity TEXT,
                weight REAL,
                price REAL,
                status TEXT DEFAULT 'AVAILABLE'
            )
            """)

    def generate_product_id(self, metal, product_name):

        conn = self.connect()
        cursor = conn.cursor()

        metal_codes = {
            "gold": "GO",
            "silver": "SI",
            "diamond": "DI",
            "platinum": "PL",
        }
        metal_name = str(metal or "").strip()
        metal_code = metal_codes.get(metal_name.lower(), metal_name[:2].upper() or "PR")
        product_prefix = f"{metal_code}_{str(product_name).strip()}"

        cursor.execute("SELECT product_id FROM inventory")
        product_ids = {
            row[0] for row in cursor.fetchall()
            if row[0] is not None
        }

        conn.close()

        serial_numbers = []
        for existing_id in product_ids:
            if existing_id.startswith(product_prefix):
                suffix = existing_id[len(product_prefix):]
                if suffix.isdigit():
                    serial_numbers.append(int(suffix))

        next_no = max(serial_numbers, default=0) + 1
        product_id = f"{product_prefix}{next_no:04d}"
        while product_id in product_ids:
            next_no += 1
            product_id = f"{product_prefix}{next_no:04d}"

        return product_id

    def get_barcode_number(self):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT barcode_id
        FROM barcode_items
        WHERE barcode_id LIKE 'BC%'
        ORDER BY CAST(SUBSTR(barcode_id, 3) AS INTEGER) DESC
        LIMIT 1
        """)

        row = cursor.fetchone()
        next_no = int(row[0][2:]) + 1 if row else 1

        conn.close()

        return next_no

    def add_inventory(
            self,
            product_name,
            product_type="",
            metal="",
            purity="",
            gross_weight=0,
            net_weight=0,
            size="",
            quantity=1,
            no_of_pieces=1,
            compartment_no="",
            vendor_name="",
            price=0,
            price_per_gram=0,
            customer_id=None):

        try:
            quantity_value = int(quantity)
        except (TypeError, ValueError):
            raise ValueError("Quantity must be a valid integer.")

        if quantity_value <= 0:
            raise ValueError("Quantity must be greater than 0.")

        conn = self.connect()
        cursor = conn.cursor()

        product_id = self.generate_product_id(metal, product_name)
        weight_difference = gross_weight - net_weight

        cursor.execute("""
        INSERT INTO inventory
        (
        product_id,
        product_name,
        type,
        metal,
        purity,
        gross_weight,
        net_weight,
        weight_difference,
        size,
        quantity,
        no_of_pieces,
        compartment_no,
        vendor_name,
        price,
        price_per_gram,
        customer_id,
        created_date
        )
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            product_id,
            product_name,
            product_type,
            metal,
            purity,
            gross_weight,
            net_weight,
            weight_difference,
            size,
            quantity_value,
            no_of_pieces,
            compartment_no,
            vendor_name,
            price,
            price_per_gram,
            customer_id,
            datetime.now().strftime("%Y-%m-%d")
        ))

        start_no = self.get_barcode_number()
        generated_barcodes = []

        for i in range(quantity_value):
            barcode = f"BC{start_no+i:08d}"
            generated_barcodes.append(barcode)

            cursor.execute("""
            INSERT INTO barcode_items
            (
            barcode_id,
            product_id,
            product_name,
            metal,
            purity,
            weight,
            price
            )
            VALUES(?,?,?,?,?,?,?)
            """,
            (
                barcode,
                product_id,
                product_name,
                metal,
                purity,
                net_weight,
                price
            ))

        conn.commit()
        conn.close()

        return generated_barcodes

    def get_inventory(self):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT 1
        FROM sqlite_master
        WHERE type='table' AND name='order_items'
        """)
        has_order_items = cursor.fetchone() is not None
        sold_expression = (
            """COALESCE((
                SELECT COUNT(*)
                FROM order_items oi
                JOIN barcode_items bi ON bi.barcode_id = oi.barcode_id
                WHERE bi.product_id = i.product_id
            ), 0)"""
            if has_order_items else "COALESCE(i.sold, 0)"
        )

        cursor.execute(f"""
        SELECT
        i.product_id,
        i.product_name,
        i.type,
        i.metal,
        i.purity,
        i.gross_weight,
        i.net_weight,
        i.vendor_name,
        i.size,
        i.quantity,
        {sold_expression},
        i.no_of_pieces,
        i.compartment_no,
        CASE
            WHEN EXISTS (
                SELECT 1 FROM barcode_items bi
                WHERE bi.product_id = i.product_id
            ) THEN COALESCE((
                SELECT SUM(bi.weight)
                FROM barcode_items bi
                WHERE bi.product_id = i.product_id
                AND UPPER(COALESCE(bi.status, 'AVAILABLE')) = 'AVAILABLE'
            ), 0)
            ELSE COALESCE(i.net_weight, 0) * COALESCE(i.quantity, 0)
        END,
        i.price,
        i.price_per_gram
        FROM inventory i
        ORDER BY i.inventory_id DESC
        """)

        rows = cursor.fetchall()

        conn.close()

        return rows

    def delete_inventory(self, product_id):
        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM barcode_items WHERE product_id=?", (product_id,))
        cursor.execute("DELETE FROM inventory WHERE product_id=?", (product_id,))

        conn.commit()
        conn.close()

    def update_inventory(self, product_id, quantity, total_price, metal=None, purity=None, price_per_gram=None, vendor_name=None):
        conn = self.connect()
        cursor = conn.cursor()

        update_fields = ["quantity=?", "price=?"]
        update_values = [quantity, total_price]

        if metal is not None:
            update_fields.append("metal=?")
            update_values.append(metal)

        if purity is not None:
            update_fields.append("purity=?")
            update_values.append(purity)

        if price_per_gram is not None:
            update_fields.append("price_per_gram=?")
            update_values.append(price_per_gram)

        if vendor_name is not None:
            update_fields.append("vendor_name=?")
            update_values.append(vendor_name)

        update_values.append(product_id)

        cursor.execute(
            f"UPDATE inventory SET {', '.join(update_fields)} WHERE product_id=?",
            update_values,
        )

        conn.commit()
        conn.close()
