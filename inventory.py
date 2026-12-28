from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt
from PyQt5.QtCore import pyqtSignal
from inventory_db import InventoryDB
from button_styles import style_button, style_buttons
from barcode_service import PrintLabelDialog
from vendor_db import VendorDB

from rate_db import RateDB


class InventoryPage(QWidget):
    inventory_changed = pyqtSignal()

    def __init__(self):

        super().__init__()
        self.rate_db = RateDB()
        self.setup_ui()
        self.db = InventoryDB()
        self.vendor_db = VendorDB()
        

        
        self.load_vendors()

    def calculate_price(self):
        try:
            weight = float(self.net_weight.text() or 0)
            price_per_gram = float(self.Price_per_gram.text() or 0)
            price = weight * price_per_gram
            self.price.setText(str(round(price, 2)))
        except (TypeError, ValueError):
            self.price.clear()

    def update_price_per_gram(self):
        metal = self.metal.currentText().strip()
        purity = self.purity.currentText().strip()

        if not metal or not purity:
            self.Price_per_gram.clear()
            return

        rate = self.rate_db.get_rate(metal, purity)
        self.Price_per_gram.setText(str(rate))

    def populate_purity_combo(self, combo_box, metal_name, selected_purity=None):
        metal_name = (metal_name or self.metal.currentText()).strip()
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

    def setup_ui(self):

        main = QVBoxLayout(self)
        main.setContentsMargins(24, 20, 24, 24)
        main.setSpacing(18)

        title = QLabel("Inventory Management")
        title.setStyleSheet("""
            font-size:24px;
            color:#D4AF37;
            font-weight:bold;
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
            QLineEdit, QComboBox, QSpinBox {
                min-height: 30px;
                padding: 4px 8px;
                border: 1px solid #D1D5DB;
                border-radius: 6px;
                background: #FAFAFA;
            }
            QLabel {
                color: #374151;
            }
        """)

        form = QFormLayout(form_container)
        form.setLabelAlignment(Qt.AlignLeft)
        form.setFormAlignment(Qt.AlignTop)
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(10)

        self.product_name = QComboBox()
        self.product_name.addItems([
            "Ring",
            "Necklace",
            "Chain",
            "Pendant",
            "Mangalsutra",
            "Bangle",
            "Bracelet",
            "Earrings",
            "Nose Ring (Nath)",
            "Anklet (Payal)",
            "Toe Ring (Bichiya)",
            "Maang Tikka",
            "Armlet (Bajuband)",
            "Waist Belt (Kamarband)",
            "Choker",
            "Haram (Long Necklace)",
            "Jhumka",
            "Ear Cuff",
            "Brooch",
            "Cufflinks",
            "Coin",
            "Idol / Murti",
            "Locket",
            "Kada",
            "Beads Mala",
            "Wedding Set",
            "Temple Jewellery",
            "Crown (Mukut)",
            "Hair Pin",
            "Pendant Set"
        ])
        self.product_name.setEditable(True)

        self.product_type = QComboBox()
        self.product_type.addItems([
            "Plain",
            "Designed"
        ])

        self.metal = QComboBox()
        self.metal.addItems([
            "Gold",
            "Silver",
            "Diamond",
            "Platinum"
        ])

        self.purity = QComboBox()
        self.purity.setEditable(True)

        self.gross_weight = QLineEdit()
        self.net_weight = QLineEdit()
        
        self.Price_per_gram = QLineEdit()

        self.size = QLineEdit()

        self.no_of_pieces = QSpinBox()
        self.no_of_pieces.setMinimum(1)
        self.no_of_pieces.setMaximum(10000)

        self.compartment_no = QLineEdit()

        self.vendor_name = QComboBox()

        self.quantity = QSpinBox()
        self.quantity.setMinimum(1)
        self.quantity.setMaximum(10000)

        self.price = QLineEdit()

        self.net_weight.textChanged.connect(self.calculate_price)
        self.metal.currentTextChanged.connect(self.on_metal_changed)
        self.metal.currentTextChanged.connect(self.update_price_per_gram)
        self.metal.currentTextChanged.connect(self.calculate_price)
        self.purity.currentTextChanged.connect(self.update_price_per_gram)
        self.purity.currentTextChanged.connect(self.calculate_price)
        self.Price_per_gram.textChanged.connect(self.calculate_price)

        form.addRow(
            "Product Name",
            self.product_name
        )

        form.addRow(
            "Type",
            self.product_type
        )

        form.addRow(
            "Metal",
            self.metal
        )

        form.addRow(
            "Purity",
            self.purity
        )

        form.addRow(
            "Gross Weight",
            self.gross_weight
        )

        form.addRow(
            "Net Weight",
            self.net_weight
        )

        form.addRow(
            "Size",
            self.size
        )

        form.addRow(
            "No. of Pieces",
            self.no_of_pieces
        )

        form.addRow(
            "Compartment No",
            self.compartment_no
        )

        form.addRow(
            "Vendor Name",
            self.vendor_name
        )

        form.addRow(
            "Price per Gram",
            self.Price_per_gram
        )

        form.addRow(
            "Quantity",
            self.quantity
        )

        form.addRow(
            "Price",
            self.price
        )

        btn = QPushButton("Add Inventory & Print Label")

        btn.clicked.connect(
            self.add_inventory
        )

        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.clear_form)

        style_buttons(btn, clear_btn)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        btn_layout.setContentsMargins(0, 0, 0, 0)
        btn_layout.addWidget(btn)
        btn_layout.addWidget(clear_btn)

        main.addWidget(title)
        main.addWidget(form_container)
        main.addLayout(btn_layout)

        main.addStretch(1)

        self.setLayout(main)
        self.on_metal_changed(self.metal.currentText())

    def load_vendors(self, selected_vendor=None):
        self.vendor_name.blockSignals(True)
        self.vendor_name.clear()
        rows = self.vendor_db.get_vendors()
        for row in rows:
            self.vendor_name.addItem(row[1])   # Vendor Name

        if selected_vendor:
            self.vendor_name.setCurrentText(str(selected_vendor))
        elif self.vendor_name.count() > 0:
            self.vendor_name.setCurrentIndex(0)
        self.vendor_name.blockSignals(False)

    def on_metal_changed(self, metal):
        current_purity = self.purity.currentText().strip()
        self.populate_purity_combo(self.purity, metal, current_purity)
        self.update_price_per_gram()

    def add_inventory(self):

        if self.quantity.value() <= 0:
            QMessageBox.warning(self, "Invalid Quantity", "Quantity must be greater than 0.")
            return

        def read_float(field, field_name):
            value = field.text().strip().replace(",", "")
            if not value:
                raise ValueError(f"{field_name} is required.")
            try:
                return float(value)
            except ValueError:
                raise ValueError(f"{field_name} must be a number.")

        try:
            gross_weight = read_float(self.gross_weight, "Gross Weight")
            net_weight = read_float(self.net_weight, "Net Weight")
            price = read_float(self.price, "Price")
            price_per_gram = read_float(self.Price_per_gram, "Price per Gram")

            self.db.add_inventory(
                product_name=self.product_name.currentText(),
                product_type=self.product_type.currentText(),
                metal=self.metal.currentText(),
                purity=self.purity.currentText(),
                gross_weight=gross_weight,
                net_weight=net_weight,
                size=self.size.text().strip(),
                quantity=self.quantity.value(),
                no_of_pieces=self.no_of_pieces.value(),
                compartment_no=self.compartment_no.text().strip(),
                vendor_name=self.vendor_name.currentText(),
                price=price,
                price_per_gram=price_per_gram
            )
        except ValueError as e:
            QMessageBox.warning(self, "Invalid Input", str(e) or "Weight and price must be numeric.")
            return
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not add inventory: {str(e)}")
            return

        self.inventory_changed.emit()
        inventory_rows = self.db.get_inventory()
        if not inventory_rows:
            QMessageBox.warning(
                self,
                "Label Unavailable",
                "Inventory was saved, but its details could not be loaded for printing.",
            )
            self.clear_form()
            return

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
        self.clear_form()

    def clear_form(self):
        self.product_name.setCurrentIndex(0)
        self.product_name.setEditText(self.product_name.itemText(0))
        self.metal.setCurrentIndex(0)
        self.on_metal_changed(self.metal.currentText())
        self.gross_weight.clear()
        self.net_weight.clear()
        self.Price_per_gram.clear()
        self.quantity.setValue(1)
        self.price.clear()
        self.product_type.setCurrentIndex(0)
        self.size.clear()
        self.no_of_pieces.setValue(1)
        self.compartment_no.clear()
        self.load_vendors()

    def showEvent(self, event):
        self.load_vendors()
        self.on_metal_changed(self.metal.currentText())
        super().showEvent(event)


    
