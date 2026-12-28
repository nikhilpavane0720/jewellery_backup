from datetime import datetime

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *

from Dashboard_db import DashboardDB
from customers import CustomerPage
from inventory import InventoryPage
from Orders import OrdersPage
from rates import RatePage
from order_lists import OrderListsPage
from customer_detail import CustomerDetailPage
from repair import RepairPage
from Pre_order import PreOrderPage
from Pre_order_db import PreOrderDB
from customer_db import CustomerDB
from repair_db import RepairDB
from Biller_info import BillerInfoPage
from customerlist import CustomerListPage
from preorder_list import PreOrderListPage
from repairlist import RepairListPage
from stockdetails import StockDetailsPage
from vendor import VendorPage
from vendorlist import VendorListPage


class Dashboard(QMainWindow):

    def __init__(self, username):
        super().__init__()

        self.db = DashboardDB()
        self.preorder_db = PreOrderDB()
        self.repair_db = RepairDB()
        self.username = username

        self.setWindowTitle(
            "Jewellery Shop Management System"
        )

        self.resize(1400, 800)

        self.setup_ui()
        self.load_dashboard_stats()
        self.refresh_dashboard_sections()
        self.check_birthday_popup()

    def setup_ui(self):

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout()

        # Sidebar
        sidebar = QFrame()
        sidebar.setFixedWidth(250)
        sidebar.setStyleSheet("""
            QFrame {
                background: #1F2937;
            }
            QPushButton {
                color: #FFFFFF;
                background-color: transparent;
                font-size: 14px;
                font-weight: 500;
                border: none;
                padding: 10px 15px;
                text-align: left;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #374151;
            }
            QPushButton:pressed {
                background-color: #4B5563;
            }
            QPushButton[active="true"] {
                background-color: #374151;
                border-left: 3px solid #D4AF37;
            }
        """)

        side_layout = QVBoxLayout()

        title = QLabel("JEWELLERY")
        title.setStyleSheet("""
            color:#FFFFFF;
            font-size:22px;
            font-weight:bold;
            padding-left: 10px;
        """)

        side_layout.addWidget(title)
        side_layout.addSpacing(30)

        sidebar.setLayout(side_layout)

        # Pages
        self.pages = QStackedWidget()

        dashboard_page = QWidget()
        dashboard_layout = QVBoxLayout()
        dashboard_layout.setSpacing(15)
        dashboard_layout.setContentsMargins(15, 15, 15, 15)

        welcome_lbl = QLabel(f"Welcome {self.username}")
        welcome_lbl.setAlignment(Qt.AlignLeft)
        welcome_lbl.setStyleSheet("font-size:15px; font-weight:bold; color:#444444;")
        dashboard_layout.addWidget(welcome_lbl)

        cards_container_layout = QHBoxLayout()
        cards_container_layout.setSpacing(15)
        cards_container_layout.setContentsMargins(0, 0, 0, 0)

        self.birthday_card = QFrame()
        self.birthday_card.setStyleSheet("""
            QFrame {
                background: white;
                border: 1px solid #E0E0E0;
                border-radius: 8px;
                padding: 15px;
            }
            QLabel {
                color: #333333;
            }
        """)
        self.birthday_card.setMinimumHeight(200)
        self.birthday_card_layout = QVBoxLayout()
        self.birthday_card_layout.setSpacing(8)
        self.birthday_card_layout.setContentsMargins(0, 0, 0, 0)
        self.birthday_card.setLayout(self.birthday_card_layout)
        self.birthday_card.setVisible(False)

        self.deliveries_card = QFrame()
        self.deliveries_card.setStyleSheet("""
            QFrame {
                background: white;
                border: 1px solid #E0E0E0;
                border-radius: 8px;
                padding: 15px;
            }
            QLabel {
                color: #333333;
            }
        """)
        self.deliveries_card.setMinimumHeight(200)
        self.deliveries_layout = QVBoxLayout()
        self.deliveries_layout.setSpacing(8)
        self.deliveries_layout.setContentsMargins(0, 0, 0, 0)
        deliveries_title = QLabel("📦 Today's Deliveries")
        deliveries_title.setStyleSheet("font-size:14px; font-weight:bold; color:#555555;")
        self.deliveries_layout.addWidget(deliveries_title)
        self.deliveries_content_layout = QVBoxLayout()
        self.deliveries_content_layout.setSpacing(6)
        self.deliveries_content_layout.setContentsMargins(0, 0, 0, 0)
        self.deliveries_layout.addLayout(self.deliveries_content_layout)
        self.deliveries_layout.addStretch()
        self.deliveries_card.setLayout(self.deliveries_layout)

        self.repairs_card = QFrame()
        self.repairs_card.setStyleSheet("""
            QFrame {
                background: white;
                border: 1px solid #E0E0E0;
                border-radius: 8px;
                padding: 15px;
            }
            QLabel {
                color: #333333;
            }
        """)
        self.repairs_card.setMinimumHeight(200)
        self.repairs_layout = QVBoxLayout()
        self.repairs_layout.setSpacing(8)
        self.repairs_layout.setContentsMargins(0, 0, 0, 0)
        repairs_title = QLabel("🔧 Today's Repair Dues")
        repairs_title.setStyleSheet("font-size:14px; font-weight:bold; color:#555555;")
        self.repairs_layout.addWidget(repairs_title)
        self.repairs_content_layout = QVBoxLayout()
        self.repairs_content_layout.setSpacing(6)
        self.repairs_content_layout.setContentsMargins(0, 0, 0, 0)
        self.repairs_layout.addLayout(self.repairs_content_layout)
        self.repairs_layout.addStretch()
        self.repairs_card.setLayout(self.repairs_layout)

        cards_container_layout.addWidget(self.birthday_card, 1)
        cards_container_layout.addWidget(self.deliveries_card, 1)
        cards_container_layout.addWidget(self.repairs_card, 1)

        dashboard_layout.addLayout(cards_container_layout)

        self.kpi_layout = QHBoxLayout()
        self.kpi_layout.setContentsMargins(0, 0, 0, 0)
        self.kpi_layout.setSpacing(15)

        self.customer_card = self.create_kpi_card("Total Customers", "0")
        self.order_card = self.create_kpi_card("Total Orders", "0")

        self.kpi_layout.addWidget(self.customer_card, 1)
        self.kpi_layout.addWidget(self.order_card, 1)
        self.kpi_layout.addStretch()

        dashboard_layout.addLayout(self.kpi_layout)
        dashboard_layout.addStretch()

        dashboard_page.setLayout(dashboard_layout)
        self.dashboard_layout = dashboard_layout

        self.customer_page         = CustomerPage()
        self.customer_detail_page  = CustomerDetailPage()
        self.inventory_page        = InventoryPage()
        self.preorder_page         = PreOrderPage(self.username)
        self.orders_page           = OrdersPage()
        self.rate_page             = RatePage()
        self.order_lists_page      = OrderListsPage()
        self.repair_page           = RepairPage()

        reports_page     = QLabel("Reports Coming Soon")
        reports_page.setAlignment(Qt.AlignCenter)

        self.preorder_list_page = PreOrderListPage(self.username, self.preorder_page)
        self.repair_list_page = RepairListPage(self.repair_page)
        self.customer_list_page = CustomerListPage()
        self.stock_details_page = StockDetailsPage(self.inventory_page)
        self.vendor_page = VendorPage()
        self.vendor_list_page = VendorListPage()
        self.billing_page = BillerInfoPage()

        self.nav_buttons = []
        self.page_buttons = {}
        for label, page in (
            ("Dashboard", dashboard_page),
            ("Customers", self.customer_page),
            ("Customer Detail", self.customer_detail_page),
            ("Vendor", self.vendor_page),
            ("Inventory", self.inventory_page),
            ("Stock Details", self.stock_details_page),
            ("Customers List", self.customer_list_page),
            ("Vendor List", self.vendor_list_page),
            ("Pre Orders List", self.preorder_list_page),
            ("Repairs List", self.repair_list_page),
            ("Pre Order", self.preorder_page),
            ("Orders", self.orders_page),
            ("Order Lists", self.order_lists_page),
            ("Repair", self.repair_page),
            ("Reports", reports_page),
            ("Settings", None),
            ("Rates", self.rate_page),
            ("Billing Info", self.billing_page),
        ):
            button = QPushButton(label)
            side_layout.addWidget(button)
            self.nav_buttons.append(button)
            if page is not None:
                self.pages.addWidget(page)
                self.page_buttons[page] = button
                button.clicked.connect(lambda checked=False, page=page: self.navigate_to(page))
        side_layout.addStretch()
        self.page_buttons[dashboard_page].clicked.connect(self.refresh_dashboard)

        self.previous_page_index = self.pages.currentIndex()
        self.pages.currentChanged.connect(self.clear_previous_page_form)

        self.customer_page.open_customer_detail.connect(
            lambda cid: (self.customer_detail_page.load_customer(cid), self.navigate_to(self.customer_detail_page))
        )
        self.customer_list_page.open_customer_detail.connect(
            lambda cid: (self.customer_detail_page.load_customer(cid), self.navigate_to(self.customer_detail_page))
        )
        self.preorder_list_page.edit_requested.connect(lambda _: self.navigate_to(self.preorder_page))
        self.preorder_list_page.inventory_requested.connect(
            lambda _: (self.preorder_list_page.refresh_data(), self.refresh_dashboard())
        )
        self.repair_list_page.edit_requested.connect(self.open_repair_for_edit)
        for changed in (
            self.customer_page.customer_created, self.orders_page.order_created,
            self.order_lists_page.order_deleted, self.preorder_page.preorder_saved,
            self.repair_page.repair_changed, self.repair_list_page.repair_changed,
            self.inventory_page.inventory_changed, self.stock_details_page.inventory_changed,
            self.customer_detail_page.order_changed, self.customer_detail_page.payment_updated,
        ):
            changed.connect(self.refresh_dashboard)

        self.customer_page.customer_created.connect(self.open_order_for_customer)
        self.orders_page.order_created.connect(self.open_invoice_for_order)
        self.order_lists_page.order_edit_requested.connect(self.open_order_for_edit)

        main_layout.addWidget(sidebar)
        main_layout.addWidget(self.pages)

        central.setLayout(main_layout)

        self._update_nav_highlight()

    def navigate_to(self, page):
        self.pages.setCurrentWidget(page)
        self._update_nav_highlight()

    def _update_nav_highlight(self):
        active_button = self.page_buttons.get(self.pages.currentWidget())
        for button in self.nav_buttons:
            button.setProperty("active", button is active_button)
            button.style().unpolish(button)
            button.style().polish(button)

    def clear_previous_page_form(self, index):
        if self.previous_page_index != index:
            previous_page = self.pages.widget(self.previous_page_index)
            clear_form = getattr(previous_page, "clear_form", None)
            if callable(clear_form):
                clear_form()

        self.previous_page_index = index

    def open_order_for_customer(self, customer_id):
        self.navigate_to(self.orders_page)
        self.orders_page.clear_form()
        self.orders_page.select_customer(customer_id)

    def open_invoice_for_order(self, order_id):
        self.navigate_to(self.order_lists_page)
        self.order_lists_page.load_order(order_id)

    def open_order_for_edit(self, order_id):
        self.navigate_to(self.orders_page)
        self.orders_page.load_order_for_edit(order_id)

    def open_repair_for_edit(self, repair_id):
        self.navigate_to(self.repair_page)
        self.repair_page.load_repair_into_form(repair_id)

    def refresh_dashboard(self):
        self.load_dashboard_stats()
        self.refresh_dashboard_sections()

    def refresh_dashboard_sections(self):
        self.refresh_birthday_card()
        self.load_today_deliveries()
        self.load_today_repairs()

    def refresh_birthday_card(self):

        # Clear out any existing rows from the card
        while self.birthday_card_layout.count():
            item = self.birthday_card_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        header = QLabel("🎂 Today's Birthdays")
        header.setStyleSheet("font-size:14px; font-weight:bold; color:#555555;")
        self.birthday_card_layout.addWidget(header)

        customer_db = CustomerDB()
        birthdays = customer_db.get_todays_birthdays()

        if not birthdays:
            empty_lbl = QLabel("No birthdays today.")
            empty_lbl.setStyleSheet("color:#999999;")
            self.birthday_card_layout.addWidget(empty_lbl)
        else:
            for _, name, mobile, birthdate in birthdays:
                entry = QLabel(f"• {name} ({mobile}) — {birthdate}")
                entry.setStyleSheet("color:#444444; font-size:12px;")
                self.birthday_card_layout.addWidget(entry)

        self.birthday_card_layout.addStretch()
        self.birthday_card.setVisible(True)


    def load_today_deliveries(self):
        while self.deliveries_content_layout.count():
            item = self.deliveries_content_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        today = datetime.now().strftime("%Y-%m-%d")
        rows = self.preorder_db.get_preorders()
        matching = [row for row in rows if (row[6] or "") == today]

        if not matching:
            self.deliveries_content_layout.addWidget(QLabel("No deliveries due today."))
            return

        for row in matching:
            preorder_id = row[0]
            customer_name = row[2] or ""
            order_date = row[5] or ""
            expected_delivery_date = row[6] or ""
            product_name = row[3] or ""
            status = row[11] or ""

            entry = QFrame()
            entry.setStyleSheet("""
                QFrame {
                    background: white;
                    border: 1px solid #E2E8F0;
                    border-radius: 6px;
                    padding: 8px;
                }
            """)
            entry_layout = QVBoxLayout(entry)
            entry_layout.setSpacing(4)
            entry_layout.addWidget(QLabel(f"Customer: {customer_name}"))
            entry_layout.addWidget(QLabel(f"Order Date: {order_date}"))
            entry_layout.addWidget(QLabel(f"Product: {product_name}"))
            if status:
                entry_layout.addWidget(QLabel(f"Status: {status}"))
            self.deliveries_content_layout.addWidget(entry)

    def load_today_repairs(self):
        while self.repairs_content_layout.count():
            item = self.repairs_content_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        today = datetime.now().strftime("%Y-%m-%d")
        rows = self.repair_db.get_repairs()
        matching = [row for row in rows if (row[7] or "") == today]

        if not matching:
            self.repairs_content_layout.addWidget(QLabel("No repairs due today."))
            return

        for row in matching:
            repair_id = row[0]
            customer_name = row[2] or ""
            product_name = row[3] or ""
            remark = row[12] or ""
            out_date = row[7] or ""
            status = row[11] or ""

            entry = QFrame()
            entry.setStyleSheet("""
                QFrame {
                    background: white;
                    border: 1px solid #E2E8F0;
                    border-radius: 6px;
                    padding: 8px;
                }
            """)
            entry_layout = QVBoxLayout(entry)
            entry_layout.setSpacing(4)
            entry_layout.addWidget(QLabel(f"Customer: {customer_name}"))
            entry_layout.addWidget(QLabel(f"Item: {product_name}"))
            entry_layout.addWidget(QLabel(f"Details: {remark or '—'}"))
            entry_layout.addWidget(QLabel(f"Out Date: {out_date}"))
            if status:
                entry_layout.addWidget(QLabel(f"Status: {status}"))
            self.repairs_content_layout.addWidget(entry)

    def check_birthday_popup(self):

        customer_db = CustomerDB()

        if customer_db.has_shown_birthday_popup_today():
            return

        birthdays = customer_db.get_todays_birthdays()

        if not birthdays:
            customer_db.mark_birthday_popup_shown_today()
            return

        lines = [
            f"{name} | {mobile} | {birthdate}"
            for _, name, mobile, birthdate in birthdays
        ]

        QMessageBox.information(
            self,
            "Customer Birthday",
            "Today's birthdays:\n\n" + "\n".join(lines)
        )

        customer_db.mark_birthday_popup_shown_today()

    def create_kpi_card(self, title, value):
        frame = QFrame()
        frame.setMinimumHeight(100)
        frame.setMaximumHeight(150)
        frame.setStyleSheet("""
            QFrame {
                background: white;
                border-radius: 8px;
                border: 1px solid #E0E0E0;
                padding: 15px;
            }
            QFrame:hover {
                border: 2px solid #1E88E5;
                box-shadow: 0 2px 8px rgba(30, 136, 229, 0.15);
            }
        """)

        layout = QVBoxLayout(frame)
        layout.setSpacing(10)
        layout.setContentsMargins(0, 0, 0, 0)

        lbl_title = QLabel(title)
        lbl_title.setAlignment(Qt.AlignCenter)
        lbl_title.setStyleSheet("""
            color: #666666;
            font-size: 12px;
            font-weight: 500;
        """)

        lbl_value = QLabel(str(value))
        lbl_value.setAlignment(Qt.AlignCenter)
        lbl_value.setStyleSheet("""
            color: #1E88E5;
            font-size: 32px;
            font-weight: bold;
        """)

        layout.addStretch()
        layout.addWidget(lbl_title)
        layout.addWidget(lbl_value)
        layout.addStretch()

        frame.value_label = lbl_value
        return frame

    def load_dashboard_stats(self):
        if hasattr(self, "customer_card") and hasattr(self, "order_card"):
            self.customer_card.value_label.setText(str(self.db.get_total_customers()))
            self.order_card.value_label.setText(str(self.db.get_total_orders()))
