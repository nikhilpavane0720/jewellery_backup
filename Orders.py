import json

from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt, pyqtSignal
from order_db import OrderDB
from button_styles import style_button, style_buttons, style_dialog_button_box
from vendor_db import VendorDB


class OrdersPage(QWidget):

    order_created = pyqtSignal(str)

    TABLE_VISIBLE_ROWS = 3
    EXCHANGE_TABLE_VISIBLE_ROWS = 6
    CART_TABLE_VISIBLE_ROWS = 5
    ORDER_ADJ_TABLE_VISIBLE_ROWS = 5

    def __init__(self):

        super().__init__()

        self.db = OrderDB()
        self.vendor_db = VendorDB()

        self.cart = []
        self.order_adjustments = []
        self.item_adjustments = []
        self.exchange_products = []
        self.selected_barcode = ""
        self.editing_order_id = None
        self.editing_cart_row = None
        self.editing_exchange_row = None
        self.exchange_final_amt_manually_edited = False
        self.price_edit_source = None

        self.setup_ui()

        self.load_customers()
        self.load_products()
        self.load_exchange_vendors()

    def setup_ui(self):

        layout = QVBoxLayout()

        self.title = QLabel("Create Order")
        self.title.setStyleSheet("""
            font-size:24px;
            color:#D4AF37;
            font-weight:bold;
        """)

        self.customer = QComboBox()
        self.customer.currentIndexChanged.connect(self.load_products)
        refresh_btn = QPushButton("↻ Refresh Customers")
        refresh_btn.clicked.connect(self.refresh_customers)

        self.product_select = QComboBox()
        self.product_select.setEditable(True)
        self.product_select.setInsertPolicy(QComboBox.NoInsert)
        self.product_select.setMinimumWidth(360)
        self.product_select.currentIndexChanged.connect(
            self.load_selected_product
        )
        completer = self.product_select.completer()
        if completer:
            completer.setCompletionMode(QCompleter.PopupCompletion)
            completer.setCaseSensitivity(Qt.CaseInsensitive)

        self.product = QLineEdit()
        self.metal = QLineEdit()
        self.purity = QLineEdit()
        self.gross_weight = QLineEdit()
        self.weight = QLineEdit()
        self.price_per_gram = QLineEdit()
        self.price = QLineEdit()

        for field in (self.product, self.metal, self.purity, self.gross_weight, self.weight):
            field.setReadOnly(True)

        self.price_per_gram.textEdited.connect(self.price_per_gram_changed)
        self.price.textEdited.connect(self.price_changed)
        self.price_per_gram.editingFinished.connect(self.update_price_from_price_per_gram)
        self.price.editingFinished.connect(self.update_price_per_gram_from_price)

        self.making_charge_percentage = QLineEdit()
        self.making_charge_percentage.setText("0")
        self.making_charge_percentage.textChanged.connect(
            self.making_charge_percentage_changed
        )

        self.labour = QLineEdit()
        self.labour.setText("0")
        self.labour.textEdited.connect(self.labour_changed)
        self.labour_manually_edited = False

        self.exchange_checkbox = QCheckBox("Exchange Jewellery")
        self.exchange_checkbox.stateChanged.connect(
            self.toggle_exchange_fields
        )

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

        self.exchange_weight.textChanged.connect(
            self.update_exchange_amount
        )
        self.exchange_rate_per_gram.textChanged.connect(
            self.update_exchange_amount
        )
        self.exchange_final_amt.textEdited.connect(
            self.exchange_final_amt_changed
        )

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
            "Action"
        ])
        self.exchange_table.horizontalHeader().setStretchLastSection(False)
        self.exchange_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.exchange_table.setSelectionMode(QTableWidget.SingleSelection)
        self.exchange_table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.exchange_table.setTextElideMode(Qt.ElideNone)

        exchange_header = self.exchange_table.horizontalHeader()
        exchange_header.setSectionResizeMode(QHeaderView.Interactive)
        self.exchange_table.setColumnWidth(0, 120)   # Product Name
        self.exchange_table.setColumnWidth(1, 80)    # Metal
        self.exchange_table.setColumnWidth(2, 80)    # Gross Wt
        self.exchange_table.setColumnWidth(3, 80)    # Net Wt
        self.exchange_table.setColumnWidth(4, 90)    # Rate/gm
        self.exchange_table.setColumnWidth(5, 90)    # Amount
        self.exchange_table.setColumnWidth(6, 90)    # Final Amt
        self.exchange_table.setColumnWidth(7, 160)   # Action

        self.add_btn = QPushButton("Add To Cart")
        self.add_btn.clicked.connect(self.add_to_cart)

        # ── Item Adjustments block (Name / Type / Amount) ──────────────
        # Placed below "Making Charges" in the left column, in a half
        # portion, with Add/Edit/Delete buttons laid out horizontally.
        item_adj_title = QLabel("Item Adjustments")
        item_adj_title.setStyleSheet("font-weight:bold; color:#555555;")

        self.item_adj_table = QTableWidget()
        self.item_adj_table.setColumnCount(3)
        self.item_adj_table.setHorizontalHeaderLabels(["Name", "Type", "Amount"])
        self.item_adj_table.horizontalHeader().setStretchLastSection(True)
        self.item_adj_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.item_adj_table.setSelectionMode(QTableWidget.SingleSelection)
        self.item_adj_table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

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

        # ── Left column: customer through making charges + item adj ───
        left_form = QFormLayout()
        left_form.addRow("Customer", self.customer)
        left_form.addRow(refresh_btn)
        left_form.addRow("Select Product", self.product_select)
        left_form.addRow("Product Name", self.product)
        left_form.addRow("Purity", self.purity)
        left_form.addRow("Metal", self.metal)
        left_form.addRow("Gross Weight", self.gross_weight)
        left_form.addRow("Net Weight", self.weight)
        left_form.addRow("Price Per Gram", self.price_per_gram)
        left_form.addRow("Price", self.price)
        left_form.addRow("Making Charge Percentage (%)", self.making_charge_percentage)
        left_form.addRow("Making Charges", self.labour)
        left_form.addRow(item_adj_block_widget)

        left_widget = QWidget()
        left_widget.setLayout(left_form)

        # ── Right column: exchange jewellery ──────────────────────────
        self.exchange_frame = QFrame()
        exchange_layout = QFormLayout()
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
        top_split.addWidget(right_widget, stretch=1)

        self.top_split_widget = QWidget()
        self.top_split_widget.setLayout(top_split)

        self.add_btn.setMinimumHeight(48)

        self.cart_table = QTableWidget()
        self.cart_table.setColumnCount(11)
        self.cart_table.setHorizontalHeaderLabels([
            "Product",
            "Net Weight",
            "Price",
            "Making Charge %",
            "Making Charges",
            "Purity",
            "Metal",
            "Adjustments",
            "Exchange",
            "Amount",
            "Action"
        ])
        self.cart_table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.cart_table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        cart_header = self.cart_table.horizontalHeader()
        for col in range(10):
            cart_header.setSectionResizeMode(col, QHeaderView.Stretch)
        cart_header.setSectionResizeMode(10, QHeaderView.Fixed)
        self.cart_table.setColumnWidth(10, 170)

        self.total_lbl = QLabel("Total Amount : ₹0")
        self.order_adjustments_summary_lbl = QLabel("Order Adjustments: —")
        self.order_adjustments_summary_lbl.setStyleSheet("color:#333333;")

        order_adj_title = QLabel("Order Adjustments")
        order_adj_title.setStyleSheet("font-weight:bold; color:#555555;")

        self.order_adj_table = QTableWidget()
        self.order_adj_table.setColumnCount(3)
        self.order_adj_table.setHorizontalHeaderLabels(["Name", "Type", "Amount"])
        self.order_adj_table.horizontalHeader().setStretchLastSection(True)
        self.order_adj_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.order_adj_table.setSelectionMode(QTableWidget.SingleSelection)
        self.order_adj_table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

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
        order_adj_block_layout.setContentsMargins(0, 0, 0, 0)
        order_adj_block_layout.addWidget(order_adj_title)
        order_adj_block_layout.addWidget(self.order_adj_table)
        order_adj_block_layout.addWidget(order_adj_btn_widget)

        order_adj_block_widget = QWidget()
        order_adj_block_widget.setLayout(order_adj_block_layout)

        self.final_amount_field = QLineEdit()
        self.final_amount_field.setReadOnly(True)
        self.final_amount_field.setText("0")

        self.paid_amount = QLineEdit()
        self.paid_amount.setText("0")
        self.paid_amount.textChanged.connect(self.update_remaining_amount)

        self.remaining_amount_field = QLineEdit()
        self.remaining_amount_field.setReadOnly(True)
        self.remaining_amount_field.setText("0")

        payment_form = QFormLayout()
        payment_form.addRow("Final Payable Amount", self.final_amount_field)
        payment_form.addRow("Paid Amount", self.paid_amount)
        payment_form.addRow("Remaining Amount", self.remaining_amount_field)

        payment_widget = QWidget()
        payment_widget.setLayout(payment_form)

        bottom_split = QHBoxLayout()
        bottom_split.addWidget(order_adj_block_widget, stretch=1)
        bottom_split.addWidget(payment_widget, stretch=1)

        self.bottom_split_widget = QWidget()
        self.bottom_split_widget.setLayout(bottom_split)

        self.save_btn = QPushButton("Save Order")
        self.save_btn.clicked.connect(self.save_order)

        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.clear_form)

        style_buttons(
            self.add_exchange_btn,
            self.add_btn,
            add_item_adj_btn,
            edit_item_adj_btn,
            delete_item_adj_btn,
            add_order_adj_btn,
            edit_order_adj_btn,
            delete_order_adj_btn,
            self.save_btn,
            clear_btn,
        )

        self._configure_table_scroll_height(
            self.exchange_table, self.EXCHANGE_TABLE_VISIBLE_ROWS
        )
        self._configure_table_scroll_height(
            self.item_adj_table, self.TABLE_VISIBLE_ROWS
        )
        self._configure_table_scroll_height(
            self.cart_table, self.CART_TABLE_VISIBLE_ROWS
        )
        self._configure_table_scroll_height(
            self.order_adj_table, self.ORDER_ADJ_TABLE_VISIBLE_ROWS
        )

        content_widget = QWidget()
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(10)

        content_layout.addWidget(self.title)
        content_layout.addWidget(self.top_split_widget)
        self._reserve_exchange_panel_height()
        content_layout.addWidget(self.add_btn)
        content_layout.addWidget(self.cart_table)
        content_layout.addWidget(self.total_lbl)
        content_layout.addWidget(self.order_adjustments_summary_lbl)
        content_layout.addWidget(self.bottom_split_widget)

        content_widget.setLayout(content_layout)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(content_widget)

        button_bar = QWidget()
        button_bar.setStyleSheet("background: #f8f8f8; border-top: 1px solid #e0e0e0;")
        save_btn_layout = QHBoxLayout(button_bar)
        save_btn_layout.setContentsMargins(10, 8, 10, 8)
        save_btn_layout.setAlignment(Qt.AlignRight)
        save_btn_layout.addWidget(self.save_btn)
        save_btn_layout.addWidget(clear_btn)

        layout.addWidget(scroll_area)
        layout.addWidget(button_bar)
        self.setLayout(layout)

    def _reserve_exchange_panel_height(self):
        was_visible = self.exchange_frame.isVisible()
        self.exchange_frame.setVisible(True)
        self.top_split_widget.adjustSize()
        reserved_height = self.top_split_widget.sizeHint().height()
        self.top_split_widget.setMinimumHeight(reserved_height)
        self.exchange_frame.setVisible(was_visible)

    @staticmethod
    def _configure_table_scroll_height(table, visible_rows=3):
        table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        vheader = table.verticalHeader()
        if vheader.defaultSectionSize() < 34:
            vheader.setDefaultSectionSize(34)
        header = table.horizontalHeader()
        header_height = max(header.height(), header.minimumSectionSize(), 30)
        row_height = vheader.defaultSectionSize()
        frame = table.frameWidth() * 2
        table.setFixedHeight(header_height + (row_height * visible_rows) + frame + 2)

    def load_customers(self):

        self.customer.blockSignals(True)
        self.customer.clear()
        self.customer.addItem("Select Customer", None)

        customers = self.db.get_customers()

        for cid, name in customers:
            self.customer.addItem(name, cid)
        self.customer.blockSignals(False)

    def load_products(self):
        current_barcode = self.selected_barcode
        customer_id = self.customer.currentData()

        self.product_select.blockSignals(True)
        self.product_select.clear()
        self.product_select.addItem("Select Product", None)

        products = self.db.get_available_products(customer_id)

        for item in products:
            barcode, product_name, metal, purity, gross_weight, net_weight, price = item
            label = f"{product_name} - {purity} - {float(net_weight or 0):.2f}g"
            self.product_select.addItem(label, item)

        self.product_select.blockSignals(False)

        if current_barcode:
            for index in range(self.product_select.count()):
                item = self.product_select.itemData(index)
                if item and item[0] == current_barcode:
                    self.product_select.setCurrentIndex(index)
                    return

        self.product_select.setCurrentIndex(0)
        self.clear_product_details()

    def select_customer(self, customer_id):
        self.refresh_customers()
        index = self.customer.findData(customer_id)
        if index >= 0:
            self.customer.setCurrentIndex(index)

    def load_selected_product(self, index):
        item = self.product_select.itemData(index)

        if not item:
            self.clear_product_details()
            return

        self.selected_barcode = item[0]
        self.price_edit_source = None
        self.product.setText(str(item[1]))
        self.metal.setText(str(item[2]))
        self.purity.setText(str(item[3]))
        self.gross_weight.setText(str(item[4]))
        self.weight.setText(str(item[5]))
        self.price.setText(str(item[6]))
        self.update_price_per_gram_from_price()
        self.update_making_charges()

    def clear_product_details(self):
        self.selected_barcode = ""
        self.price_edit_source = None
        self.product.clear()
        self.metal.clear()
        self.purity.clear()
        self.gross_weight.clear()
        self.weight.clear()
        self.price_per_gram.clear()
        self.price.clear()

    def price_per_gram_changed(self):
        self.price_edit_source = "price_per_gram"
        self.update_price_from_price_per_gram()

    def price_changed(self):
        self.price_edit_source = "price"
        self.update_price_per_gram_from_price()

    def update_price_from_price_per_gram(self):
        try:
            price_per_gram = float(self.price_per_gram.text() or 0)
            weight = float(self.weight.text() or 0)
        except ValueError:
            return

        self.price.setText(str(round(price_per_gram * weight, 2)))
        self.update_making_charges()

    def update_price_per_gram_from_price(self):
        try:
            price = float(self.price.text() or 0)
            weight = float(self.weight.text() or 0)
        except ValueError:
            return

        if weight > 0:
            self.price_per_gram.setText(str(round(price / weight, 2)))
        self.update_making_charges()

    def calculate_making_charges(self, price, percentage):
        try:
            price = float(price or 0)
            percentage = float(percentage or 0)
        except ValueError:
            return 0
        return round(price * (percentage / 100), 2)

    def update_making_charges(self):
        if self.labour_manually_edited:
            return

        making_charges = self.calculate_making_charges(
            self.price.text(),
            self.making_charge_percentage.text()
        )
        self.labour.setText(str(making_charges))

    def making_charge_percentage_changed(self):
        self.labour_manually_edited = False
        self.update_making_charges()

    def labour_changed(self):
        self.labour_manually_edited = True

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

    @staticmethod
    def item_base_total(price, labour, exchange_price):
        return round(
            float(price or 0) + float(labour or 0) - float(exchange_price or 0),
            2
        )

    def compute_item_amount(self, item):
        base = self.item_base_total(
            item["price"],
            item["labour"],
            item.get("exchange_price", 0)
        )
        return self.apply_adjustments(base, item.get("adjustments", []))

    def recalculate_cart_amounts(self):
        for item in self.cart:
            item["amount"] = self.compute_item_amount(item)

    def adjustments_summary(self, adjustments):
        if not adjustments:
            return "—"
        return f"{len(adjustments)} adjustment(s)"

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

        return {
            "name": name,
            "type": type_input.currentText(),
            "amount": round(amount, 2)
        }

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
        if self.editing_cart_row is not None and 0 <= self.editing_cart_row < len(self.cart):
            self.cart[self.editing_cart_row]["adjustments"] = [
                dict(a) for a in self.item_adjustments
            ]
            self.recalculate_cart_amounts()
            self.load_cart()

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
        if self.editing_cart_row is not None and 0 <= self.editing_cart_row < len(self.cart):
            self.cart[self.editing_cart_row]["adjustments"] = [
                dict(a) for a in self.item_adjustments
            ]
            self.recalculate_cart_amounts()
            self.load_cart()

    def delete_item_adjustment(self):
        row = self.item_adj_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Selection Required", "Please select an adjustment to delete.")
            return
        self.item_adjustments.pop(row)
        self.refresh_item_adjustments_table()
        if self.editing_cart_row is not None and 0 <= self.editing_cart_row < len(self.cart):
            self.cart[self.editing_cart_row]["adjustments"] = [
                dict(a) for a in self.item_adjustments
            ]
            self.recalculate_cart_amounts()
            self.load_cart()

    def add_order_adjustment(self):
        adj = self.adjustment_dialog("Add Order Adjustment")
        if not adj:
            return
        self.order_adjustments.append(adj)
        self.refresh_order_adjustments_table()
        self.load_cart()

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
        self.load_cart()

    def delete_order_adjustment(self):
        row = self.order_adj_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Selection Required", "Please select an adjustment to delete.")
            return
        self.order_adjustments.pop(row)
        self.refresh_order_adjustments_table()
        self.load_cart()

    def sum_subtract_adjustments(self):
        total = 0.0
        for item in self.cart:
            for adj in item.get("adjustments", []):
                if adj.get("type") == "SUBTRACT":
                    total += float(adj.get("amount", 0) or 0)
        for adj in self.order_adjustments:
            if adj.get("type") == "SUBTRACT":
                total += float(adj.get("amount", 0) or 0)
        return round(total, 2)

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
        self.editing_exchange_row = None
        self.exchange_product_name.clear()
        self.exchange_metal.setCurrentIndex(0)
        self.exchange_gross_weight.clear()
        self.exchange_weight.clear()
        self.exchange_rate_per_gram.clear()
        self.exchange_amount.setText("0")
        self.exchange_final_amt.setText("0")
        self.exchange_final_amt_manually_edited = False
        self.add_exchange_btn.setText("Add Exchange Product")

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

    def exchange_total_amount(self):
        total = 0
        for product in self.exchange_products:
            final_amount = product.get("final_amount", product.get("amount", 0))
            total += float(final_amount or 0)
        return round(total, 2)

    def serialize_exchange_products(self, products):
        if not products:
            return ""

        return "EXCHANGE_PRODUCTS:" + json.dumps(products)

    def deserialize_exchange_products(self, data, exchange_metal, exchange_weight, exchange_price):
        if data and str(data).startswith("EXCHANGE_PRODUCTS:"):
            try:
                products = json.loads(str(data).replace("EXCHANGE_PRODUCTS:", "", 1))
            except (TypeError, ValueError):
                products = []

            return [
                {
                    "product_name": product.get("product_name", ""),
                    "metal": product.get("metal", "Gold"),
                    "gross_weight": float(product.get("gross_weight", 0) or 0),
                    "weight": float(product.get("weight", 0) or 0),
                    "exchange_rate_per_gram": float(product.get("exchange_rate_per_gram", 0) or 0),
                    "amount": float(product.get("amount", 0) or 0),
                    "final_amount": float(product.get("final_amount", product.get("amount", 0)) or 0)
                }
                for product in products
            ]

        exchange_price = float(exchange_price or 0)
        exchange_weight = float(exchange_weight or 0)
        if exchange_price <= 0:
            return []

        rate_per_gram = round(exchange_price / exchange_weight, 2) if exchange_weight > 0 else 0
        return [{
            "product_name": "Exchange Jewellery",
            "metal": exchange_metal or "Gold",
            "gross_weight": 0,
            "weight": exchange_weight,
            "exchange_rate_per_gram": rate_per_gram,
            "amount": exchange_price,
            "final_amount": exchange_price
        }]

    def refresh_exchange_table(self):
        self.exchange_table.setRowCount(len(self.exchange_products))

        for row, product in enumerate(self.exchange_products):
            self.exchange_table.setItem(row, 0, QTableWidgetItem(product.get("product_name", "")))
            self.exchange_table.setItem(row, 1, QTableWidgetItem(product.get("metal", "")))
            self.exchange_table.setItem(row, 2, QTableWidgetItem(str(product.get("gross_weight", 0))))
            self.exchange_table.setItem(row, 3, QTableWidgetItem(str(product.get("weight", 0))))
            self.exchange_table.setItem(row, 4, QTableWidgetItem(str(product.get("exchange_rate_per_gram", 0))))
            self.exchange_table.setItem(row, 5, QTableWidgetItem(str(product.get("amount", 0))))
            self.exchange_table.setItem(row, 6, QTableWidgetItem(
                str(product.get("final_amount", product.get("amount", 0)))
            ))

            edit_btn = QPushButton("Edit")
            edit_btn.clicked.connect(
                lambda checked=False, row_no=row: self.edit_exchange_product(row_no)
            )
            delete_btn = QPushButton("Delete")
            delete_btn.clicked.connect(
                lambda checked=False, row_no=row: self.delete_exchange_product(row_no)
            )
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
            "final_amount": final_amount
        }

    def add_exchange_product(self):
        product = self.current_exchange_product()
        if not product:
            return

        if self.editing_exchange_row is not None and 0 <= self.editing_exchange_row < len(self.exchange_products):
            self.exchange_products[self.editing_exchange_row] = product
        else:
            self.exchange_products.append(product)

        self.clear_exchange_inputs()
        self.refresh_exchange_table()

    def edit_exchange_product(self, row):
        if row < 0 or row >= len(self.exchange_products):
            return

        product = self.exchange_products[row]
        self.editing_exchange_row = row
        self.exchange_product_name.setText(product.get("product_name", ""))
        self.exchange_metal.setCurrentText(product.get("metal", "Gold"))
        self.exchange_gross_weight.setText(str(product.get("gross_weight", 0)))
        self.exchange_weight.setText(str(product.get("weight", 0)))
        self.exchange_rate_per_gram.setText(str(product.get("exchange_rate_per_gram", 0)))

        amount = product.get("amount", 0)
        final_amount = product.get("final_amount", amount)
        self.exchange_amount.setText(str(amount))
        self.exchange_final_amt.setText(str(final_amount))
        self.exchange_final_amt_manually_edited = (
            round(float(final_amount or 0), 2) != round(float(amount or 0), 2)
        )

        self.add_exchange_btn.setText("Update Exchange Product")

    def delete_exchange_product(self, row):
        if row < 0 or row >= len(self.exchange_products):
            return

        self.exchange_products.pop(row)
        self.clear_exchange_inputs()
        self.refresh_exchange_table()

    def build_item_from_form(self):
        if not self.selected_barcode:
            QMessageBox.warning(self, "No Product", "Please select a product first.")
            return None

        if self.price_edit_source == "price_per_gram":
            self.update_price_from_price_per_gram()
        elif self.price_edit_source == "price":
            self.update_price_per_gram_from_price()

        try:
            price = float(self.price.text() or 0)
        except ValueError:
            price = 0

        try:
            weight = float(self.weight.text() or 0)
        except ValueError:
            weight = 0

        try:
            making_charge_percentage = float(self.making_charge_percentage.text() or 0)
        except ValueError:
            making_charge_percentage = 0

        try:
            labour = float(self.labour.text() or 0)
        except ValueError:
            labour = 0

        exchange_price = 0
        exchange_metal = ""
        exchange_purity = ""
        exchange_weight = 0
        exchange_rate_per_gram = 0
        exchange_products = []
        exchange_vendor_name = ""
        exchange_gold_weight = 0

        if self.exchange_checkbox.isChecked():

            exchange_products = [dict(product) for product in self.exchange_products]
            exchange_vendor_name = self.exchange_vendor.currentData() or ""
            if exchange_products and not exchange_vendor_name:
                QMessageBox.warning(
                    self,
                    "Vendor Required",
                    "Please select a vendor for the exchange."
                )
                return None
            exchange_price = self.exchange_total_amount()
            exchange_weight = sum(
                float(product.get("weight", 0) or 0)
                for product in exchange_products
            )
            exchange_gold_weight = sum(
                float(product.get("weight", 0) or 0)
                for product in exchange_products
                if str(product.get("metal", "")).strip().lower() == "gold"
            )
            metals = []
            for product in exchange_products:
                metal = product.get("metal", "")
                if metal and metal not in metals:
                    metals.append(metal)
            exchange_metal = ", ".join(metals)
            exchange_purity = self.serialize_exchange_products(exchange_products)
            if len(exchange_products) == 1:
                exchange_rate_per_gram = exchange_products[0].get("exchange_rate_per_gram", 0)

        adjustments = [dict(a) for a in self.item_adjustments]
        base_total = self.item_base_total(price, labour, exchange_price)
        amount = self.apply_adjustments(base_total, adjustments)

        return {
            "barcode"        : self.selected_barcode,
            "product"        : self.product.text(),
            "metal"          : self.metal.text(),
            "purity"         : self.purity.text(),
            "weight"         : weight,
            "price_per_gram" : self.price_per_gram.text(),
            "price"          : price,
            "labour"         : labour,
            "making_charge_percentage": making_charge_percentage,
            "adjustments"    : adjustments,
            "exchange_metal" : exchange_metal,
            "exchange_purity": exchange_purity,
            "exchange_weight": exchange_weight,
            "exchange_vendor_name": exchange_vendor_name,
            "exchange_gold_weight": exchange_gold_weight,
            "exchange_price" : exchange_price,
            "exchange_rate_per_gram": exchange_rate_per_gram,
            "exchange_products": exchange_products,
            "amount"         : amount
        }

    def add_to_cart(self):
        item = self.build_item_from_form()
        if not item:
            return

        if self.editing_cart_row is not None and 0 <= self.editing_cart_row < len(self.cart):
            self.cart[self.editing_cart_row] = item
            self.editing_cart_row = None
        else:
            self.cart.append(item)

        self.load_cart()
        self.clear_item_fields()

    def load_cart(self):

        self.cart_table.setRowCount(len(self.cart))

        self.recalculate_cart_amounts()
        subtotal = 0

        for row, item in enumerate(self.cart):

            self.cart_table.setItem(row, 0, QTableWidgetItem(item["product"]))
            self.cart_table.setItem(row, 1, QTableWidgetItem(str(item["weight"])))
            self.cart_table.setItem(row, 2, QTableWidgetItem(str(item["price"])))
            self.cart_table.setItem(row, 3, QTableWidgetItem(str(item.get("making_charge_percentage", 0))))
            self.cart_table.setItem(row, 4, QTableWidgetItem(str(item["labour"])))
            self.cart_table.setItem(row, 5, QTableWidgetItem(item.get("purity", "")))
            self.cart_table.setItem(row, 6, QTableWidgetItem(item["metal"]))
            self.cart_table.setItem(row, 7, QTableWidgetItem(self.adjustments_summary(item.get("adjustments", []))))
            self.cart_table.setItem(row, 8, QTableWidgetItem(str(item.get("exchange_price", 0))))
            self.cart_table.setItem(row, 9, QTableWidgetItem(str(item["amount"])))

            edit_btn = QPushButton("Edit")
            edit_btn.clicked.connect(
                lambda checked=False, row_no=row: self.edit_cart_item(row_no)
            )
            adj_btn = QPushButton("Adjustments")
            adj_btn.clicked.connect(
                lambda checked=False, row_no=row: self.manage_cart_item_adjustments(row_no)
            )
            style_buttons(edit_btn, adj_btn)

            action_widget = QWidget()
            action_layout = QHBoxLayout()
            action_layout.setContentsMargins(4, 2, 4, 2)
            action_layout.setSpacing(6)
            action_layout.addWidget(edit_btn)
            action_layout.addWidget(adj_btn)
            action_widget.setLayout(action_layout)
            self.cart_table.setCellWidget(row, 10, action_widget)

            subtotal += item["amount"]

        subtotal = round(subtotal, 2)
        final_total = self.apply_adjustments(subtotal, self.order_adjustments)

        self.total_lbl.setText(f"Total Amount : ₹{subtotal}")

        if self.order_adjustments:
            parts = []
            for adj in self.order_adjustments:
                prefix = "+" if adj.get("type") == "ADD" else "-"
                parts.append(f"{prefix} {adj['name']} ₹{adj['amount']:.2f}")
            self.order_adjustments_summary_lbl.setText(f"Order Adjustments: {', '.join(parts)}")
        else:
            self.order_adjustments_summary_lbl.setText("Order Adjustments: —")

        self.final_amount_field.setText(str(final_total))
        self.update_remaining_amount()

    def manage_cart_item_adjustments(self, row):
        if row < 0 or row >= len(self.cart):
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Adjustments - {self.cart[row]['product']}")
        layout = QVBoxLayout()

        table = QTableWidget()
        table.setColumnCount(3)
        table.setHorizontalHeaderLabels(["Name", "Type", "Amount"])
        table.horizontalHeader().setStretchLastSection(True)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setSelectionMode(QTableWidget.SingleSelection)

        working = [dict(a) for a in self.cart[row].get("adjustments", [])]

        def refresh_table():
            table.setRowCount(len(working))
            for r, adj in enumerate(working):
                table.setItem(r, 0, QTableWidgetItem(adj["name"]))
                table.setItem(r, 1, QTableWidgetItem(adj["type"]))
                table.setItem(r, 2, QTableWidgetItem(f"₹ {adj['amount']:.2f}"))

        refresh_table()

        btn_layout = QHBoxLayout()
        add_btn = QPushButton("Add")
        edit_btn = QPushButton("Edit")
        delete_btn = QPushButton("Delete")

        def add_adj():
            adj = self.adjustment_dialog("Add Item Adjustment")
            if adj:
                working.append(adj)
                refresh_table()

        def edit_adj():
            selected = table.currentRow()
            if selected < 0:
                return
            adj = self.adjustment_dialog("Edit Item Adjustment", working[selected])
            if adj:
                working[selected] = adj
                refresh_table()

        def delete_adj():
            selected = table.currentRow()
            if selected < 0:
                return
            working.pop(selected)
            refresh_table()

        add_btn.clicked.connect(add_adj)
        edit_btn.clicked.connect(edit_adj)
        delete_btn.clicked.connect(delete_adj)
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(edit_btn)
        btn_layout.addWidget(delete_btn)
        style_buttons(add_btn, edit_btn, delete_btn)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        style_dialog_button_box(buttons)

        layout.addWidget(table)
        layout.addLayout(btn_layout)
        layout.addWidget(buttons)
        dialog.setLayout(layout)

        if dialog.exec_() == QDialog.Accepted:
            self.cart[row]["adjustments"] = working
            self.cart[row]["amount"] = self.compute_item_amount(self.cart[row])
            self.load_cart()

    def update_remaining_amount(self):
        try:
            final_amount = float(self.final_amount_field.text() or 0)
        except ValueError:
            final_amount = 0

        try:
            paid_amount = float(self.paid_amount.text() or 0)
        except ValueError:
            paid_amount = 0

        remaining_amount = round(final_amount - paid_amount, 2)
        self.remaining_amount_field.setText(str(remaining_amount))

    def edit_cart_item(self, row):
        if row < 0 or row >= len(self.cart):
            return

        if self.editing_order_id and self.editing_cart_row is not None:
            current_item = self.build_item_from_form()
            if not current_item:
                return
            self.cart[self.editing_cart_row] = current_item

        self.load_cart_item_to_fields(row)
        self.load_cart()

    def load_cart_item_to_fields(self, row):
        if row < 0 or row >= len(self.cart):
            return

        item = self.cart[row]
        self.editing_cart_row = row
        self.selected_barcode = item["barcode"]
        self.price_edit_source = None
        self.product.setText(str(item["product"]))
        self.metal.setText(str(item["metal"]))
        self.purity.setText(str(item.get("purity", "")))
        self.gross_weight.clear()
        self.weight.setText(str(item["weight"]))
        self.price.setText(str(item["price"]))
        self.price_per_gram.setText(str(item.get("price_per_gram", "")))
        if not self.price_per_gram.text():
            self.update_price_per_gram_from_price()
        self.making_charge_percentage.setText(str(item.get("making_charge_percentage", 0)))
        self.labour.setText(str(item.get("labour", 0)))
        self.labour_manually_edited = False
        self.item_adjustments = [dict(a) for a in item.get("adjustments", [])]
        self.refresh_item_adjustments_table()

        exchange_price = float(item.get("exchange_price", 0) or 0)
        exchange_products = [
            dict(product) for product in item.get("exchange_products", [])
        ]
        if not exchange_products:
            exchange_products = self.deserialize_exchange_products(
                item.get("exchange_purity", ""),
                item.get("exchange_metal", ""),
                item.get("exchange_weight", 0),
                exchange_price
            )

        self.exchange_checkbox.setChecked(bool(exchange_products) or exchange_price > 0)
        self.exchange_products = exchange_products
        self.load_exchange_vendors(item.get("exchange_vendor_name", ""))
        self.clear_exchange_inputs()
        self.refresh_exchange_table()

    def save_order(self):

        if self.editing_order_id and self.editing_cart_row is not None:
            item = self.build_item_from_form()
            if not item:
                return
            self.cart[self.editing_cart_row] = item
            self.load_cart()

        if not self.cart:
            QMessageBox.warning(self, "Empty Cart", "Please add items to cart first.")
            return

        customer_id = self.customer.currentData()

        if not customer_id:
            QMessageBox.warning(self, "No Customer", "Please select a customer first.")
            return

        subtotal = sum(item["amount"] for item in self.cart)
        discount_total = self.sum_subtract_adjustments()
        exchange_total = sum(
            item.get("exchange_price", 0)
            for item in self.cart
        )
        final_amount = self.apply_adjustments(subtotal, self.order_adjustments)

        try:
            paid_amount = float(self.paid_amount.text() or 0)
        except ValueError:
            QMessageBox.warning(self, "Invalid Input", "Paid Amount must be a valid number.")
            return

        if paid_amount < 0:
            QMessageBox.warning(self, "Invalid Paid Amount", "Paid Amount cannot be negative.")
            return

        if paid_amount > final_amount:
            QMessageBox.warning(
                self,
                "Invalid Paid Amount",
                "Paid Amount cannot be greater than Final Amount."
            )
            return

        remaining_amount = round(final_amount - paid_amount, 2)

        try:
            if self.editing_order_id:
                confirm = QMessageBox.question(
                    self,
                    "Confirm Update",
                    f"Update order {self.editing_order_id}?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )

                if confirm != QMessageBox.Yes:
                    return

                order_id = self.db.save_updated_order(
                    self.editing_order_id,
                    customer_id,
                    self.cart,
                    subtotal,
                    discount_total,
                    exchange_total,
                    final_amount,
                    paid_amount,
                    remaining_amount,
                    self.order_adjustments
                )
            else:
                order_id = self.db.save_order(
                    customer_id,
                    self.cart,
                    subtotal,
                    discount_total,
                    exchange_total,
                    final_amount,
                    paid_amount,
                    remaining_amount,
                    self.order_adjustments
                )
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not save order: {str(e)}")
            return

        QMessageBox.information(
            self,
            "Success",
            f"Order {'Updated' if self.editing_order_id else 'Saved'}\n{order_id}"
        )

        self.clear_form()
        self.order_created.emit(order_id)

    def load_order_for_edit(self, order_id):
        order = self.db.get_order_for_edit(order_id)
        items = self.db.get_order_items_for_edit(order_id)

        if not order:
            QMessageBox.warning(self, "Error", "Unable to load selected order.")
            return

        self.clear_form()
        self.editing_order_id = str(order_id)
        self.editing_cart_row = None
        self.title.setText(f"Edit Order - {order_id}")
        self.save_btn.setText("Update Order")
        self.add_btn.setVisible(False)
        self.select_customer(order[1])

        self.cart = []
        cart_adjustments = self.db.get_cart_adjustments_by_order(order_id)
        order_adjustments = self.db.get_order_adjustments(order_id)

        for item in items:
            product_id = item[3]
            item_id = item[0]
            weight = float(item[7] or 0)
            price = float(item[8] or 0)
            price_per_gram = round(price / weight, 2) if weight > 0 else 0
            saved_labour = float(item[9] or 0)
            making_charge_percentage = float(item[16] or 0) if len(item) > 16 else 0
            if making_charge_percentage == 0 and saved_labour > 0 and price > 0:
                making_charge_percentage = round((saved_labour / price) * 100, 4)
            labour = saved_labour
            exchange_price = float(item[14] or 0)
            exchange_products = self.deserialize_exchange_products(
                item[12] or "",
                item[11] or "",
                item[13] or 0,
                exchange_price
            )
            exchange_rate_per_gram = 0
            if len(exchange_products) == 1:
                exchange_rate_per_gram = exchange_products[0].get("exchange_rate_per_gram", 0)

            adjustments = [dict(a) for a in cart_adjustments.get(item_id, [])]
            saved_discount = float(item[10] or 0)
            if saved_discount > 0 and not adjustments:
                adjustments.append({
                    "name": "Discount",
                    "type": "SUBTRACT",
                    "amount": saved_discount
                })

            cart_item = {
                "barcode"        : product_id,
                "product"        : item[4],
                "metal"          : item[5],
                "purity"         : item[6],
                "weight"         : weight,
                "price_per_gram" : price_per_gram,
                "price"          : price,
                "labour"         : labour,
                "making_charge_percentage": making_charge_percentage,
                "adjustments"    : adjustments,
                "exchange_metal" : item[11] or "",
                "exchange_purity": item[12] or "",
                "exchange_weight": float(item[13] or 0),
                "exchange_price" : exchange_price,
                "exchange_rate_per_gram": exchange_rate_per_gram,
                "exchange_products": exchange_products,
                "exchange_vendor_name": (item[17] or "") if len(item) > 17 else "",
                "exchange_gold_weight": float(item[18] or 0) if len(item) > 18 else 0,
            }
            cart_item["amount"] = self.compute_item_amount(cart_item)
            self.cart.append(cart_item)

        self.order_adjustments = [dict(a) for a in order_adjustments]
        if not self.order_adjustments and float(order[3] or 0) > 0:
            self.order_adjustments = [{
                "name": "Discount",
                "type": "SUBTRACT",
                "amount": float(order[3] or 0)
            }]
        self.refresh_order_adjustments_table()

        self.load_cart()
        if self.cart:
            self.load_cart_item_to_fields(0)

        self.paid_amount.setText(str(float(order[7] or 0)))
        self.update_remaining_amount()

    def refresh_customers(self):
        self.load_customers()

    def clear_item_fields(self):
        self.editing_cart_row = None
        self.product_select.setCurrentIndex(0)
        self.clear_product_details()
        self.making_charge_percentage.setText("0")
        self.update_making_charges()
        self.item_adjustments = []
        self.refresh_item_adjustments_table()
        self.exchange_checkbox.setChecked(False)
        self.exchange_products = []
        self.exchange_vendor.setCurrentIndex(0)
        self.clear_exchange_inputs()
        self.refresh_exchange_table()

    def clear_form(self):
        self.editing_order_id = None
        self.editing_cart_row = None
        self.title.setText("Create Order")
        self.save_btn.setText("Save Order")
        self.add_btn.setVisible(True)
        self.customer.setCurrentIndex(0)
        self.clear_item_fields()
        self.load_products()
        self.cart.clear()
        self.order_adjustments = []
        self.refresh_order_adjustments_table()
        self.load_cart()
        self.cart_table.clearSelection()
        self.paid_amount.setText("0")
        self.update_remaining_amount()

    def showEvent(self, event):
        current_customer = self.customer.currentData()
        self.refresh_customers()
        self.load_products()
        current_vendor = self.exchange_vendor.currentData()
        self.load_exchange_vendors(current_vendor)
        if current_customer:
            index = self.customer.findData(current_customer)
            if index >= 0:
                self.customer.setCurrentIndex(index)
        super().showEvent(event)


    def exchange_final_amt_changed(self):
        self.exchange_final_amt_manually_edited = True