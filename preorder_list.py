from PyQt5.QtWidgets import *
from PyQt5.QtCore import *

from Pre_order_db import PreOrderDB
from button_styles import style_buttons


class PreOrderListPage(QWidget):
    edit_requested = pyqtSignal(int)
    inventory_requested = pyqtSignal(int)

    def __init__(self, username="Admin", preorder_page=None):
        super().__init__()

        self.username = username or "Admin"
        self.db = PreOrderDB()
        self.preorder_page = preorder_page

        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)

        title = QLabel("Pre Orders List")
        title.setStyleSheet("""
            font-size:24px;
            font-weight:bold;
            color:#D4AF37;
        """)

        filter_layout = QHBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search by Customer Name, Pre Order ID, or Product Name...")
        self.search_box.textChanged.connect(self.apply_filters)

        self.status_filter = QComboBox()
        self.status_filter.addItems(["All Status", "Open", "Work In Progress", "Awaiting Customer Response", "Ready for Delivery", "Completed", "Cancelled"])
        self.status_filter.currentTextChanged.connect(self.apply_filters)

        filter_layout.addWidget(self.search_box, stretch=3)
        filter_layout.addWidget(self.status_filter, stretch=1)

        self.table = QTableWidget()
        self.table.setColumnCount(10)
        self.table.setHorizontalHeaderLabels([
            "ID",
            "Customer",
            "Product Name",
            "Metal",
            "Expected Delivery",
            "Delivered Date",
            "Estimated Price",
            "Advance",
            "Status",
            "Actions",
        ])
        header = self.table.horizontalHeader()
        header.setStretchLastSection(True)
        for col in range(9):
            header.setSectionResizeMode(col, QHeaderView.ResizeToContents)
        self.table.setWordWrap(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)

        main_layout.addWidget(title)
        main_layout.addLayout(filter_layout)
        main_layout.addWidget(self.table)

    def _cell_text(self, row, column):
        item = self.table.item(row, column)
        return item.text() if item else ""

    def refresh_data(self):
        self.load_data()

    def load_data(self):
        rows = self.db.get_preorders()
        self.table.setRowCount(len(rows))

        for row_no, row in enumerate(rows):
            (
                preorder_id,
                customer_id,
                customer_name,
                product_name,
                metal,
                order_date,
                expected_delivery_date,
                delivered_date,
                price,
                estimated_price,
                advance_amount,
                status,
                remarks,
                created_at,
                updated_at,
                added_to_inventory,
            ) = row

            self.table.setItem(row_no, 0, QTableWidgetItem(str(preorder_id)))
            self.table.setItem(row_no, 1, QTableWidgetItem(str(customer_name or "")))
            self.table.setItem(row_no, 2, QTableWidgetItem(str(product_name or "")))
            self.table.setItem(row_no, 3, QTableWidgetItem(str(metal or "")))
            self.table.setItem(row_no, 4, QTableWidgetItem(str(expected_delivery_date or "")))
            self.table.setItem(row_no, 5, QTableWidgetItem(str(delivered_date or "")))
            display_price = float(estimated_price if estimated_price is not None else price or 0)
            self.table.setItem(row_no, 6, QTableWidgetItem(f"₹ {display_price:.2f}"))
            self.table.setItem(row_no, 7, QTableWidgetItem(f"₹ {float(advance_amount or 0):.2f}"))
            self.table.setItem(row_no, 8, QTableWidgetItem(str(status or "")))

            actions_widget = QWidget()
            actions_layout = QHBoxLayout()
            actions_layout.setContentsMargins(2, 2, 2, 2)
            actions_layout.setSpacing(6)

            update_btn = QPushButton("Update")
            update_btn.clicked.connect(
                lambda checked=False, pid=preorder_id: self.handle_edit_request(pid)
            )

            if added_to_inventory:
                add_to_inventory_btn = QPushButton("Added")
                add_to_inventory_btn.setEnabled(False)
            else:
                add_to_inventory_btn = QPushButton("Add To Inventory")
                add_to_inventory_btn.clicked.connect(
                    lambda checked=False, pid=preorder_id: self.handle_inventory_request(pid)
                )

            style_buttons(update_btn, add_to_inventory_btn)

            actions_layout.addWidget(update_btn)
            actions_layout.addWidget(add_to_inventory_btn)
            actions_widget.setLayout(actions_layout)

            self.table.setCellWidget(row_no, 9, actions_widget)

        for col in range(9):
            self.table.resizeColumnToContents(col)
        self.apply_filters()

    def apply_filters(self):
        search_text = self.search_box.text().strip().lower()
        status_filter = self.status_filter.currentText()

        for row in range(self.table.rowCount()):
            preorder_id = self._cell_text(row, 0).lower()
            customer_name = self._cell_text(row, 1).lower()
            product_name = self._cell_text(row, 2).lower()
            status = self._cell_text(row, 8)

            matches_search = (
                not search_text
                or search_text in preorder_id
                or search_text in customer_name
                or search_text in product_name
            )
            matches_status = (
                status_filter == "All Status"
                or status == status_filter
            )

            self.table.setRowHidden(row, not (matches_search and matches_status))

    def handle_edit_request(self, preorder_id):
        if self.preorder_page is not None:
            self.preorder_page.load_preorder_into_form(preorder_id)
        self.edit_requested.emit(preorder_id)

    def handle_inventory_request(self, preorder_id):
        if self.preorder_page is not None:
            self.preorder_page.open_add_to_inventory_dialog(preorder_id)
        self.inventory_requested.emit(preorder_id)

    def showEvent(self, event):
        self.load_data()
        super().showEvent(event)
