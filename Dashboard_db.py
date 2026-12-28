from datetime import datetime

from db_connection import connect_database, get_database_path


class DashboardDB:

    def __init__(self):

        self.db_name = get_database_path()

    ###########################################################
    ## CONNECTION
    ###########################################################

    def connect(self):

        return connect_database(self.db_name)

    ###########################################################
    ## KPI SECTION
    ###########################################################

    def get_total_customers(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
            SELECT COUNT(*)
            FROM customers
        """)

        value = cur.fetchone()[0]

        conn.close()

        return value

    ###########################################################

    def get_total_orders(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
            SELECT COUNT(*)
            FROM orders
        """)

        value = cur.fetchone()[0]

        conn.close()

        return value

    ###########################################################

    def get_today_orders(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""

        SELECT COUNT(*)

        FROM orders

        WHERE DATE(order_date)=DATE('now')

        """)

        value = cur.fetchone()[0]

        conn.close()

        return value

    ###########################################################

    def get_today_sales(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""

        SELECT
        IFNULL(SUM(final_amount),0)

        FROM orders

        WHERE DATE(order_date)=DATE('now')

        """)

        value = cur.fetchone()[0]

        conn.close()

        return value

    ###########################################################

    def get_pending_payments(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""

        SELECT

        IFNULL(SUM(remaining_amount),0)

        FROM orders

        """)

        value = cur.fetchone()[0]

        conn.close()

        return value

    ###########################################################

    def get_inventory_value(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""

        SELECT

        IFNULL(SUM(price * quantity),0)

        FROM inventory

        """)

        value = cur.fetchone()[0]

        conn.close()

        return value

    ###########################################################

    def get_pending_repairs(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""

        SELECT COUNT(*)

        FROM repairs

        WHERE status='Incomplete'

        """)

        value = cur.fetchone()[0]

        conn.close()

        return value

    ###########################################################

    def get_gold_inventory(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""

        SELECT

        IFNULL(SUM(net_weight * quantity),0)

        FROM inventory

        WHERE metal='Gold'

        """)

        value = cur.fetchone()[0]

        conn.close()

        return value

    def get_total_gold_in_stock(self):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT COALESCE(SUM(COALESCE(net_weight, 0) * COALESCE(quantity, 0)), 0)
        FROM inventory
        WHERE UPPER(TRIM(COALESCE(metal, ''))) = 'GOLD'
          AND COALESCE(quantity, 0) > 0
        """)

        value = cur.fetchone()[0]
        conn.close()
        return value

    def get_total_repairs(self):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("SELECT COUNT(repair_id) FROM repairs")

        value = cur.fetchone()[0]
        conn.close()
        return value

    def get_total_pending_amount(self):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT COALESCE(SUM(remaining_amount), 0)
        FROM orders
        """)

        value = cur.fetchone()[0]
        conn.close()
        return value

    def get_total_vendors(self):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("SELECT COUNT(vendor_id) FROM vendors")

        value = cur.fetchone()[0]
        conn.close()
        return value

    def get_date_filtered_kpis(self, start_date, end_date):
        if start_date > end_date:
            raise ValueError("Start date must not be after end date.")

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        WITH filtered_orders AS (
            SELECT
                order_id,
                COALESCE(paid_amount, 0) AS paid_amount,
                COALESCE(remaining_amount, 0) AS remaining_amount
            FROM orders
            WHERE DATE(order_date) BETWEEN DATE(?) AND DATE(?)
        ),
        order_costs AS (
            SELECT
                oi.order_id,
                SUM(COALESCE(i.price, 0)) AS inventory_cost
            FROM order_items oi
            JOIN filtered_orders fo ON fo.order_id = oi.order_id
            JOIN barcode_items bi ON bi.barcode_id = oi.barcode_id
            JOIN inventory i ON i.product_id = bi.product_id
            GROUP BY oi.order_id
        ),
        gold_sales AS (
            SELECT
                oi.order_id,
                SUM(COALESCE(oi.weight, 0)) AS gold_weight
            FROM order_items oi
            JOIN filtered_orders fo ON fo.order_id = oi.order_id
            WHERE UPPER(TRIM(COALESCE(oi.metal, ''))) = 'GOLD'
            GROUP BY oi.order_id
        )
        SELECT
            COALESCE(SUM(fo.paid_amount), 0),
            COALESCE(SUM(
                CASE WHEN oc.order_id IS NOT NULL
                    THEN fo.paid_amount + fo.remaining_amount - oc.inventory_cost
                    ELSE 0
                END
            ), 0),
            COALESCE(SUM(gs.gold_weight), 0)
        FROM filtered_orders fo
        LEFT JOIN order_costs oc ON oc.order_id = fo.order_id
        LEFT JOIN gold_sales gs ON gs.order_id = fo.order_id
        """, (start_date, end_date))

        row = cur.fetchone()
        conn.close()

        return {
            "sales": row[0],
            "profit": row[1],
            "gold_sold": row[2],
        }

    ###########################################################

    def get_silver_inventory(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""

        SELECT

        IFNULL(SUM(net_weight * quantity),0)

        FROM inventory

        WHERE metal='Silver'

        """)

        value = cur.fetchone()[0]

        conn.close()

        return value

    ###########################################################
    ## CHART DATA
    ###########################################################

    def monthly_sales(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""

        SELECT

        strftime('%Y-%m',order_date),

        IFNULL(SUM(final_amount),0)

        FROM orders

        GROUP BY strftime('%Y-%m',order_date)

        ORDER BY strftime('%Y-%m',order_date)

        """)

        data = cur.fetchall()

        conn.close()

        return data

    ###########################################################

    def monthly_revenue(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""

        SELECT

        strftime('%Y-%m',order_date),

        IFNULL(SUM(final_amount),0)

        FROM orders

        GROUP BY strftime('%Y-%m',order_date)

        ORDER BY strftime('%Y-%m',order_date)

        """)

        data = cur.fetchall()

        conn.close()

        return data

    ###########################################################

    def metal_sales(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""

        SELECT

        metal,

        IFNULL(SUM(product_amount),0)

        FROM order_items

        GROUP BY metal

        """)

        data = cur.fetchall()

        conn.close()

        return data

    ###########################################################

    def inventory_distribution(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""

        SELECT

        metal,

        COUNT(*)

        FROM inventory

        GROUP BY metal

        """)

        data = cur.fetchall()

        conn.close()

        return data

    ###########################################################
    ## TABLES
    ###########################################################

    def recent_orders(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""

        SELECT

        order_id,

        customer_id,

        order_date,

        final_amount,

        payment_status

        FROM orders

        ORDER BY order_date DESC

        LIMIT 10

        """)

        rows = cur.fetchall()

        conn.close()

        return rows

    ###########################################################

    def pending_repairs_table(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""

        SELECT

        repair_id,

        customer_id,

        product_name,

        status,

        out_date

        FROM repairs

        WHERE status='Incomplete'

        ORDER BY out_date

        LIMIT 10

        """)

        rows = cur.fetchall()

        conn.close()

        return rows

    ###########################################################

    def pending_payments_table(self):

        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""

        SELECT

        order_id,

        customer_id,

        final_amount,

        paid_amount,

        remaining_amount

        FROM orders

        WHERE remaining_amount>0

        ORDER BY remaining_amount DESC

        LIMIT 10

        """)

        rows = cur.fetchall()

        conn.close()

        return rows

    ###########################################################
    ## COMPLETE DASHBOARD DATA
    ###########################################################

    def dashboard_summary(self):

        return {

            "customers": self.get_total_customers(),

            "orders": self.get_total_orders(),

            "today_orders": self.get_today_orders(),

            "today_sales": self.get_today_sales(),

            "pending_payment": self.get_pending_payments(),

            "inventory_value": self.get_inventory_value(),

            "pending_repairs": self.get_pending_repairs(),

            "gold_inventory": self.get_gold_inventory(),

            "silver_inventory": self.get_silver_inventory()

        }

    ###########################################################
    ## REFRESH
    ###########################################################

    def refresh(self):

        return self.dashboard_summary()