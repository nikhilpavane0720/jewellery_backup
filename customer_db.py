from datetime import datetime

from db_connection import connect_database, get_database_path, schema_transaction


class CustomerDB:

    def __init__(self):
        self.db_name = get_database_path()
        self.create_table()

    def connect(self):
        return connect_database(self.db_name)

    @staticmethod
    def validate_contact_number(mobile):
        mobile = str(mobile).strip() if mobile is not None else ""

        if not mobile:
            return False, "Contact number is required."

        if not mobile.isdigit():
            return False, "Contact number must contain only digits."

        if len(mobile) != 10:
            return False, "Contact number must be exactly 10 digits."

        return True, ""

    def create_table(self):
        with schema_transaction(self.connect()) as conn:
            cursor = conn.cursor()

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS customers(
                customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                mobile TEXT UNIQUE,
                address TEXT,
                created_date TEXT
            )
            """)

            cursor.execute("PRAGMA table_info(customers)")
            columns = [row[1] for row in cursor.fetchall()]

            if "birthdate" not in columns:
                cursor.execute(
                    "ALTER TABLE customers ADD COLUMN birthdate TEXT"
                )

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS app_settings(
                key TEXT PRIMARY KEY,
                value TEXT
            )
            """)

    def add_customer(self, name, mobile, address, birthdate=""):
        is_valid, message = self.validate_contact_number(mobile)
        if not is_valid:
            raise ValueError(message)

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        INSERT INTO customers
        (customer_name,mobile,address,birthdate,created_date)
        VALUES(?,?,?,?,?)
        """, (
            name,
            mobile,
            address,
            birthdate,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()
        customer_id = cursor.lastrowid
        conn.close()

        return customer_id

    def get_todays_birthdays(self):

        conn = self.connect()
        cursor = conn.cursor()

        today_md = datetime.now().strftime("%m-%d")

        cursor.execute("""
        SELECT customer_id, customer_name, mobile, birthdate
        FROM customers
        WHERE birthdate IS NOT NULL
        AND birthdate != ''
        AND substr(birthdate, 6, 5) = ?
        """, (today_md,))

        rows = cursor.fetchall()

        conn.close()

        return rows

    def has_shown_birthday_popup_today(self):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT value FROM app_settings
        WHERE key='last_birthday_popup_date'
        """)

        row = cursor.fetchone()

        conn.close()

        today_str = datetime.now().strftime("%Y-%m-%d")

        return row is not None and row[0] == today_str

    def mark_birthday_popup_shown_today(self):

        conn = self.connect()
        cursor = conn.cursor()

        today_str = datetime.now().strftime("%Y-%m-%d")

        cursor.execute("""
        INSERT INTO app_settings (key, value)
        VALUES ('last_birthday_popup_date', ?)
        ON CONFLICT(key)
        DO UPDATE SET value=excluded.value
        """, (today_str,))

        conn.commit()
        conn.close()

    def get_customers(self):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT * FROM customers
        ORDER BY customer_id DESC
        """)

        rows = cursor.fetchall()

        conn.close()

        return rows
    
    def get_customer(self, customer_id):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT * FROM customers
        WHERE customer_id=?
        """, (customer_id,))

        row = cursor.fetchone()

        conn.close()

        return row

    def update_customer(self, customer_id, name, mobile, address, birthdate=""):
        is_valid, message = self.validate_contact_number(mobile)
        if not is_valid:
            raise ValueError(message)

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        UPDATE customers
        SET customer_name=?, mobile=?, address=?, birthdate=?
        WHERE customer_id=?
        """, (name, mobile, address, birthdate, customer_id))

        conn.commit()
        conn.close()

    def delete_customer(self, customer_id):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        DELETE FROM customers
        WHERE customer_id=?
        """, (customer_id,))

        conn.commit()
        conn.close()
