from PyQt5.QtWidgets import *
from PyQt5.QtCore import pyqtSignal

from inventory_db import InventoryDB
from vendor_db import VendorDB
from rate_db import RateDB
from button_styles import style_button, style_buttons


class StockDetailsPage(QWidget):
    inventory_changed = pyqtSignal()

    def __init__(self, inventory_page=None):
        super().__init__()

        self.db = InventoryDB()
        self.vendor_db = VendorDB()
        self.rate_db = RateDB()

        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        main = QVBoxLayout(self)

        title = QLabel("Stock Details")
        title.setStyleSheet("""
            font-size:24px;
            color:#D4AF37;
            font-weight:bold;
        """)

        self.table = QTableWidget()
        self.table.setColumnCount(15)
        self.table.setHorizontalHeaderLabels([
            "Product ID",
            "Product Name",
            "Type",
            "Metal",
            "Purity",
            "Gross Weight",
            "Net Weight",
            "Vendor Name",
            "Size",
            "Quantity Available",
            "Quantity Sold",
            "No. of Pieces",
            "Compartment No.",
            "Total Metal Weight",
            "Action"
        ])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setColumnWidth(14, 200)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)

        main.addWidget(title)
        main.addWidget(self.table)

    def populate_purity_combo(self, combo_box, metal_name, selected_purity=None):
        metal_name = (metal_name or "").strip()
        current_purity = selected_purity or combo_box.currentText().strip()

        combo_box.blockSignals(True)
        combo_box.clear()

        purities = []
        for rate_metal, rate_purity, _, _ in self.rate_db.get_all_rates():
            if str(rate_metal).strip().lower() == metal_name.lower():
                purity_value = str(rate_purity)
                if purity_value not in purities:
                    purities.append(purity_value)

        combo_box.addItems(purities)

        if selected_purity and selected_purity in purities:
            combo_box.setCurrentText(selected_purity)
        elif purities:
            combo_box.setCurrentIndex(0)

        combo_box.blockSignals(False)

    def populate_vendor_combo(self, combo_box, selected_vendor=None):
        combo_box.blockSignals(True)
        combo_box.clear()

        vendors = []
        for row in self.vendor_db.get_vendors():
            vendor_name = str(row[1]).strip()
            if vendor_name and vendor_name not in vendors:
                vendors.append(vendor_name)

        combo_box.addItems(vendors)

        if selected_vendor and str(selected_vendor).strip() in vendors:
            combo_box.setCurrentText(str(selected_vendor).strip())
        elif vendors:
            combo_box.setCurrentIndex(0)

        combo_box.blockSignals(False)

    def refresh_data(self):
        self.load_data()

    def load_data(self):
        rows = self.db.get_inventory()

        self.table.setRowCount(len(rows))

        for row_no, row_data in enumerate(rows):
            display_row = row_data[:14]

            for col_no, data in enumerate(display_row):
                self.table.setItem(
                    row_no,
                    col_no,
                    QTableWidgetItem(str(data))
                )

            update_btn = QPushButton("Update")
            update_btn.clicked.connect(
                lambda checked=False, row_data=row_data: self.open_update_dialog(row_data)
            )
            style_button(update_btn)

            delete_btn = QPushButton("Delete")
            delete_btn.clicked.connect(
                lambda checked=False, product_id=row_data[0]: self.delete_inventory(product_id)
            )
            style_button(delete_btn)

            action_widget = QWidget()
            action_layout = QHBoxLayout()
            action_layout.setContentsMargins(0, 0, 0, 0)
            action_layout.addWidget(update_btn)
            action_layout.addWidget(delete_btn)
            action_widget.setLayout(action_layout)

            self.table.setCellWidget(row_no, 14, action_widget)

    def delete_inventory(self, product_id):
        confirm = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete inventory record {product_id}? This cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if confirm == QMessageBox.Yes:
            try:
                self.db.delete_inventory(product_id)
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Could not delete inventory: {str(e)}")
                return

            QMessageBox.information(self, "Deleted", "Inventory deleted successfully.")
            self.load_data()
            self.inventory_changed.emit()

    def open_update_dialog(self, row_data):
        (
            product_id,
            product_name,
            _,
            metal,
            purity,
            gross_weight,
            net_weight,
            _,
            _,
            quantity,
            _,
            _,
            _,
            _,
            price,
            price_per_gram
        ) = row_data

        dialog = QDialog(self)
        dialog.setWindowTitle("Update Inventory")
        dialog.setFixedWidth(350)

        form = QFormLayout()

        name_field = QLineEdit(str(product_name))
        name_field.setReadOnly(True)

        metal_field = QComboBox()
        metal_field.addItems(["Gold", "Silver", "Diamond", "Platinum"])
        metal_field.setCurrentText(str(metal))

        purity_field = QComboBox()
        purity_field.setEditable(True)
        self.populate_purity_combo(purity_field, str(metal), str(purity))

        gross_field = QLineEdit(str(gross_weight))
        gross_field.setReadOnly(True)

        net_field = QLineEdit(str(net_weight))
        net_field.setReadOnly(True)

        quantity_field = QSpinBox()
        quantity_field.setMinimum(1)
        quantity_field.setMaximum(10000)
        quantity_field.setValue(int(quantity))

        vendor_field = QComboBox()
        self.populate_vendor_combo(vendor_field, vendor_name)

        try:
            net_weight_value = float(net_weight)
        except (TypeError, ValueError):
            net_weight_value = 0.0

        try:
            current_price_per_gram = float(price_per_gram)
        except (TypeError, ValueError):
            current_price_per_gram = 0.0

        if current_price_per_gram <= 0:
            try:
                current_price_per_gram = (
                    float(price) / net_weight_value if net_weight_value else 0.0
                )
            except (TypeError, ValueError, ZeroDivisionError):
                current_price_per_gram = 0.0

        price_per_gram_field = QLineEdit(str(round(current_price_per_gram, 2)))

        total_price_field = QLineEdit(str(price))
        total_price_field.setReadOnly(True)

        def update_rate_from_selection():
            metal_value = metal_field.currentText().strip()
            purity_value = purity_field.currentText().strip()
            rate = self.rate_db.get_rate(metal_value, purity_value)
            price_per_gram_field.setText(str(rate))

        def recalc_total_price():
            try:
                ppg = float(price_per_gram_field.text())
                total_price_field.setText(str(round(net_weight_value * ppg, 2)))
            except ValueError:
                pass

        metal_field.currentTextChanged.connect(lambda _: self.populate_purity_combo(purity_field, metal_field.currentText(), purity_field.currentText()))
        metal_field.currentTextChanged.connect(update_rate_from_selection)
        purity_field.currentTextChanged.connect(update_rate_from_selection)
        price_per_gram_field.textChanged.connect(recalc_total_price)

        form.addRow("Product Name", name_field)
        form.addRow("Metal", metal_field)
        form.addRow("Purity", purity_field)
        form.addRow("Gross Weight", gross_field)
        form.addRow("Net Weight", net_field)
        form.addRow("Vendor Name", vendor_field)
        form.addRow("Quantity", quantity_field)
        form.addRow("Price Per Gram", price_per_gram_field)
        form.addRow("Total Price", total_price_field)

        save_btn = QPushButton("Save")
        cancel_btn = QPushButton("Cancel")
        style_buttons(save_btn, cancel_btn)

        btn_layout = QHBoxLayout()
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)

        def save_changes():
            try:
                new_quantity = quantity_field.value()
                new_total_price = float(total_price_field.text())
                new_price_per_gram = float(price_per_gram_field.text())
            except ValueError:
                QMessageBox.warning(dialog, "Invalid Input", "Total price is invalid.")
                return

            try:
                self.db.update_inventory(
                    product_id,
                    new_quantity,
                    new_total_price,
                    metal=metal_field.currentText(),
                    purity=purity_field.currentText(),
                    price_per_gram=new_price_per_gram,
                    vendor_name=vendor_field.currentText(),
                )
            except Exception as e:
                QMessageBox.warning(dialog, "Error", f"Could not update inventory: {str(e)}")
                return

            QMessageBox.information(dialog, "Updated", "Inventory updated successfully.")
            dialog.accept()
            self.load_data()
            self.inventory_changed.emit()

        save_btn.clicked.connect(save_changes)
        cancel_btn.clicked.connect(dialog.reject)

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addLayout(btn_layout)

        dialog.setLayout(layout)
        dialog.exec_()

    def showEvent(self, event):
        self.load_data()
        super().showEvent(event)
