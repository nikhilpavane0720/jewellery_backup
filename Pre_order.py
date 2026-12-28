import logging

import json

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *

from Pre_order_db import PreOrderDB
from customer_db import CustomerDB
from inventory_db import InventoryDB
from barcode_service import PrintLabelDialog
from vendor_db import VendorDB
from button_styles import style_button, style_buttons, style_dialog_button_box

METAL_OPTIONS = ["Gold", "Silver", "Platinum", "Diamond"]

STATUS_OPTIONS = [
    "Open",
    "Work In Progress",
    "Awaiting Customer Response",
    "Ready for Delivery",
    "Completed",
    "Cancelled",
]

TABLE_VISIBLE_ROWS = 3
EXCHANGE_TABLE_VISIBLE_ROWS = 6
ADJUSTMENT_TABLE_VISIBLE_ROWS = 5


class PreOrderPage(QWidget):
    preorder_saved = pyqtSignal()

    def __init__(self, username="Admin"):
        super().__init__()

        self.username = username or "Admin"

        self.db = PreOrderDB()
        self.vendor_db = VendorDB()
        self.customer_db = CustomerDB()
        self.inventory_db = InventoryDB()

        self.editing_preorder_id = None
        self.item_adjustments = []
        self.order_adjustments = []
        self.exchange_products = []
        self.exchange_final_amt_manually_edited = False
        self.making_charge_value_manually_edited = False
        self.price_edit_source = None

        self.setup_ui()
        self.load_customers()
        self.load_exchange_vendors()

    def setup_ui(self):
        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)

        scroll_content = QWidget()
        main_layout = QVBoxLayout(scroll_content)

        title = QLabel("Pre Order Details")
        title.setStyleSheet("""
            font-size:24px;
            font-weight:bold;
            color:#D4AF37;
        """)

        self.preorder_id = QLineEdit()
        self.preorder_id.setReadOnly(True)

        self.customer = QComboBox()
        self.customer.setMinimumWidth(300)

        refresh_customers_btn = QPushButton("Refresh Customers")
        refresh_customers_btn.clicked.connect(self.load_customers)

        self.product_name = QLineEdit()

        self.metal = QComboBox()
        self.metal.addItems(METAL_OPTIONS)

        self.order_date = QDateEdit()
        self.order_date.setCalendarPopup(True)
        self.order_date.setDisplayFormat("yyyy-MM-dd")
        self.order_date.setDate(QDate.currentDate())

        self.expected_delivery_date = QDateEdit()
        self.expected_delivery_date.setCalendarPopup(True)
        self.expected_delivery_date.setDisplayFormat("yyyy-MM-dd")
        self.expected_delivery_date.setDate(QDate.currentDate())

        self.purity = QLineEdit()
        self.purity.setPlaceholderText("22K / 925")

        self.gross_weight = QLineEdit()
        self.gross_weight.setPlaceholderText("0.00")

        self.net_weight = QLineEdit()
        self.net_weight.setPlaceholderText("0.00")

        self.price_per_gram = QLineEdit()
        self.price_per_gram.setPlaceholderText("0.00")

        self.price = QLineEdit()
        self.price.setPlaceholderText("0.00")

        self.making_charge_percentage = QLineEdit()
        self.making_charge_percentage.setText("0")
        self.making_charge_percentage.setPlaceholderText("0")

        self.making_charge_value = QLineEdit()
        self.making_charge_value.setPlaceholderText("0.00")
        self.making_charge_value.setText("0")

        self.estimated_price = QLineEdit()
        self.estimated_price.setReadOnly(True)
        self.estimated_price.setPlaceholderText("0.00")
        self.estimated_price.setText("0")

        self.advance_amount = QLineEdit()
        self.advance_amount.setPlaceholderText("0.00")
        self.advance_amount.setText("0")

        self.status = QComboBox()
        self.status.addItems(STATUS_OPTIONS)

        self.remarks = QTextEdit()
        self.remarks.setPlaceholderText("Customer requirements")
        self.remarks.setFixedHeight(60)

        self.price_per_gram.textEdited.connect(self.price_per_gram_changed)
        self.price.textEdited.connect(self.price_changed)
        self.price.textChanged.connect(self.update_making_charge_value)
        self.price_per_gram.editingFinished.connect(self.update_price_from_price_per_gram)
        self.price.editingFinished.connect(self.update_price_per_gram_from_price)
        self.net_weight.textChanged.connect(self.update_estimated_price)
        self.price_per_gram.textChanged.connect(self.update_estimated_price)
        self.making_charge_percentage.textChanged.connect(self.making_charge_percentage_changed)
        self.making_charge_value.textEdited.connect(self.making_charge_value_changed)

        left_form = QFormLayout()
        left_form.addRow("Customer", self.customer)
        left_form.addRow("", refresh_customers_btn)
        left_form.addRow("Product Name", self.product_name)
        left_form.addRow("Metal", self.metal)
        left_form.addRow("Purity", self.purity)
        left_form.addRow("Gross Weight", self.gross_weight)
        left_form.addRow("Net Weight", self.net_weight)
        left_form.addRow("Price Per Gram", self.price_per_gram)
        left_form.addRow("Price", self.price)
        left_form.addRow("Making Charge Percentage (%)", self.making_charge_percentage)
        left_form.addRow("Making Charges (Value)", self.making_charge_value)
        left_form.addRow("Estimated Price", self.estimated_price)
        left_form.addRow("Advance Amount", self.advance_amount)
        left_form.addRow("Status", self.status)
        left_form.addRow("Remarks", self.remarks)

        left_widget = QWidget()
        left_widget.setLayout(left_form)

        item_adj_title = QLabel("Item Adjustments")
        item_adj_title.setStyleSheet("font-weight:bold; color:#555555;")
        self.item_adj_table = QTableWidget()
        self.item_adj_table.setColumnCount(3)
        self.item_adj_table.setHorizontalHeaderLabels(["Name", "Type", "Amount"])
        self.item_adj_table.horizontalHeader().setStretchLastSection(True)
        self.item_adj_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.item_adj_table.setSelectionMode(QTableWidget.SingleSelection)
        self.item_adj_table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.item_adj_table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.item_adj_table.setTextElideMode(Qt.ElideNone)
        self.item_adj_table.setMinimumHeight(140)
        item_adj_header = self.item_adj_table.horizontalHeader()
        item_adj_header.setSectionResizeMode(QHeaderView.Interactive)
        self.item_adj_table.setColumnWidth(0, 140)
        self.item_adj_table.setColumnWidth(1, 90)
        self.item_adj_table.setColumnWidth(2, 110)

        add_item_adj_btn = QPushButton("Add Adjustment")
        add_item_adj_btn.clicked.connect(self.add_item_adjustment)
        edit_item_adj_btn = QPushButton("Edit")
        edit_item_adj_btn.clicked.connect(self.edit_item_adjustment)
        delete_item_adj_btn = QPushButton("Delete")
        delete_item_adj_btn.clicked.connect(self.delete_item_adjustment)

        item_adj_btn_layout = QHBoxLayout()
        item_adj_btn_layout.setSpacing(6)
        item_adj_btn_layout.addWidget(add_item_adj_btn)
        item_adj_btn_layout.addWidget(edit_item_adj_btn)
        item_adj_btn_layout.addWidget(delete_item_adj_btn)

        item_adj_btn_widget = QWidget()
        item_adj_btn_widget.setLayout(item_adj_btn_layout)

        item_adj_block_layout = QVBoxLayout()
        item_adj_block_layout.setSpacing(6)
        item_adj_block_layout.setContentsMargins(0, 8, 0, 0)
        item_adj_block_layout.addWidget(item_adj_title)
        item_adj_block_layout.addWidget(self.item_adj_table)
        item_adj_block_layout.addWidget(item_adj_btn_widget)

        item_adj_block_widget = QWidget()
        item_adj_block_widget.setLayout(item_adj_block_layout)

        self.exchange_checkbox = QCheckBox("Exchange Jewellery")
        self.exchange_checkbox.stateChanged.connect(self.toggle_exchange_fields)

        self.exchange_frame = QFrame()
        exchange_layout = QFormLayout()
        self.exchange_product_name = QLineEdit()
        self.exchange_vendor = QComboBox()
        self.exchange_vendor.addItem("Select Vendor", "")
        self.exchange_metal = QComboBox()
        self.exchange_metal.addItems(["Gold", "Silver", "Diamond", "Platinum"])
        self.exchange_gross_weight = QLineEdit()
        self.exchange_weight = QLineEdit()
        self.exchange_rate_per_gram = QLineEdit()
        self.exchange_amount = QLineEdit()
        self.exchange_amount.setReadOnly(True)
        self.exchange_amount.setText("0")
        self.exchange_final_amt = QLineEdit()
        self.exchange_final_amt.setText("0")
        self.exchange_total = QLineEdit()
        self.exchange_total.setReadOnly(True)
        self.exchange_total.setText("0")

        self.exchange_weight.textChanged.connect(self.update_exchange_amount)
        self.exchange_rate_per_gram.textChanged.connect(self.update_exchange_amount)
        self.exchange_final_amt.textEdited.connect(self.exchange_final_amt_changed)

        self.add_exchange_btn = QPushButton("Add Exchange Product")
        self.add_exchange_btn.clicked.connect(self.add_exchange_product)
        self.exchange_table = QTableWidget()
        self.exchange_table.setColumnCount(8)
        self.exchange_table.setHorizontalHeaderLabels([
            "Product Name",
            "Metal",
            "Gross Wt",
            "Net Wt",
            "Rate/gm",
            "Amount",
            "Final Amt",
            "Action",
        ])
        self.exchange_table.horizontalHeader().setStretchLastSection(False)
        self.exchange_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.exchange_table.setSelectionMode(QTableWidget.SingleSelection)
        self.exchange_table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.exchange_table.setTextElideMode(Qt.ElideNone)
        self.exchange_table.setMinimumHeight(180)
        exchange_header = self.exchange_table.horizontalHeader()
        exchange_header.setSectionResizeMode(QHeaderView.Interactive)
        self.exchange_table.setColumnWidth(0, 120)
        self.exchange_table.setColumnWidth(1, 80)
        self.exchange_table.setColumnWidth(2, 80)
        self.exchange_table.setColumnWidth(3, 80)
        self.exchange_table.setColumnWidth(4, 90)
        self.exchange_table.setColumnWidth(5, 90)
        self.exchange_table.setColumnWidth(6, 90)
        self.exchange_table.setColumnWidth(7, 160)

        exchange_layout.addRow("Product Name", self.exchange_product_name)
        exchange_layout.addRow("Vendor Name", self.exchange_vendor)
        exchange_layout.addRow("Metal", self.exchange_metal)
        exchange_layout.addRow("Gross Weight", self.exchange_gross_weight)
        exchange_layout.addRow("Net Weight", self.exchange_weight)
        exchange_layout.addRow("Rate Per Gram", self.exchange_rate_per_gram)
        exchange_layout.addRow("Amount", self.exchange_amount)
        exchange_layout.addRow("Final Amount", self.exchange_final_amt)
        exchange_layout.addRow(self.add_exchange_btn)
        exchange_layout.addRow(self.exchange_table)
        exchange_layout.addRow("Total Exchange", self.exchange_total)
        self.exchange_frame.setLayout(exchange_layout)
        self.exchange_frame.setVisible(False)

        right_layout = QVBoxLayout()
        right_layout.addWidget(self.exchange_checkbox)
        right_layout.addWidget(self.exchange_frame)
        right_layout.addStretch()
        right_widget = QWidget()
        right_widget.setLayout(right_layout)

        top_split = QHBoxLayout()
        top_split.addWidget(left_widget, stretch=1)
        top_split.addWidget(item_adj_block_widget, stretch=1)
        top_split.addWidget(right_widget, stretch=1)

        self.top_split_widget = QWidget()
        self.top_split_widget.setLayout(top_split)

        order_adj_title = QLabel("Order Adjustments")
        order_adj_title.setStyleSheet("font-weight:bold; color:#555555;")
        self.order_adj_table = QTableWidget()
        self.order_adj_table.setColumnCount(3)
        self.order_adj_table.setHorizontalHeaderLabels(["Name", "Type", "Amount"])
        self.order_adj_table.horizontalHeader().setStretchLastSection(True)
        self.order_adj_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.order_adj_table.setSelectionMode(QTableWidget.SingleSelection)
        self.order_adj_table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.order_adj_table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.order_adj_table.setTextElideMode(Qt.ElideNone)
        self.order_adj_table.setMinimumHeight(140)
        order_adj_header = self.order_adj_table.horizontalHeader()
        order_adj_header.setSectionResizeMode(QHeaderView.Interactive)
        self.order_adj_table.setColumnWidth(0, 140)
        self.order_adj_table.setColumnWidth(1, 90)
        self.order_adj_table.setColumnWidth(2, 110)

        add_order_adj_btn = QPushButton("Add Adjustment")
        add_order_adj_btn.clicked.connect(self.add_order_adjustment)
        edit_order_adj_btn = QPushButton("Edit")
        edit_order_adj_btn.clicked.connect(self.edit_order_adjustment)
        delete_order_adj_btn = QPushButton("Delete")
        delete_order_adj_btn.clicked.connect(self.delete_order_adjustment)

        order_adj_btn_layout = QHBoxLayout()
        order_adj_btn_layout.setSpacing(6)
        order_adj_btn_layout.addWidget(add_order_adj_btn)
        order_adj_btn_layout.addWidget(edit_order_adj_btn)
        order_adj_btn_layout.addWidget(delete_order_adj_btn)

        order_adj_btn_widget = QWidget()
        order_adj_btn_widget.setLayout(order_adj_btn_layout)

        order_adj_block_layout = QVBoxLayout()
        order_adj_block_layout.setSpacing(6)
        order_adj_block_layout.addWidget(order_adj_title)
        order_adj_block_layout.addWidget(self.order_adj_table)
        order_adj_block_layout.addWidget(order_adj_btn_widget)

        order_adj_block_widget = QWidget()
        order_adj_block_widget.setLayout(order_adj_block_layout)

        form_layout = QVBoxLayout()
        form_layout.addWidget(self.top_split_widget)
        form_layout.addWidget(order_adj_block_widget)

        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save_preorder)

        update_btn = QPushButton("Update")
        update_btn.clicked.connect(self.update_preorder)

        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.clear_form)

        style_buttons(save_btn, update_btn, clear_btn)

        form_btn_layout = QHBoxLayout()
        form_btn_layout.addWidget(save_btn)
        form_btn_layout.addWidget(update_btn)
        form_btn_layout.addWidget(clear_btn)

        main_layout.addWidget(title)
        main_layout.addLayout(form_layout)
        main_layout.addLayout(form_btn_layout)

        scroll_area.setWidget(scroll_content)
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(scroll_area)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def load_customers(self):
        current_customer_id = self.customer.currentData()

        self.customer.clear()
        self.customer.addItem("Select Customer", None)

        for row in self.customer_db.get_customers():
            customer_id = row[0]
            customer_name = row[1]
            mobile = row[2] if len(row) > 2 else ""
            label = f"{customer_name} ({mobile})" if mobile else customer_name
            self.customer.addItem(label, customer_id)

        if current_customer_id is not None:
            index = self.customer.findData(current_customer_id)
            if index >= 0:
                self.customer.setCurrentIndex(index)

    def load_exchange_vendors(self, selected_vendor=None):
        self.exchange_vendor.blockSignals(True)
        self.exchange_vendor.clear()
        self.exchange_vendor.addItem("Select Vendor", "")
        for vendor in self.vendor_db.get_vendors():
            self.exchange_vendor.addItem(vendor[1], vendor[1])
        if selected_vendor:
            index = self.exchange_vendor.findData(selected_vendor)
            if index >= 0:
                self.exchange_vendor.setCurrentIndex(index)
        self.exchange_vendor.blockSignals(False)

    def _cell_text(self, row, column):
        item = self.table.item(row, column)
        return item.text() if item else ""

    def load_preorders(self):
        if not hasattr(self, "table"):
            return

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
                lambda checked=False, pid=preorder_id: self.load_preorder_into_form(pid)
            )

            if added_to_inventory:
                add_to_inventory_btn = QPushButton("Added")
                add_to_inventory_btn.setEnabled(False)
            else:
                add_to_inventory_btn = QPushButton("Add To Inventory")
                add_to_inventory_btn.clicked.connect(
                    lambda checked=False, pid=preorder_id: self.open_add_to_inventory_dialog(pid)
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

    def _validate_form(self):
        def read_float(field, field_name, default=0):
            value = field.text().strip().replace(",", "")
            if not value:
                return default
            try:
                return float(value)
            except ValueError:
                raise ValueError(f"{field_name} must be a valid number.")

        customer_id = self.customer.currentData()
        if customer_id is None:
            return False, "Please select a customer."

        product_name = self.product_name.text().strip()
        if not product_name:
            return False, "Product name is required."

        try:
            price = read_float(self.price, "Price")
            estimated_price = read_float(self.estimated_price, "Estimated price")
            advance_amount = read_float(self.advance_amount, "Advance amount")
            gross_weight = read_float(self.gross_weight, "Gross Weight")
            net_weight = read_float(self.net_weight, "Net Weight")
            price_per_gram = read_float(self.price_per_gram, "Price per Gram")
            making_charge_percentage = read_float(self.making_charge_percentage, "Making Charge Percentage")
            making_charge_value = read_float(self.making_charge_value, "Making Charge Value")
        except ValueError as e:
            return False, str(e)

        if price < 0 or estimated_price < 0:
            return False, "Price values cannot be negative."

        if advance_amount < 0:
            return False, "Advance amount cannot be negative."
        if advance_amount > estimated_price:
            return False, "Advance amount cannot exceed estimated price."

        if gross_weight < 0 or net_weight < 0:
            return False, "Weight values cannot be negative."
        if price_per_gram < 0:
            return False, "Price per Gram cannot be negative."
        if making_charge_percentage < 0 or making_charge_value < 0:
            return False, "Making charges cannot be negative."

        try:
            exchange_weight = sum(float(product.get("weight", 0) or 0) for product in self.exchange_products)
        except ValueError:
            return False, "Exchange product weight must be a valid number."

        exchange_vendor_name = self.exchange_vendor.currentData() or ""
        if self.exchange_products and not exchange_vendor_name:
            return False, "Please select a vendor for the exchange."

        exchange_gold_weight = sum(
            float(product.get("weight", 0) or 0)
            for product in self.exchange_products
            if str(product.get("metal", "")).strip().lower() == "gold"
        )

        return True, {
            "customer_id": customer_id,
            "product_name": product_name,
            "metal": self.metal.currentText(),
            "order_date": self.order_date.date().toString("yyyy-MM-dd"),
            "expected_delivery_date": self.expected_delivery_date.date().toString("yyyy-MM-dd"),
            "price": price,
            "advance_amount": advance_amount,
            "status": self.status.currentText(),
            "remarks": self.remarks.toPlainText().strip(),
            "purity": self.purity.text().strip(),
            "gross_weight": gross_weight,
            "net_weight": net_weight,
            "price_per_gram": price_per_gram,
            "item_price": price,
            "making_charge_percentage": making_charge_percentage,
            "making_charge_value": making_charge_value,
            "estimated_price": estimated_price,
            "item_adjustments": [dict(item) for item in self.item_adjustments],
            "exchange_metal": ", ".join(
                sorted({product.get("metal", "") for product in self.exchange_products if product.get("metal")})
            ),
            "exchange_purity": self.serialize_exchange_products(self.exchange_products),
            "exchange_weight": exchange_weight,
            "exchange_vendor_name": exchange_vendor_name,
            "exchange_gold_weight": exchange_gold_weight,
            "exchange_price": self.exchange_total_amount(),
            "exchange_rate_per_gram": self.exchange_rate_per_gram_value(),
            "exchange_products": [dict(product) for product in self.exchange_products],
            "order_adjustments": [dict(item) for item in self.order_adjustments],
        }

    # ------------------------------------------------------------------
    # Save / Update / Clear
    # ------------------------------------------------------------------

    def save_preorder(self):
        if self.editing_preorder_id is not None:
            QMessageBox.information(
                self,
                "Update Mode",
                "You are editing an existing pre-order. Use Update or Clear Form.",
            )
            return

        is_valid, result = self._validate_form()
        if not is_valid:
            QMessageBox.warning(self, "Validation Error", result)
            return

        try:
            preorder_id = self.db.add_preorder(changed_by=self.username, **result)
        except Exception as e:
            logging.getLogger(__name__).exception("Page operation failed")
            QMessageBox.warning(self, "Error", f"Could not save pre-order: {str(e)}")
            return

        self.load_preorders()
        self.preorder_saved.emit()
        QMessageBox.information(self, "Success", f"Pre-order saved successfully (ID: {preorder_id}).")
        self.clear_form()

    def update_preorder(self):
        if self.editing_preorder_id is None:
            QMessageBox.warning(
                self,
                "No Record Selected",
                "Double-click (or press Update in the table) on a pre-order record to edit it.",
            )
            return

        is_valid, result = self._validate_form()
        if not is_valid:
            QMessageBox.warning(self, "Validation Error", result)
            return

        try:
            self.db.update_preorder(self.editing_preorder_id, changed_by=self.username, **result)
        except Exception as e:
            logging.getLogger(__name__).exception("Page operation failed")
            QMessageBox.warning(self, "Error", f"Could not update pre-order: {str(e)}")
            return

        self.load_preorders()
        self.preorder_saved.emit()
        QMessageBox.information(self, "Success", "Pre-order updated successfully.")
        self.clear_form()

    def clear_form(self):
        self.editing_preorder_id = None
        self.preorder_id.clear()
        self.customer.setCurrentIndex(0)
        self.product_name.clear()
        self.metal.setCurrentIndex(0)
        self.order_date.setDate(QDate.currentDate())
        self.expected_delivery_date.setDate(QDate.currentDate())
        self.purity.clear()
        self.gross_weight.clear()
        self.net_weight.clear()
        self.price_per_gram.clear()
        self.price.clear()
        self.making_charge_percentage.setText("0")
        self.making_charge_value.setText("0")
        self.estimated_price.setText("0")
        self.advance_amount.setText("0")
        self.status.setCurrentIndex(0)
        self.remarks.clear()
        self.item_adjustments = []
        self.refresh_item_adjustments_table()
        self.order_adjustments = []
        self.refresh_order_adjustments_table()
        self.exchange_checkbox.setChecked(False)
        self.exchange_products = []
        self.exchange_vendor.setCurrentIndex(0)
        self.clear_exchange_inputs()
        self.refresh_exchange_table()
        if hasattr(self, "search_box"):
            self.search_box.clear()
        if hasattr(self, "status_filter"):
            self.status_filter.setCurrentIndex(0)
        if hasattr(self, "table"):
            self.table.clearSelection()

    def row_double_clicked(self, row, column):
        if column == 9:
            return
        preorder_id = int(self._cell_text(row, 0))
        self.load_preorder_into_form(preorder_id)

    @staticmethod
    def calculate_making_charges(price, percentage):
        try:
            price = float(price or 0)
            percentage = float(percentage or 0)
        except ValueError:
            return 0
        return round(price * (percentage / 100), 2)

    def update_estimated_price(self):
        try:
            net_weight = float(self.net_weight.text().strip() or 0)
            price_per_gram = float(self.price_per_gram.text().strip() or 0)
            making_charge_value = float(self.making_charge_value.text().strip() or 0)
        except ValueError:
            self.estimated_price.setText("0")
            return

        estimated_price = round((price_per_gram * net_weight) + making_charge_value, 2)
        self.estimated_price.setText(str(estimated_price))

    def price_per_gram_changed(self):
        self.price_edit_source = "price_per_gram"
        self.update_price_from_price_per_gram()

    def price_changed(self):
        self.price_edit_source = "price"
        self.update_price_per_gram_from_price()

    def update_price_from_price_per_gram(self):
        try:
            price_per_gram = float(self.price_per_gram.text().strip() or 0)
            net_weight = float(self.net_weight.text().strip() or 0)
        except ValueError:
            return

        self.price.setText(str(round(price_per_gram * net_weight, 2)))
        self.update_estimated_price()

    def update_price_per_gram_from_price(self):
        try:
            price = float(self.price.text().strip() or 0)
            net_weight = float(self.net_weight.text().strip() or 0)
        except ValueError:
            return

        if net_weight > 0:
            self.price_per_gram.setText(str(round(price / net_weight, 2)))
        self.update_estimated_price()

    def making_charge_percentage_changed(self):
        self.making_charge_value_manually_edited = False
        self.update_making_charge_value()

    def making_charge_value_changed(self):
        self.making_charge_value_manually_edited = True
        self.update_estimated_price()

    def update_making_charge_value(self):
        if self.making_charge_value_manually_edited:
            return
        self.making_charge_value.setText(str(self.calculate_making_charges(
            self.price.text(),
            self.making_charge_percentage.text(),
        )))
        self.update_estimated_price()

    @staticmethod
    def apply_adjustments(base, adjustments):
        total = float(base or 0)
        for adj in adjustments or []:
            amount = float(adj.get("amount", 0) or 0)
            if adj.get("type") == "ADD":
                total += amount
            else:
                total -= amount
        return round(total, 2)

    def adjustment_dialog(self, title="Adjustment", adjustment=None):
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        form = QFormLayout()

        name_input = QLineEdit(adjustment["name"] if adjustment else "")
        type_input = QComboBox()
        type_input.addItems(["ADD", "SUBTRACT"])
        if adjustment:
            idx = type_input.findText(adjustment["type"])
            if idx >= 0:
                type_input.setCurrentIndex(idx)
        amount_input = QLineEdit(str(adjustment["amount"]) if adjustment else "0")

        form.addRow("Adjustment Name", name_input)
        form.addRow("Type", type_input)
        form.addRow("Amount", amount_input)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        style_dialog_button_box(buttons)

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addWidget(buttons)
        dialog.setLayout(layout)

        if dialog.exec_() != QDialog.Accepted:
            return None

        name = name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Missing Data", "Adjustment name is required.")
            return None

        try:
            amount = float(amount_input.text() or 0)
        except ValueError:
            QMessageBox.warning(self, "Invalid Amount", "Amount must be a valid number.")
            return None

        if amount < 0:
            QMessageBox.warning(self, "Invalid Amount", "Amount cannot be negative.")
            return None

        return {"name": name, "type": type_input.currentText(), "amount": round(amount, 2)}

    def refresh_item_adjustments_table(self):
        self.item_adj_table.setRowCount(len(self.item_adjustments))
        for row, adj in enumerate(self.item_adjustments):
            self.item_adj_table.setItem(row, 0, QTableWidgetItem(adj["name"]))
            self.item_adj_table.setItem(row, 1, QTableWidgetItem(adj["type"]))
            self.item_adj_table.setItem(row, 2, QTableWidgetItem(f"₹ {adj['amount']:.2f}"))

    def refresh_order_adjustments_table(self):
        self.order_adj_table.setRowCount(len(self.order_adjustments))
        for row, adj in enumerate(self.order_adjustments):
            self.order_adj_table.setItem(row, 0, QTableWidgetItem(adj["name"]))
            self.order_adj_table.setItem(row, 1, QTableWidgetItem(adj["type"]))
            self.order_adj_table.setItem(row, 2, QTableWidgetItem(f"₹ {adj['amount']:.2f}"))

    def add_item_adjustment(self):
        adj = self.adjustment_dialog("Add Item Adjustment")
        if not adj:
            return
        self.item_adjustments.append(adj)
        self.refresh_item_adjustments_table()

    def edit_item_adjustment(self):
        row = self.item_adj_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Selection Required", "Please select an adjustment to edit.")
            return
        adj = self.adjustment_dialog("Edit Item Adjustment", self.item_adjustments[row])
        if not adj:
            return
        self.item_adjustments[row] = adj
        self.refresh_item_adjustments_table()

    def delete_item_adjustment(self):
        row = self.item_adj_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Selection Required", "Please select an adjustment to delete.")
            return
        self.item_adjustments.pop(row)
        self.refresh_item_adjustments_table()

    def add_order_adjustment(self):
        adj = self.adjustment_dialog("Add Order Adjustment")
        if not adj:
            return
        self.order_adjustments.append(adj)
        self.refresh_order_adjustments_table()

    def edit_order_adjustment(self):
        row = self.order_adj_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Selection Required", "Please select an adjustment to edit.")
            return
        adj = self.adjustment_dialog("Edit Order Adjustment", self.order_adjustments[row])
        if not adj:
            return
        self.order_adjustments[row] = adj
        self.refresh_order_adjustments_table()

    def delete_order_adjustment(self):
        row = self.order_adj_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Selection Required", "Please select an adjustment to delete.")
            return
        self.order_adjustments.pop(row)
        self.refresh_order_adjustments_table()

    def toggle_exchange_fields(self, state):
        visible = state == Qt.Checked
        self.exchange_frame.setVisible(visible)
        if not visible:
            self.exchange_products = []
            self.clear_exchange_inputs()
            self.refresh_exchange_table()

    def update_exchange_amount(self):
        try:
            weight = float(self.exchange_weight.text() or 0)
            rate_per_gram = float(self.exchange_rate_per_gram.text() or 0)
        except ValueError:
            self.exchange_amount.setText("0")
            if not self.exchange_final_amt_manually_edited:
                self.exchange_final_amt.setText("0")
            return

        exchange_amount = round(weight * rate_per_gram, 2)
        self.exchange_amount.setText(str(exchange_amount))
        if not self.exchange_final_amt_manually_edited:
            self.exchange_final_amt.setText(str(exchange_amount))

    def clear_exchange_inputs(self):
        self.exchange_product_name.clear()
        self.exchange_metal.setCurrentIndex(0)
        self.exchange_gross_weight.clear()
        self.exchange_weight.clear()
        self.exchange_rate_per_gram.clear()
        self.exchange_amount.setText("0")
        self.exchange_final_amt.setText("0")
        self.exchange_final_amt_manually_edited = False
        self.add_exchange_btn.setText("Add Exchange Product")

    def exchange_total_amount(self):
        total = 0.0
        for product in self.exchange_products:
            final_amount = product.get("final_amount", product.get("amount", 0))
            total += float(final_amount or 0)
        return round(total, 2)

    def exchange_rate_per_gram_value(self):
        if not self.exchange_products:
            return 0
        if len(self.exchange_products) == 1:
            return float(self.exchange_products[0].get("exchange_rate_per_gram", 0) or 0)
        return 0

    def serialize_exchange_products(self, products):
        return json.dumps(products) if products else ""

    def refresh_exchange_table(self):
        self.exchange_table.setRowCount(len(self.exchange_products))
        for row, product in enumerate(self.exchange_products):
            self.exchange_table.setItem(row, 0, QTableWidgetItem(product.get("product_name", "")))
            self.exchange_table.setItem(row, 1, QTableWidgetItem(product.get("metal", "")))
            self.exchange_table.setItem(row, 2, QTableWidgetItem(str(product.get("gross_weight", 0))))
            self.exchange_table.setItem(row, 3, QTableWidgetItem(str(product.get("weight", 0))))
            self.exchange_table.setItem(row, 4, QTableWidgetItem(str(product.get("exchange_rate_per_gram", 0))))
            self.exchange_table.setItem(row, 5, QTableWidgetItem(str(product.get("amount", 0))))
            self.exchange_table.setItem(row, 6, QTableWidgetItem(str(product.get("final_amount", product.get("amount", 0)))))

            edit_btn = QPushButton("Edit")
            edit_btn.clicked.connect(lambda checked=False, row_no=row: self.edit_exchange_product(row_no))
            delete_btn = QPushButton("Delete")
            delete_btn.clicked.connect(lambda checked=False, row_no=row: self.delete_exchange_product(row_no))
            style_buttons(edit_btn, delete_btn)

            action_widget = QWidget()
            action_layout = QHBoxLayout()
            action_layout.setContentsMargins(0, 0, 0, 0)
            action_layout.addWidget(edit_btn)
            action_layout.addWidget(delete_btn)
            action_widget.setLayout(action_layout)
            self.exchange_table.setCellWidget(row, 7, action_widget)

        self.exchange_total.setText(str(self.exchange_total_amount()))

    def current_exchange_product(self):
        product_name = self.exchange_product_name.text().strip()
        if not product_name:
            QMessageBox.warning(self, "Missing Data", "Exchange product name is required.")
            return None

        try:
            gross_weight = float(self.exchange_gross_weight.text() or 0)
            weight = float(self.exchange_weight.text() or 0)
            rate_per_gram = float(self.exchange_rate_per_gram.text() or 0)
        except ValueError:
            QMessageBox.warning(self, "Invalid Input", "Weight and Rate Per Gram must be valid numbers.")
            return None

        if gross_weight < 0 or weight < 0 or rate_per_gram < 0:
            QMessageBox.warning(self, "Invalid Input", "Weight and Rate Per Gram cannot be negative.")
            return None

        amount = round(weight * rate_per_gram, 2)
        self.exchange_amount.setText(str(amount))

        try:
            final_amount = float(self.exchange_final_amt.text() or amount)
        except ValueError:
            final_amount = amount

        return {
            "product_name": product_name,
            "metal": self.exchange_metal.currentText(),
            "gross_weight": gross_weight,
            "weight": weight,
            "exchange_rate_per_gram": rate_per_gram,
            "amount": amount,
            "final_amount": final_amount,
        }

    def add_exchange_product(self):
        product = self.current_exchange_product()
        if not product:
            return
        self.exchange_products.append(product)
        self.clear_exchange_inputs()
        self.refresh_exchange_table()

    def edit_exchange_product(self, row):
        if row < 0 or row >= len(self.exchange_products):
            return
        product = self.exchange_products[row]
        self.exchange_product_name.setText(product.get("product_name", ""))
        self.exchange_metal.setCurrentText(product.get("metal", "Gold"))
        self.exchange_gross_weight.setText(str(product.get("gross_weight", 0)))
        self.exchange_weight.setText(str(product.get("weight", 0)))
        self.exchange_rate_per_gram.setText(str(product.get("exchange_rate_per_gram", 0)))
        self.exchange_amount.setText(str(product.get("amount", 0)))
        self.exchange_final_amt.setText(str(product.get("final_amount", product.get("amount", 0))))
        self.exchange_final_amt_manually_edited = round(float(product.get("final_amount", product.get("amount", 0)) or 0), 2) != round(float(product.get("amount", 0) or 0), 2)
        self.add_exchange_btn.setText("Update Exchange Product")

    def delete_exchange_product(self, row):
        if row < 0 or row >= len(self.exchange_products):
            return
        self.exchange_products.pop(row)
        self.clear_exchange_inputs()
        self.refresh_exchange_table()

    def exchange_final_amt_changed(self):
        self.exchange_final_amt_manually_edited = True

    def load_preorder_into_form(self, preorder_id):
        preorder = self.db.get_preorder(preorder_id)
        if not preorder:
            QMessageBox.warning(self, "Not Found", f"Pre-order record {preorder_id} was not found.")
            return

        (
            _id,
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
            exchange_gold_weight,
        ) = preorder

        self.editing_preorder_id = preorder_id
        self.preorder_id.setText(str(preorder_id))

        customer_index = self.customer.findData(customer_id)
        if customer_index >= 0:
            self.customer.setCurrentIndex(customer_index)

        self.product_name.setText(product_name or "")

        metal_index = self.metal.findText(metal or "")
        if metal_index >= 0:
            self.metal.setCurrentIndex(metal_index)

        order_qdate = QDate.fromString(order_date or "", "yyyy-MM-dd")
        if order_qdate.isValid():
            self.order_date.setDate(order_qdate)

        delivery_qdate = QDate.fromString(expected_delivery_date or "", "yyyy-MM-dd")
        if delivery_qdate.isValid():
            self.expected_delivery_date.setDate(delivery_qdate)

        self.purity.setText(str(purity or ""))
        self.gross_weight.setText(str(gross_weight if gross_weight is not None else 0))
        self.net_weight.setText(str(net_weight if net_weight is not None else 0))
        self.price_per_gram.setText(str(price_per_gram if price_per_gram is not None else 0))
        self.price.setText(str(price if price is not None else 0))
        self.making_charge_percentage.setText(str(making_charge_percentage if making_charge_percentage is not None else 0))
        self.making_charge_value.setText(str(making_charge_value if making_charge_value is not None else 0))
        self.estimated_price.setText(str(estimated_price if estimated_price is not None else 0))
        self.advance_amount.setText(str(advance_amount if advance_amount is not None else 0))

        self.item_adjustments = []
        if item_adjustments:
            try:
                self.item_adjustments = json.loads(item_adjustments)
            except (TypeError, ValueError):
                self.item_adjustments = []
        self.refresh_item_adjustments_table()

        self.exchange_checkbox.setChecked(bool(exchange_products) or float(exchange_price or 0) > 0)
        self.load_exchange_vendors(exchange_vendor_name)
        self.exchange_products = []
        if exchange_products:
            try:
                self.exchange_products = json.loads(exchange_products)
            except (TypeError, ValueError):
                self.exchange_products = []
        self.order_adjustments = []
        if order_adjustments:
            try:
                self.order_adjustments = json.loads(order_adjustments)
            except (TypeError, ValueError):
                self.order_adjustments = []
        self.refresh_order_adjustments_table()
        self.refresh_exchange_table()

        status_index = self.status.findText(status or "Open")
        if status_index >= 0:
            self.status.setCurrentIndex(status_index)

        self.remarks.setPlainText(remarks or "")

    # ------------------------------------------------------------------
    # Add To Inventory
    # ------------------------------------------------------------------

    def open_add_to_inventory_dialog(self, preorder_id):
        preorder = self.db.get_preorder(preorder_id)
        if not preorder:
            QMessageBox.warning(self, "Error", "Could not load pre-order record.")
            return

        (
            _id,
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
            _exchange_vendor_name,
            _exchange_gold_weight,
        ) = preorder

        if added_to_inventory:
            QMessageBox.information(
                self,
                "Already Added",
                "This pre-order has already been added to inventory.",
            )
            self.load_preorders()
            return

        if status != "Completed":
            QMessageBox.warning(
                self,
                "Order Not Completed",
                "Order not completed",
            )
            self.load_preorders()
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Add To Inventory — Pre Order {preorder_id}")
        dialog.setMinimumWidth(380)

        layout = QVBoxLayout()

        info_group = QGroupBox("Pre Order Information")
        info_layout = QFormLayout()
        info_layout.addRow("Product:", QLabel(product_name or ""))
        info_layout.addRow("Metal:", QLabel(metal or ""))
        info_layout.addRow("Estimated Price:", QLabel(f"₹ {float(estimated_price if estimated_price is not None else price or 0):,.2f}"))
        info_group.setLayout(info_layout)

        input_group = QGroupBox("Inventory Details")
        input_layout = QFormLayout()

        purity_input = QLineEdit()
        purity_input.setPlaceholderText("e.g. 22K, 925 (Silver)")

        gross_weight_input = QLineEdit()
        gross_weight_input.setPlaceholderText("Gross Weight (g)")

        net_weight_input = QLineEdit()
        net_weight_input.setPlaceholderText("Net Weight (g)")

        price_per_gram_input = QLineEdit()
        price_per_gram_input.setPlaceholderText("Price Per Gram")

        quantity_input = QSpinBox()
        quantity_input.setMinimum(1)
        quantity_input.setMaximum(9999)
        quantity_input.setValue(1)

        total_price_input = QLineEdit()
        total_price_input.setReadOnly(True)
        total_price_input.setText(str(price if price is not None else 0))

        def recalc_total_price():
            try:
                net_wt = float(net_weight_input.text().strip())
            except ValueError:
                net_wt = 0

            try:
                ppg = float(price_per_gram_input.text().strip())
            except ValueError:
                ppg = 0

            total_price_input.setText(f"{round(net_wt * ppg, 2)}")

        net_weight_input.textChanged.connect(recalc_total_price)
        price_per_gram_input.textChanged.connect(recalc_total_price)

        input_layout.addRow("Purity / Carat:", purity_input)
        input_layout.addRow("Gross Weight:", gross_weight_input)
        input_layout.addRow("Net Weight:", net_weight_input)
        input_layout.addRow("Price Per Gram:", price_per_gram_input)
        input_layout.addRow("Quantity:", quantity_input)
        input_layout.addRow("Total Price:", total_price_input)
        input_group.setLayout(input_layout)

        btn_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(dialog.accept)
        btn_box.rejected.connect(dialog.reject)
        style_dialog_button_box(btn_box)

        layout.addWidget(info_group)
        layout.addWidget(input_group)
        layout.addWidget(btn_box)
        dialog.setLayout(layout)

        if dialog.exec_() != QDialog.Accepted:
            return

        try:
            gross_weight = float(gross_weight_input.text().strip())
            net_weight = float(net_weight_input.text().strip())
            price_per_gram = float(price_per_gram_input.text().strip())
            item_price = float(total_price_input.text().strip())
        except ValueError:
            QMessageBox.warning(self, "Invalid Input", "Weight and price must be numeric.")
            return

        quantity = quantity_input.value()
        purity = purity_input.text().strip()

        try:
            self.inventory_db.add_inventory(
                product_name,
                metal,
                purity,
                gross_weight,
                net_weight,
                quantity,
                item_price,
                price_per_gram=price_per_gram,
                customer_id=customer_id,
            )
        except ValueError as e:
            QMessageBox.warning(self, "Invalid Input", str(e))
            return
        except Exception as e:
            logging.getLogger(__name__).exception("Page operation failed")
            QMessageBox.warning(self, "Error", f"Could not add inventory: {str(e)}")
            return

        try:
            self.db.mark_added_to_inventory(preorder_id, changed_by=self.username)
        except Exception:
            logging.getLogger(__name__).exception("Could not mark preorder %s as added", preorder_id)
            QMessageBox.warning(
                self, "Preorder Status",
                "Inventory was saved, but the preorder status could not be updated.",
            )

        inventory_rows = self.inventory_db.get_inventory()
        if inventory_rows:
            latest_row = inventory_rows[0]
            PrintLabelDialog(
                self,
                product_id=latest_row[0],
                weight=latest_row[5],
                quantity=latest_row[9],
                product_name=latest_row[1],
                net_weight=latest_row[6],
                purity=latest_row[4],
            ).exec_()
        else:
            QMessageBox.warning(
                self,
                "Label Unavailable",
                "Inventory was saved, but its details could not be loaded for printing.",
            )

        self.load_preorders()
        if self.editing_preorder_id == preorder_id:
            self.load_preorder_into_form(preorder_id)

    def showEvent(self, event):
        self.load_customers()
        selected_vendor = self.exchange_vendor.currentData()
        self.load_exchange_vendors(selected_vendor)
        self.load_preorders()
        super().showEvent(event)
