from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import QRegExpValidator

from customer_db import CustomerDB
from order_db import OrderDB


class CustomerListPage(QWidget):
    open_customer_detail = pyqtSignal(int)

    def __init__(self):
        super().__init__()

        self.db = CustomerDB()
        self.order_db = OrderDB()

        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)

        title = QLabel("Customers List")
        title.setStyleSheet("""
            font-size:24px;
            font-weight:bold;
            color:#D4AF37;
        """)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "ID",
            "Name",
            "Mobile",
            "Address",
            "Birthdate",
            "Outstanding Balance"
        ])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.cellDoubleClicked.connect(self.row_double_clicked)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search by customer name...")
        self.search_box.textChanged.connect(self.filter_table)

        view_details_btn = QPushButton("View Details")
        view_details_btn.clicked.connect(self.view_details)

        main_layout.addWidget(title)
        main_layout.addWidget(self.search_box)
        main_layout.addWidget(self.table)
        main_layout.addWidget(view_details_btn)

    def view_details(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Selection Required", "Please select a customer to view.")
            return

        customer_id = int(self.table.item(selected_row, 0).text())
        self.open_customer_detail.emit(customer_id)

    def refresh_data(self):
        self.load_data()

    def load_data(self):
        rows = self.db.get_customers()
        outstanding_map = self.order_db.get_outstanding_by_customer()

        self.table.setRowCount(len(rows))

        for row_no, row_data in enumerate(rows):
            for col_no, data in enumerate(row_data[:5]):
                self.table.setItem(
                    row_no,
                    col_no,
                    QTableWidgetItem(str(data) if data is not None else "")
                )

            customer_id = row_data[0]
            outstanding = outstanding_map.get(customer_id, 0)
            self.table.setItem(
                row_no,
                5,
                QTableWidgetItem(f"₹ {float(outstanding):.2f}")
            )

    def filter_table(self, text):
        text = text.strip().lower()
        for row in range(self.table.rowCount()):
            name_item = self.table.item(row, 1)
            name = name_item.text().lower() if name_item else ""
            self.table.setRowHidden(row, text not in name)

    def row_double_clicked(self, row, column):
        customer_id = int(self.table.item(row, 0).text())
        self.open_customer_detail.emit(customer_id)

    def showEvent(self, event):
        self.load_data()
        super().showEvent(event)
