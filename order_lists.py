import logging

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtGui import QTextDocument

from order_db import OrderDB
from invoice_ui import build_invoice_html
from button_styles import style_button, style_buttons


class OrderListsPage(QWidget):
    order_edit_requested = pyqtSignal(str)
    order_deleted = pyqtSignal()

    def __init__(self):
        super().__init__()

        self.db = OrderDB()
        self.loaded_order_id = None
        self.setup_ui()
        self.load_orders()

    def setup_ui(self):
        layout = QVBoxLayout()

        title = QLabel("Print Invoice")
        title.setStyleSheet("font-size:24px; color:#D4AF37; font-weight:bold;")

        self.table = QTableWidget()
        self.table.setColumnCount(10)
        self.table.setHorizontalHeaderLabels([
            "Order ID",
            "Customer",
            "Order Date",
            "Subtotal",
            "Discount",
            "Exchange",
            "Final Amount",
            "Paid Amount",
            "Remaining Amount",
            "Action"
        ])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)

        # Search box
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search by customer name...")
        self.search_box.textChanged.connect(self.filter_table)

        print_btn = QPushButton("Print Invoice PDF")
        print_btn.clicked.connect(self.print_receipt)

        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.clear_form)

        style_buttons(print_btn, clear_btn)

        btn_layout = QHBoxLayout()
        btn_layout.addWidget(print_btn)
        btn_layout.addWidget(clear_btn)

        layout.addWidget(title)
        layout.addWidget(self.search_box)
        layout.addWidget(self.table)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def load_orders(self):
        try:
            rows = self.db.get_orders()
            self.table.setRowCount(len(rows))

            for row_no, row in enumerate(rows):
                order_id = row[0]
                customer_name = row[1]
                order_date = row[2]
                subtotal = row[3]
                discount = row[4]
                exchange_value = row[5]
                final_amount = row[6]
                paid_amount = row[7] if len(row) > 7 else 0
                remaining_amount = row[8] if len(row) > 8 else 0

                self.table.setItem(row_no, 0, QTableWidgetItem(str(order_id)))
                self.table.setItem(row_no, 1, QTableWidgetItem(str(customer_name or "")))
                self.table.setItem(row_no, 2, QTableWidgetItem(str(order_date or "")))
                self.table.setItem(row_no, 3, QTableWidgetItem(f"\u20b9 {float(subtotal or 0):.2f}"))
                self.table.setItem(row_no, 4, QTableWidgetItem(f"\u20b9 {float(discount or 0):.2f}"))
                self.table.setItem(row_no, 5, QTableWidgetItem(f"\u20b9 {float(exchange_value or 0):.2f}"))
                self.table.setItem(row_no, 6, QTableWidgetItem(f"\u20b9 {float(final_amount or 0):.2f}"))
                self.table.setItem(row_no, 7, QTableWidgetItem(f"\u20b9 {float(paid_amount or 0):.2f}"))
                self.table.setItem(row_no, 8, QTableWidgetItem(f"\u20b9 {float(remaining_amount or 0):.2f}"))

                action_widget = QWidget()
                action_layout = QHBoxLayout()
                action_layout.setContentsMargins(0, 0, 0, 0)

                edit_btn = QPushButton("Edit")
                edit_btn.clicked.connect(
                    lambda checked=False, current_order_id=order_id: self.order_edit_requested.emit(current_order_id)
                )

                delete_btn = QPushButton("Delete")
                delete_btn.clicked.connect(
                    lambda checked=False, current_order_id=order_id: self.delete_order(current_order_id)
                )

                style_buttons(edit_btn, delete_btn)

                action_layout.addWidget(edit_btn)
                action_layout.addWidget(delete_btn)
                action_widget.setLayout(action_layout)
                self.table.setCellWidget(row_no, 9, action_widget)

        except Exception as e:
            logging.getLogger(__name__).exception("Page operation failed")
            QMessageBox.warning(self, "Error Loading Orders", f"Could not load orders: {str(e)}")

    def showEvent(self, event):
        self.load_orders()
        if self.loaded_order_id:
            self.select_order(self.loaded_order_id)
        super().showEvent(event)

    def load_order(self, order_id):
        self.loaded_order_id = str(order_id)
        self.load_orders()
        self.select_order(self.loaded_order_id)

    def select_order(self, order_id):
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item and item.text() == str(order_id):
                self.table.selectRow(row)
                self.table.scrollToItem(item)
                return True
        return False

    def clear_form(self):
        self.loaded_order_id = None
        self.search_box.clear()
        self.table.clearSelection()

    def delete_order(self, order_id):
        confirm = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete order {order_id}? This cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if confirm == QMessageBox.Yes:
            try:
                self.db.delete_order(order_id)
            except Exception as e:
                logging.getLogger(__name__).exception("Page operation failed")
                QMessageBox.warning(self, "Error", f"Could not delete order: {str(e)}")
                return

            if self.loaded_order_id == str(order_id):
                self.loaded_order_id = None

            QMessageBox.information(self, "Deleted", "Order deleted successfully.")
            self.load_orders()
            self.order_deleted.emit()

    def filter_table(self, text):
        text = text.strip().lower()
        for row in range(self.table.rowCount()):
            name_item = self.table.item(row, 1)
            name = name_item.text().lower() if name_item else ""
            self.table.setRowHidden(row, text not in name)

    def print_receipt(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Selection Required", "Please select an order to print.")
            return

        order_id = self.table.item(selected_row, 0).text()
        try:
            order = self.db.get_order(order_id)
            items = self.db.get_order_items(order_id)
            cart_adjustments = self.db.get_cart_adjustments_by_order(order_id)
            order_adjustments = self.db.get_order_adjustments(order_id)

            if not order:
                QMessageBox.warning(self, "Error", "Unable to load selected order.")
                return

            filename, _ = QFileDialog.getSaveFileName(self, "Save Receipt", f"{order_id}.pdf", "PDF Files (*.pdf)")
            if not filename:
                return

            document = QTextDocument()
            document.setHtml(build_invoice_html(
                order,
                items,
                cart_adjustments,
                order_adjustments
            ))

            printer = QPrinter(QPrinter.HighResolution)
            printer.setOutputFormat(QPrinter.PdfFormat)
            printer.setPageSize(QPrinter.A4)
            printer.setOutputFileName(filename)
            document.print_(printer)

            QMessageBox.information(self, "Receipt Saved", "Receipt saved successfully.")
        except Exception as e:
            logging.getLogger(__name__).exception("Page operation failed")
            QMessageBox.warning(self, "Error", f"Failed to print receipt: {str(e)}")
