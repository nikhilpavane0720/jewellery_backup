import logging

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from billing_db import BillingDB
from button_styles import style_buttons


class BillerInfoPage(QWidget):

    def __init__(self):
        super().__init__()
        self.db = BillingDB()
        self.selected_billing_id = None
        self.setup_ui()
        self.load_billing_records()

    def setup_ui(self):
        layout = QVBoxLayout()

        title = QLabel("Billing Information")
        title.setStyleSheet("font-size:24px; color:#D4AF37; font-weight:bold;")
        layout.addWidget(title)

        form = QGridLayout()
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(10)

        self.shop_name = QLineEdit()
        self.shop_address = QTextEdit()
        self.shop_address.setFixedHeight(60)
        self.contact_no = QLineEdit()
        self.gst_no = QLineEdit()

        fields = [
            ("Shop Name", self.shop_name),
            ("Shop Address", self.shop_address),
            ("Contact No", self.contact_no),
            ("GST No", self.gst_no),
        ]
        for row, (label, widget) in enumerate(fields):
            form.addWidget(QLabel(label), row, 0)
            form.addWidget(widget, row, 1)

        form.setColumnMinimumWidth(0, 100)
        layout.addLayout(form)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels([
            "ID", "Shop Name", "Shop Address", "Contact No", "GST No"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemSelectionChanged.connect(self.select_billing_record)
        layout.addWidget(self.table)

        add_button = QPushButton("Add")
        update_button = QPushButton("Update")
        delete_button = QPushButton("Delete")
        clear_button = QPushButton("Clear")

        add_button.clicked.connect(self.add_billing_record)
        update_button.clicked.connect(self.update_billing_record)
        delete_button.clicked.connect(self.delete_billing_record)
        clear_button.clicked.connect(self.clear_form)

        style_buttons(add_button, update_button)
        style_buttons(delete_button, clear_button)

        buttons = QHBoxLayout()
        buttons.addWidget(add_button)
        buttons.addWidget(update_button)
        buttons.addWidget(delete_button)
        buttons.addWidget(clear_button)
        layout.addLayout(buttons)

        self.setLayout(layout)

    def _form_values(self):
        return (
            self.shop_name.text().strip(),
            self.shop_address.toPlainText().strip(),
            self.contact_no.text().strip(),
            self.gst_no.text().strip(),
        )

    def load_billing_records(self):
        try:
            records = self.db.get_billing_records()
        except Exception as error:
            logging.getLogger(__name__).exception("Page operation failed")
            QMessageBox.warning(
                self,
                "Error",
                f"Could not load billing information: {error}",
            )
            return

        self.table.setRowCount(len(records))
        for row_number, record in enumerate(records):
            for column, value in enumerate(record):
                item = QTableWidgetItem("" if value is None else str(value))
                if column == 0:
                    item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row_number, column, item)

        self.table.resizeColumnsToContents()

    def select_billing_record(self):
        row = self.table.currentRow()
        if row < 0:
            self.selected_billing_id = None
            return

        cells = [self.table.item(row, column) for column in range(5)]
        if any(cell is None for cell in cells):
            self.selected_billing_id = None
            return

        record_id, shop_name, address, contact, gst = (cell.text() for cell in cells)
        self.selected_billing_id = int(record_id)
        self.shop_name.setText(shop_name)
        self.shop_address.setPlainText(address)
        self.contact_no.setText(contact)
        self.gst_no.setText(gst)

    def add_billing_record(self):
        shop_name, shop_address, contact_no, gst_no = self._form_values()
        if not shop_name:
            QMessageBox.warning(self, "Missing Data", "Shop name is required.")
            return

        try:
            self.db.add_billing_info(shop_name, shop_address, contact_no, gst_no)
        except Exception as error:
            logging.getLogger(__name__).exception("Page operation failed")
            QMessageBox.warning(self, "Error", f"Could not add billing information: {error}")
            return

        self.clear_form()
        self.load_billing_records()
        QMessageBox.information(self, "Success", "Billing information added successfully.")

    def update_billing_record(self):
        if self.selected_billing_id is None:
            QMessageBox.warning(self, "Selection Required", "Select a billing record to update.")
            return

        shop_name, shop_address, contact_no, gst_no = self._form_values()
        if not shop_name:
            QMessageBox.warning(self, "Missing Data", "Shop name is required.")
            return

        try:
            self.db.update_billing_info(
                self.selected_billing_id,
                shop_name,
                shop_address,
                contact_no,
                gst_no,
            )
        except Exception as error:
            logging.getLogger(__name__).exception("Page operation failed")
            QMessageBox.warning(self, "Error", f"Could not update billing information: {error}")
            return

        self.clear_form()
        self.load_billing_records()
        QMessageBox.information(self, "Success", "Billing information updated successfully.")

    def delete_billing_record(self):
        if self.selected_billing_id is None:
            QMessageBox.warning(self, "Selection Required", "Select a billing record to delete.")
            return

        confirm = QMessageBox.question(
            self,
            "Confirm Delete",
            "Are you sure you want to delete this billing information?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if confirm != QMessageBox.Yes:
            return

        try:
            self.db.delete_billing_info(self.selected_billing_id)
        except Exception as error:
            logging.getLogger(__name__).exception("Page operation failed")
            QMessageBox.warning(self, "Error", f"Could not delete billing information: {error}")
            return

        self.clear_form()
        self.load_billing_records()
        QMessageBox.information(self, "Deleted", "Billing information deleted successfully.")

    def showEvent(self, event):
        self.load_billing_records()
        super().showEvent(event)

    def clear_form(self):
        self.table.clearSelection()
        self.selected_billing_id = None
        self.shop_name.clear()
        self.shop_address.clear()
        self.contact_no.clear()
        self.gst_no.clear()
