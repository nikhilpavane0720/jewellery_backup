from PyQt5.QtWidgets import *
from PyQt5.QtCore import *

from repair_db import RepairDB
from customer_db import CustomerDB
from button_styles import style_button, style_buttons, style_dialog_button_box


class RepairPage(QWidget):
    repair_changed = pyqtSignal()

    def __init__(self):
        super().__init__()

        self.db = RepairDB()
        self.customer_db = CustomerDB()
        self.editing_repair_id = None

        self.setup_ui()
        self.load_customers()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 24)
        main_layout.setSpacing(18)

        title = QLabel("Repair Management")
        title.setStyleSheet("""
            font-size:24px;
            font-weight:bold;
            color:#D4AF37;
            padding-bottom: 4px;
        """)

        form_container = QFrame()
        form_container.setStyleSheet("""
            QFrame {
                background: #FFFFFF;
                border: 1px solid #E5E7EB;
                border-radius: 10px;
                padding: 16px;
            }
            QLineEdit, QComboBox, QDateEdit, QTextEdit {
                min-height: 30px;
                padding: 4px 8px;
                border: 1px solid #D1D5DB;
                border-radius: 6px;
                background: #FAFAFA;
            }
            QTextEdit {
                padding: 8px;
            }
            QLabel {
                color: #374151;
            }
        """)

        form_layout = QFormLayout(form_container)
        form_layout.setLabelAlignment(Qt.AlignLeft)
        form_layout.setFormAlignment(Qt.AlignTop)
        form_layout.setHorizontalSpacing(16)
        form_layout.setVerticalSpacing(10)

        self.repair_id = QLineEdit()
        self.repair_id.setReadOnly(True)

        self.customer = QComboBox()
        self.customer.setMinimumWidth(300)

        refresh_customers_btn = QPushButton("Refresh Customers")
        refresh_customers_btn.clicked.connect(self.load_customers)

        self.product_name = QLineEdit()

        self.gross_weight = QLineEdit()
        self.gross_weight.setPlaceholderText("Gross Weight")

        self.net_weight = QLineEdit()
        self.net_weight.setPlaceholderText("Net Weight")

        self.in_date = QDateEdit()
        self.in_date.setCalendarPopup(True)
        self.in_date.setDisplayFormat("yyyy-MM-dd")
        self.in_date.setDate(QDate.currentDate())

        self.out_date = QDateEdit()
        self.out_date.setCalendarPopup(True)
        self.out_date.setDisplayFormat("yyyy-MM-dd")
        self.out_date.setDate(QDate.currentDate())

        self.repair_amount = QLineEdit()
        self.repair_amount.setPlaceholderText("0.00")
        self.repair_amount.textChanged.connect(self.update_remaining_amount)

        self.paid_amount = QLineEdit()
        self.paid_amount.setPlaceholderText("0.00")
        self.paid_amount.setText("0")
        self.paid_amount.textChanged.connect(self.update_remaining_amount)

        self.remaining_amount = QLineEdit()
        self.remaining_amount.setReadOnly(True)
        self.remaining_amount.setText("0.00")

        self.status = QComboBox()
        self.status.addItems(["Incomplete", "Complete"])

        self.remark = QTextEdit()
        self.remark.setPlaceholderText("Optional note")
        self.remark.setFixedHeight(60)

        form_layout.addRow("Customer", self.customer)
        form_layout.addRow("", refresh_customers_btn)
        form_layout.addRow("Product Name", self.product_name)
        form_layout.addRow("Gross Weight", self.gross_weight)
        form_layout.addRow("Net Weight", self.net_weight)
        form_layout.addRow("In Date", self.in_date)
        form_layout.addRow("Out Date", self.out_date)
        form_layout.addRow("Repair Amount", self.repair_amount)
        form_layout.addRow("Paid Amount", self.paid_amount)
        form_layout.addRow("Remaining Amount", self.remaining_amount)
        form_layout.addRow("Status", self.status)
        form_layout.addRow("Remark", self.remark)

        save_btn = QPushButton("Save Repair Record")
        save_btn.clicked.connect(self.save_repair)

        update_btn = QPushButton("Update Repair Record")
        update_btn.clicked.connect(self.update_repair)

        clear_btn = QPushButton("Clear Form")
        clear_btn.clicked.connect(self.clear_form)

        style_buttons(save_btn, update_btn, clear_btn)

        form_btn_layout = QHBoxLayout()
        form_btn_layout.setSpacing(10)
        form_btn_layout.setContentsMargins(0, 0, 0, 0)
        form_btn_layout.addWidget(save_btn)
        form_btn_layout.addWidget(update_btn)
        form_btn_layout.addWidget(clear_btn)

        main_layout.addWidget(title)
        main_layout.addWidget(form_container)
        main_layout.addLayout(form_btn_layout)
        main_layout.addStretch(1)

        self.setLayout(main_layout)

    def update_remaining_amount(self):
        try:
            repair_amount = float(self.repair_amount.text().strip() or 0)
        except ValueError:
            repair_amount = 0

        try:
            paid_amount = float(self.paid_amount.text().strip() or 0)
        except ValueError:
            paid_amount = 0

        remaining = round(repair_amount - paid_amount, 2)
        self.remaining_amount.setText(f"{remaining:.2f}")

    def get_payment_status(self, paid_amount, remaining_amount):
        paid = float(paid_amount or 0)
        remaining = float(remaining_amount or 0)

        if remaining <= 0 and paid > 0:
            return "PAID"
        if paid > 0 and remaining > 0:
            return "Partially Paid"
        return "PENDING"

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

    def load_repairs(self):
        if not hasattr(self, "table"):
            return

        rows = self.db.get_repairs()
        self.table.setRowCount(len(rows))

        for row_no, row in enumerate(rows):
            repair_id = row[0]
            customer_name = row[2] or ""
            product_name = row[3] or ""
            gross_weight = row[4] or ""
            net_weight = row[5] or ""
            in_date = row[6] or ""
            out_date = row[7] or ""
            repair_amount = row[8] or 0
            paid_amount = row[9] or 0
            remaining_amount = row[10] or 0
            status = row[11] or ""
            remark = row[12] or ""

            self.table.setItem(row_no, 0, QTableWidgetItem(str(repair_id)))
            self.table.setItem(row_no, 1, QTableWidgetItem(str(customer_name)))
            self.table.setItem(row_no, 2, QTableWidgetItem(str(product_name)))
            self.table.setItem(row_no, 3, QTableWidgetItem(str(gross_weight)))
            self.table.setItem(row_no, 4, QTableWidgetItem(str(net_weight)))
            self.table.setItem(row_no, 5, QTableWidgetItem(str(in_date)))
            self.table.setItem(row_no, 6, QTableWidgetItem(self._format_out_date(out_date)))
            self.table.setItem(row_no, 7, QTableWidgetItem(f"₹ {float(repair_amount):.2f}"))
            self.table.setItem(row_no, 8, QTableWidgetItem(f"₹ {float(paid_amount):.2f}"))
            self.table.setItem(row_no, 9, QTableWidgetItem(f"₹ {float(remaining_amount):.2f}"))
            self.table.setItem(row_no, 10, QTableWidgetItem(str(status)))
            self.table.setItem(row_no, 11, QTableWidgetItem(str(remark)))

            update_btn = QPushButton("Update Payment")
            update_btn.clicked.connect(
                lambda checked=False, rid=repair_id: self.open_payment_dialog(rid)
            )
            style_button(update_btn)
            self.table.setCellWidget(row_no, 12, update_btn)

        for col in (0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12):
            self.table.resizeColumnToContents(col)
        self.apply_filters()

    def apply_filters(self):
        search_text = self.search_box.text().strip().lower()
        status_filter = self.status_filter.currentText()

        for row in range(self.table.rowCount()):
            repair_id = self._cell_text(row, 0).lower()
            customer_name = self._cell_text(row, 1).lower()
            product_name = self._cell_text(row, 2).lower()
            status = self._cell_text(row, 10)

            matches_search = (
                not search_text
                or search_text in repair_id
                or search_text in customer_name
                or search_text in product_name
            )
            matches_status = (
                status_filter == "All Status"
                or status == status_filter
            )

            self.table.setRowHidden(row, not (matches_search and matches_status))

    def _cell_text(self, row, column):
        item = self.table.item(row, column)
        return item.text() if item else ""

    def _validate_form(self):
        customer_id = self.customer.currentData()
        if customer_id is None:
            return False, "Please select a customer."

        product_name = self.product_name.text().strip()
        if not product_name:
            return False, "Product name is required."
        
        try:
            gross_weight = float(self.gross_weight.text().strip() or 0)
        except ValueError:
            return False, "Gross Weight must be a number."

        try:
            net_weight = float(self.net_weight.text().strip() or 0)
        except ValueError:
            return False, "Net Weight must be a number."

        amount_text = self.repair_amount.text().strip()
        if not amount_text:
            amount_text = "0"

        try:
            repair_amount = float(amount_text)
            if repair_amount < 0:
                return False, "Repair amount cannot be negative."
        except ValueError:
            return False, "Repair amount must be a valid number."

        paid_text = self.paid_amount.text().strip()
        if not paid_text:
            paid_text = "0"

        try:
            paid_amount = float(paid_text)
            if paid_amount < 0:
                return False, "Paid amount cannot be negative."
            if paid_amount > repair_amount:
                return False, "Paid amount cannot exceed repair amount."
        except ValueError:
            return False, "Paid amount must be a valid number."

        return True, {
            "customer_id": customer_id,
            "product_name": product_name,
            "gross_weight": gross_weight,
            "net_weight": net_weight,
            "in_date": self.in_date.date().toString("yyyy-MM-dd"),
            "out_date": self._get_out_date_value(),
            "repair_amount": repair_amount,
            "paid_amount": paid_amount,
            "status": self.status.currentText(),
            "remark": self.remark.toPlainText().strip(),
        }

    def _format_out_date(self, out_date):
        if not out_date:
            return ""
        out_date = str(out_date)
        if out_date.startswith("2000-"):
            return ""
        return out_date

    def _get_out_date_value(self):
        return self.out_date.date().toString("yyyy-MM-dd")

    def _set_out_date(self, out_date):
        if out_date and not str(out_date).startswith("2000-"):
            date = QDate.fromString(out_date, "yyyy-MM-dd")
            if date.isValid():
                self.out_date.setDate(date)
                return

        self.out_date.setDate(QDate.currentDate())

    def save_repair(self):
        if self.editing_repair_id is not None:
            QMessageBox.information(
                self,
                "Update Mode",
                "You are editing an existing repair. Use Update Repair Record or Clear Form.",
            )
            return

        is_valid, result = self._validate_form()
        if not is_valid:
            QMessageBox.warning(self, "Validation Error", result)
            return

        try:
            repair_id = self.db.add_repair(**result)
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not save repair: {str(e)}")
            return

        self.load_repairs()
        self.repair_changed.emit()
        QMessageBox.information(self, "Success", f"Repair record saved successfully (ID: {repair_id}).")
        self.clear_form()

    def update_repair(self):
        if self.editing_repair_id is None:
            QMessageBox.warning(
                self,
                "No Record Selected",
                "Double-click a repair record in the table to edit it.",
            )
            return

        is_valid, result = self._validate_form()
        if not is_valid:
            QMessageBox.warning(self, "Validation Error", result)
            return

        try:
            self.db.update_repair(self.editing_repair_id, **result)
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not update repair: {str(e)}")
            return

        self.load_repairs()
        self.repair_changed.emit()
        QMessageBox.information(self, "Success", "Repair record updated successfully.")
        self.clear_form()

    def clear_form(self):
        self.editing_repair_id = None
        self.repair_id.clear()
        self.customer.setCurrentIndex(0)
        self.product_name.clear()
        self.gross_weight.clear()
        self.net_weight.clear()
        self.in_date.setDate(QDate.currentDate())
        self.out_date.setDate(QDate.currentDate())
        self.repair_amount.clear()
        self.paid_amount.setText("0")
        self.update_remaining_amount()
        self.status.setCurrentIndex(0)
        self.remark.clear()
        if hasattr(self, "search_box"):
            self.search_box.clear()
        if hasattr(self, "status_filter"):
            self.status_filter.setCurrentIndex(0)
        if hasattr(self, "table"):
            self.table.clearSelection()

    def row_double_clicked(self, row, column):
        if column == 12:
            return
        repair_id = int(self.table.item(row, 0).text())
        self.load_repair_into_form(repair_id)

    def load_repair_into_form(self, repair_id):
        repair = self.db.get_repair(repair_id)
        if not repair:
            QMessageBox.warning(self, "Not Found", f"Repair record {repair_id} was not found.")
            return

        self.editing_repair_id = repair_id
        self.repair_id.setText(str(repair_id))

        customer_index = self.customer.findData(repair[1])
        if customer_index >= 0:
            self.customer.setCurrentIndex(customer_index)

        self.product_name.setText(repair[2] or "")
        self.gross_weight.setText(str(repair[3] if repair[3] is not None else ""))
        self.net_weight.setText(str(repair[4] if repair[4] is not None else ""))

        in_date = QDate.fromString(repair[5] or "", "yyyy-MM-dd")
        if in_date.isValid():
            self.in_date.setDate(in_date)

        self._set_out_date(repair[6])
        self.repair_amount.setText(str(repair[7] if repair[7] is not None else 0))
        self.paid_amount.setText(str(repair[8] if repair[8] is not None else 0))
        self.update_remaining_amount()

        status_index = self.status.findText(repair[10] or "Incomplete")
        if status_index >= 0:
            self.status.setCurrentIndex(status_index)

        self.remark.setPlainText(repair[11] or "")

    def open_payment_dialog(self, repair_id):
        repair = self.db.get_repair(repair_id)
        if not repair:
            QMessageBox.warning(self, "Error", "Could not load repair record.")
            return

        repair_amount = float(repair[7] or 0)
        current_paid = float(repair[8] or 0)
        current_remaining = float(repair[9] or 0)
        current_status = self.get_payment_status(current_paid, current_remaining)
        product_name = repair[2] or ""

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Update Payment — {repair_id}")
        dialog.setMinimumWidth(380)

        layout = QVBoxLayout()

        info_group = QGroupBox("Repair Information")
        info_layout = QFormLayout()

        info_layout.addRow("Repair ID:",
            QLabel(f"<b>{repair_id}</b>"))
        info_layout.addRow("Product:",
            QLabel(product_name))
        info_layout.addRow("Repair Amount:",
            QLabel(f"<b>₹ {repair_amount:,.2f}</b>"))
        info_layout.addRow("Current Paid:",
            QLabel(f"₹ {current_paid:,.2f}"))
        info_layout.addRow("Remaining:",
            QLabel(f"<b style='color:red;'>₹ {current_remaining:,.2f}</b>"))
        info_layout.addRow("Status:",
            QLabel(current_status))

        info_group.setLayout(info_layout)

        input_group = QGroupBox("New Payment")
        input_layout = QFormLayout()

        new_payment_input = QLineEdit()
        new_payment_input.setPlaceholderText("Enter amount (₹)")

        remarks_input = QLineEdit()
        remarks_input.setPlaceholderText("Optional note")

        input_layout.addRow("New Payment Amount:", new_payment_input)
        input_layout.addRow("Remarks:", remarks_input)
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
            self.db.add_repair_payment(repair_id, payment_amount, remarks_text)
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

        self.load_repairs()
        if self.editing_repair_id == repair_id:
            self.load_repair_into_form(repair_id)

    def showEvent(self, event):
        self.load_customers()
        self.load_repairs()
        super().showEvent(event)
