from PyQt5.QtWidgets import *
from PyQt5.QtCore import *

from repair_db import RepairDB
from button_styles import style_buttons


class RepairListPage(QWidget):
    repair_changed = pyqtSignal()
    edit_requested = pyqtSignal(int)

    def __init__(self, repair_page=None):
        super().__init__()

        self.db = RepairDB()
        self.repair_page = repair_page

        self.setup_ui()
        self.load_repairs()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)

        title = QLabel("Repair List")
        title.setStyleSheet("""
            font-size:24px;
            font-weight:bold;
            color:#D4AF37;
        """)

        filter_layout = QHBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search by Customer Name, Repair ID, or Product Name...")
        self.search_box.textChanged.connect(self.apply_filters)

        self.status_filter = QComboBox()
        self.status_filter.addItems(["All Status", "Complete", "Incomplete"])
        self.status_filter.currentTextChanged.connect(self.apply_filters)

        filter_layout.addWidget(self.search_box, stretch=3)
        filter_layout.addWidget(self.status_filter, stretch=1)

        self.table = QTableWidget()
        self.table.setColumnCount(13)
        self.table.setHorizontalHeaderLabels([
            "Repair ID",
            "Customer Name",
            "Product Name",
            "Gross Weight",
            "Net Weight",
            "In Date",
            "Out Date",
            "Amount",
            "Paid Amount",
            "Remaining Amount",
            "Status",
            "Remark",
            "Actions",
        ])
        header = self.table.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(7, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(8, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(9, QHeaderView.Stretch)
        header.setSectionResizeMode(10, QHeaderView.ResizeToContents)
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
        self.load_repairs()

    def _format_out_date(self, out_date):
        if not out_date:
            return ""
        out_date = str(out_date)
        if out_date.startswith("2000-"):
            return ""
        return out_date

    def load_repairs(self):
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

            edit_btn = QPushButton("Edit")
            edit_btn.clicked.connect(
                lambda checked=False, rid=repair_id: self.edit_requested.emit(rid)
            )

            delete_btn = QPushButton("Delete")
            delete_btn.clicked.connect(
                lambda checked=False, rid=repair_id: self.delete_repair(rid)
            )
            style_buttons(edit_btn, delete_btn)

            actions_widget = QWidget()
            actions_layout = QHBoxLayout()
            actions_layout.setContentsMargins(0, 0, 0, 0)
            actions_layout.addWidget(edit_btn)
            actions_layout.addWidget(delete_btn)
            actions_widget.setLayout(actions_layout)
            self.table.setCellWidget(row_no, 12, actions_widget)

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

    def delete_repair(self, repair_id):
        confirm = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete repair record {repair_id}? This cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if confirm != QMessageBox.Yes:
            return

        try:
            self.db.delete_repair(repair_id)
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not delete repair record: {str(e)}")
            return

        self.load_repairs()
        self.repair_changed.emit()

    def showEvent(self, event):
        self.load_repairs()
        super().showEvent(event)
