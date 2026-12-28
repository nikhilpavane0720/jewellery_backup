from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import QRegExpValidator

from vendor_db import VendorDB


class VendorListPage(QWidget):
    def __init__(self):
        super().__init__()

        self.db = VendorDB()

        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)

        title = QLabel("Vendor List")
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
            "Contact",
            "Address",
            "Gold Given",
            "Gold Taken"
        ])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.itemSelectionChanged.connect(self.load_selected_vendor_inventory)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search by vendor name...")
        self.search_box.textChanged.connect(self.filter_table)

        details_title = QLabel("Vendor Inventory Details")
        details_title.setStyleSheet("""
            font-size:18px;
            font-weight:bold;
            color:#D4AF37;
        """)

        self.details_table = QTableWidget()
        self.details_table.setColumnCount(6)
        self.details_table.setHorizontalHeaderLabels([
            "Product Name",
            "Weight",
            "Total Weight",
            "Available Quantity",
            "Sold Quantity",
            "Date Added"
        ])
        self.details_table.horizontalHeader().setStretchLastSection(True)
        self.details_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.details_table.setSelectionMode(QTableWidget.SingleSelection)

        main_layout.addWidget(title)
        main_layout.addWidget(self.search_box)
        main_layout.addWidget(self.table)
        main_layout.addWidget(details_title)
        main_layout.addWidget(self.details_table)

    def refresh_data(self):
        self.load_data()

    def load_data(self):
        rows = self.db.get_vendor_summaries()

        self.table.setRowCount(len(rows))

        for row_no, row_data in enumerate(rows):
            for col_no, data in enumerate(row_data[:4]):
                self.table.setItem(
                    row_no,
                    col_no,
                    QTableWidgetItem(str(data) if data is not None else "")
                )

            gold_given = row_data[5]
            gold_taken = row_data[6]
            for col_no, value in ((4, gold_given), (5, gold_taken)):
                item = QTableWidgetItem(self.format_weight(value))
                self.table.setItem(row_no, col_no, item)

        self.details_table.setRowCount(0)

    @staticmethod
    def format_weight(value):
        if value is None:
            return ""
        try:
            return f"{float(value):.2f} g"
        except (TypeError, ValueError):
            return f"{value} g"

    def load_selected_vendor_inventory(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            self.details_table.setRowCount(0)
            return

        name_item = self.table.item(selected_row, 1)
        if not name_item:
            self.details_table.setRowCount(0)
            return

        rows = self.db.get_vendor_inventory_details(name_item.text())
        self.details_table.setRowCount(len(rows))

        for row_no, row_data in enumerate(rows):
            display_row = (
                row_data[0],
                self.format_weight(row_data[1]),
                self.format_weight(row_data[2]),
                row_data[3],
                row_data[4],
                row_data[5],
            )
            for col_no, value in enumerate(display_row):
                self.details_table.setItem(
                    row_no,
                    col_no,
                    QTableWidgetItem(str(value) if value is not None else "")
                )

    def filter_table(self, text):
        text = text.strip().lower()
        for row in range(self.table.rowCount()):
            name_item = self.table.item(row, 1)
            name = name_item.text().lower() if name_item else ""
            self.table.setRowHidden(row, text not in name)

    def showEvent(self, event):
        self.load_data()
        super().showEvent(event)
