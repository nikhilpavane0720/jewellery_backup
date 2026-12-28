from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import QRegExpValidator

from customer_db import CustomerDB
from order_db import OrderDB
from button_styles import style_button, style_buttons, style_dialog_button_box


class CustomerDetailPage(QWidget):
    order_changed = pyqtSignal()
    payment_updated = pyqtSignal()

    def __init__(self):
        super().__init__()

        self.customer_db = CustomerDB()
        self.order_db = OrderDB()
        self.customer_id = None

        self.setup_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout()

        title = QLabel("Customer Detail")
        title.setStyleSheet("font-size:24px; font-weight:bold; color:#D4AF37;")

        # Customer info form
        form_layout = QFormLayout()

        self.name = QLineEdit()
        self.mobile = QLineEdit()
        self.mobile.setValidator(QRegExpValidator(QRegExp(r"\d{0,10}"), self))
        self.address = QTextEdit()

        self.birthdate = QDateEdit()
        self.birthdate.setCalendarPopup(True)
        self.birthdate.setDisplayFormat("yyyy-MM-dd")
        self.birthdate.setDate(QDate.currentDate())

        form_layout.addRow("Customer Name", self.name)
        form_layout.addRow("Mobile", self.mobile)
        form_layout.addRow("Address", self.address)
        form_layout.addRow("Birthdate", self.birthdate)

        self.outstanding_balance = QLineEdit()
        self.outstanding_balance.setReadOnly(True)
        self.outstanding_balance.setText("₹ 0.00")
        form_layout.addRow("Outstanding Balance", self.outstanding_balance)

        customer_btn_layout = QHBoxLayout()

        update_customer_btn = QPushButton("Update Customer")
        update_customer_btn.clicked.connect(self.update_customer)

        delete_customer_btn = QPushButton("Delete Customer")
        delete_customer_btn.clicked.connect(self.delete_customer)

        clear_customer_btn = QPushButton("Clear")
        clear_customer_btn.clicked.connect(self.clear_form)

        customer_btn_layout.addWidget(update_customer_btn)
        customer_btn_layout.addWidget(delete_customer_btn)
        customer_btn_layout.addWidget(clear_customer_btn)
        style_buttons(update_customer_btn, delete_customer_btn, clear_customer_btn)

        # Orders table
        orders_title = QLabel("Orders")
        orders_title.setStyleSheet("font-size:18px; font-weight:bold; color:#D4AF37;")

        self.orders_table = QTableWidget()
        self.orders_table.setColumnCount(7)
        self.orders_table.setHorizontalHeaderLabels([
            "Order ID",
            "Products",
            "Total Amount",
            "Paid Amount",
            "Remaining Amount",
            "Status",
            "Update Payment"
        ])
        header = self.orders_table.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.orders_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.orders_table.setSelectionMode(QTableWidget.SingleSelection)
        self.orders_table.setWordWrap(True)

        order_btn_layout = QHBoxLayout()

        edit_order_btn = QPushButton("Edit Order")
        edit_order_btn.clicked.connect(self.edit_order)

        delete_order_btn = QPushButton("Delete Order")
        delete_order_btn.clicked.connect(self.delete_order)

        order_btn_layout.addWidget(edit_order_btn)
        order_btn_layout.addWidget(delete_order_btn)
        style_buttons(edit_order_btn, delete_order_btn)

       # ── STEP 6: Payment History section ─────────────────────────────
        payment_history_title = QLabel("Payment History")
        payment_history_title.setStyleSheet(
            "font-size:16px; font-weight:bold; color:#D4AF37;"
        )

        self.payment_history_table = QTableWidget()
        self.payment_history_table.setColumnCount(4)
        self.payment_history_table.setHorizontalHeaderLabels([
            "Payment ID",
            "Date & Time",
            "Amount",
            "Remarks"
        ])
        self.payment_history_table.horizontalHeader().setStretchLastSection(True)
        self.payment_history_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.payment_history_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.payment_history_table.setFixedHeight(160)

        # Wire: clicking an order row loads its payment history
        self.orders_table.cellClicked.connect(self.on_order_row_clicked)
        # ────────────────────────────────────────────────────────────────

        main_layout.addWidget(title)
        main_layout.addLayout(form_layout)
        main_layout.addLayout(customer_btn_layout)
        main_layout.addWidget(orders_title)
        main_layout.addWidget(self.orders_table)
        main_layout.addLayout(order_btn_layout)
        main_layout.addWidget(payment_history_title)               # ← NEW
        main_layout.addWidget(self.payment_history_table)          # ← NEW

        self.setLayout(main_layout)

    def load_customer(self, customer_id):
        self.customer_id = customer_id

        customer = self.customer_db.get_customer(customer_id)
        if not customer:
            QMessageBox.warning(self, "Error", "Customer not found.")
            return

        self.name.setText(str(customer[1]))
        self.mobile.setText(str(customer[2] or ""))
        self.address.setPlainText(str(customer[3]) if customer[3] else "")

        birthdate_str = customer[5] if len(customer) > 5 else None
        if birthdate_str:
            parsed = QDate.fromString(birthdate_str, "yyyy-MM-dd")
            if parsed.isValid():
                self.birthdate.setDate(parsed)
            else:
                self.birthdate.setDate(QDate.currentDate())
        else:
            self.birthdate.setDate(QDate.currentDate())

        outstanding = self.order_db.get_customer_outstanding_total(customer_id)
        self.outstanding_balance.setText(f"₹ {outstanding:.2f}")

        self.load_orders()

    def load_orders(self):
        if self.customer_id is None:
            return

        rows = self.order_db.get_orders_by_customer(self.customer_id)
        self.orders_table.setRowCount(len(rows))

        for row_no, row in enumerate(rows):
            order_id         = row[0]
            final_amount     = row[5]
            payment_status   = row[6]
            paid_amount      = row[7] if len(row) > 7 else 0
            remaining_amount = row[8] if len(row) > 8 else 0
            product_names     = self.get_order_product_names(order_id)
            display_status    = self.get_display_payment_status(
                paid_amount,
                remaining_amount,
                payment_status
            )

            self.orders_table.setItem(row_no, 0, QTableWidgetItem(str(order_id)))
            self.orders_table.setItem(row_no, 1, QTableWidgetItem(self.format_product_names(product_names)))
            self.orders_table.setItem(row_no, 2, QTableWidgetItem(f"₹ {float(final_amount or 0):.2f}"))
            self.orders_table.setItem(row_no, 3, QTableWidgetItem(f"₹ {float(paid_amount or 0):.2f}"))
            self.orders_table.setItem(row_no, 4, QTableWidgetItem(f"₹ {float(remaining_amount or 0):.2f}"))
            self.orders_table.setItem(row_no, 5, QTableWidgetItem(str(display_status)))

            # ── STEP 8: Update Payment button ────────────────────────────
            update_btn = QPushButton("Update Payment")
            update_btn.clicked.connect(
                lambda checked=False, oid=order_id: self.open_payment_dialog(oid)
            )
            style_button(update_btn)
            self.orders_table.setCellWidget(row_no, 6, update_btn)
            # ─────────────────────────────────────────────────────────────

        self.orders_table.resizeRowsToContents()

        outstanding = self.order_db.get_customer_outstanding_total(self.customer_id)
        self.outstanding_balance.setText(f"₹ {outstanding:.2f}")

    def update_customer(self):
        if self.customer_id is None:
            return

        name = self.name.text().strip()
        mobile = self.mobile.text().strip()
        address = self.address.toPlainText().strip()

        if not name:
            QMessageBox.warning(self, "Missing Data", "Name is required.")
            return

        is_valid, message = self.customer_db.validate_contact_number(mobile)
        if not is_valid:
            QMessageBox.warning(self, "Invalid Contact Number", message)
            return

        try:
            self.customer_db.update_customer(
                self.customer_id,
                name,
                mobile,
                address,
                self.birthdate.date().toString("yyyy-MM-dd")
            )
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not update customer: {str(e)}")
            return

        QMessageBox.information(self, "Updated", "Customer details updated successfully.")
        self.clear_form()

    def delete_customer(self):
        if self.customer_id is None:
            return

        confirm = QMessageBox.question(
            self,
            "Confirm Delete",
            "Are you sure you want to delete this customer? This cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if confirm == QMessageBox.Yes:
            self.customer_db.delete_customer(self.customer_id)
            QMessageBox.information(self, "Deleted", "Customer deleted successfully.")
            self.clear_form()

    def clear_form(self):
        self.customer_id = None
        self.name.clear()
        self.mobile.clear()
        self.address.clear()
        self.birthdate.setDate(QDate.currentDate())
        self.outstanding_balance.setText("₹ 0.00")
        self.orders_table.setRowCount(0)
        self.orders_table.clearSelection()
        self.payment_history_table.setRowCount(0)                  # ← NEW

    def edit_order(self):
        selected_row = self.orders_table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Selection Required", "Please select an order to edit.")
            return

        order_id = self.orders_table.item(selected_row, 0).text()
        order = self.order_db.get_order(order_id)
        if not order:
            QMessageBox.warning(self, "Error", "Unable to load order.")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Edit Order - {order_id}")
        form = QFormLayout()

        subtotal_input = QLineEdit(str(order[3]))
        discount_input = QLineEdit(str(order[4]))
        exchange_input = QLineEdit(str(order[5]))
        final_input = QLineEdit(str(order[6]))
        status_input = QComboBox()
        status_input.addItems(["PAID", "PENDING", "PARTIAL", "CANCELLED"])

        current_status = self.orders_table.item(selected_row, 5).text()
        idx = status_input.findText(current_status)
        if idx >= 0:
            status_input.setCurrentIndex(idx)

        form.addRow("Subtotal", subtotal_input)
        form.addRow("Discount", discount_input)
        form.addRow("Exchange Value", exchange_input)
        form.addRow("Final Amount", final_input)
        form.addRow("Payment Status", status_input)

        btn_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(dialog.accept)
        btn_box.rejected.connect(dialog.reject)

        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(lambda: (
            subtotal_input.clear(),
            discount_input.clear(),
            exchange_input.clear(),
            final_input.clear(),
            status_input.setCurrentIndex(0)
        ))
        style_button(clear_btn)
        style_dialog_button_box(btn_box)

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addWidget(clear_btn)
        layout.addWidget(btn_box)
        dialog.setLayout(layout)

        if dialog.exec_() == QDialog.Accepted:
            try:
                self.order_db.update_order(
                    order_id,
                    float(subtotal_input.text()),
                    float(discount_input.text()),
                    float(exchange_input.text()),
                    float(final_input.text()),
                    status_input.currentText()
                )
                QMessageBox.information(self, "Updated", "Order updated successfully.")
                self.load_orders()
                self.order_changed.emit()
            except ValueError:
                QMessageBox.warning(self, "Invalid Input", "Amount fields must be numeric.")

    def delete_order(self):
        selected_row = self.orders_table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Selection Required", "Please select an order to delete.")
            return

        order_id = self.orders_table.item(selected_row, 0).text()

        confirm = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete order {order_id}? This cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if confirm == QMessageBox.Yes:
            self.order_db.delete_order(order_id)
            QMessageBox.information(self, "Deleted", "Order deleted successfully.")
            self.load_orders()
            self.order_changed.emit()

    # ── STEP 9A: Load payment history for a selected order ───────────────
    def load_payment_history(self, order_id):
        """
        Fetches all payments for the given order and populates
        self.payment_history_table. Called when a row is clicked
        or after a successful payment save.
        """
        rows = self.order_db.get_payments_by_order(order_id)
        self.payment_history_table.setRowCount(len(rows))

        for row_no, row in enumerate(rows):
            payment_id       = row[0]
            payment_datetime = row[1]
            payment_amount   = row[2]
            remarks          = row[3] if row[3] else ""

            self.payment_history_table.setItem(
                row_no, 0, QTableWidgetItem(str(payment_id))
            )
            self.payment_history_table.setItem(
                row_no, 1, QTableWidgetItem(str(payment_datetime))
            )
            self.payment_history_table.setItem(
                row_no, 2, QTableWidgetItem(f"₹ {float(payment_amount or 0):.2f}")
            )
            self.payment_history_table.setItem(
                row_no, 3, QTableWidgetItem(str(remarks))
            )

    # ── STEP 9B: Handle order row click → show payment history ───────────
    def on_order_row_clicked(self, row, column):
        """
        Called automatically when the user clicks any cell in the
        orders table. Reads the order_id from column 0 of that row
        and loads its payment history.
        """
        item = self.orders_table.item(row, 0)
        if item:
            self.load_payment_history(item.text())

    def get_order_product_names(self, order_id):
        items = self.order_db.get_order_items(order_id)
        product_names = []

        for item in items:
            product_name = item[3] if len(item) > 3 else ""
            if product_name:
                product_names.append(str(product_name))

        return product_names

    def format_product_names(self, product_names):
        if not product_names:
            return "-"

        if len(product_names) == 1:
            return product_names[0]

        return "\n".join(f"• {name}" for name in product_names)

    def get_display_payment_status(self, paid_amount, remaining_amount, stored_status=""):
        if str(stored_status).upper() == "CANCELLED":
            return stored_status

        paid = float(paid_amount or 0)
        remaining = float(remaining_amount or 0)

        if remaining == 0:
            return "PAID"
        if paid > 0 and remaining > 0:
            return "Partially Paid"
        return "PENDING"

    # ── STEP 9C: Payment dialog ───────────────────────────────────────────
    def open_payment_dialog(self, order_id):
        """
        Opens a popup dialog showing the current order payment state
        and allowing the user to enter a new payment amount + remarks.
        Validates input, saves via order_db.add_payment(), then
        refreshes the orders table and payment history.
        """
        # Fetch current order data for display
        order = self.order_db.get_order(order_id)
        if not order:
            QMessageBox.warning(self, "Error", "Order not found.")
            return

        # order tuple: (order_id, customer_name, order_date,
        #               subtotal, discount_total, exchange_value,
        #               final_amount, mobile)
        # We need paid_amount and remaining_amount — fetch from DB directly
        conn = self.order_db.connect()
        cur  = conn.cursor()
        cur.execute("""
        SELECT final_amount, paid_amount, remaining_amount, payment_status
        FROM orders WHERE order_id = ?
        """, (order_id,))
        r = cur.fetchone()
        conn.close()

        if not r:
            QMessageBox.warning(self, "Error", "Could not load order amounts.")
            return

        final_amount      = float(r[0] or 0)
        current_paid      = float(r[1] or 0)
        current_remaining = float(r[2] or 0)
        current_status    = self.get_display_payment_status(
            current_paid,
            current_remaining,
            r[3] or ""
        )
        product_names     = self.get_order_product_names(order_id)

        # Build dialog
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Update Payment — {order_id}")
        dialog.setMinimumWidth(380)

        layout = QVBoxLayout()

        # Order info (read-only labels)
        info_group = QGroupBox("Order Information")
        info_layout = QFormLayout()
        products_label = QLabel(self.format_product_names(product_names))
        products_label.setTextFormat(Qt.PlainText)
        products_label.setWordWrap(True)

        info_layout.addRow("Order ID:",
            QLabel(f"<b>{order_id}</b>"))
        info_layout.addRow("Products:",
            products_label)
        info_layout.addRow("Total Amount:",
            QLabel(f"<b>₹ {final_amount:,.2f}</b>"))
        info_layout.addRow("Current Paid:",
            QLabel(f"₹ {current_paid:,.2f}"))
        info_layout.addRow("Remaining:",
            QLabel(f"<b style='color:red;'>₹ {current_remaining:,.2f}</b>"))
        info_layout.addRow("Status:",
            QLabel(current_status))

        info_group.setLayout(info_layout)

        # Input section
        input_group = QGroupBox("New Payment")
        input_layout = QFormLayout()

        new_payment_input = QLineEdit()
        new_payment_input.setPlaceholderText("Enter amount (₹)")

        remarks_input = QLineEdit()
        remarks_input.setPlaceholderText("Optional note")

        input_layout.addRow("New Payment Amount:", new_payment_input)
        input_layout.addRow("Remarks:", remarks_input)
        input_group.setLayout(input_layout)

        # Buttons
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

        # Validate and save
        amount_text = new_payment_input.text().strip()
        remarks_text = remarks_input.text().strip()

        if not amount_text:
            QMessageBox.warning(self, "Missing Input", "Please enter a payment amount.")
            return

        try:
            payment_amount = float(amount_text)
        except ValueError:
            QMessageBox.warning(self, "Invalid Input", "Payment amount must be a number.")
            return

        try:
            self.order_db.add_payment(
                self.customer_id,
                order_id,
                payment_amount,
                remarks_text
            )
        except ValueError as e:
            QMessageBox.warning(self, "Validation Error", str(e))
            return
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not save payment: {str(e)}")
            return

        QMessageBox.information(
            self,
            "Payment Saved",
            f"Payment of ₹ {payment_amount:,.2f} recorded successfully."
        )

        # Refresh UI
        self.load_orders()
        self.payment_updated.emit()
        self.load_payment_history(order_id)
