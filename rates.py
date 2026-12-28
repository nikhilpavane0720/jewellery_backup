from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import Qt


from rate_db import RateDB
from button_styles import style_buttons

GOLD_PURITIES = ["24K", "22K", "21K", "18K", "14K"]
SILVER_PURITIES = ["1", "999 (Silver)", "925 (Silver)"]




class RatePage(QWidget):

    def __init__(self):
        super().__init__()
        self.db = RateDB()
        self.setup_ui()
        self.load_rates()

    def setup_ui(self):
        self.setStyleSheet("""

        QWidget{
            background:#f5f6fa;
            font-family:Segoe UI;
        }

        QLabel{
            font-size:14px;
        }

        QLineEdit, QComboBox{
            padding:10px;
            border:2px solid #dcdde1;
            border-radius:8px;
            font-size:14px;
            background:white;
        }

        QFrame{
            background:white;
            border-radius:12px;
        }

        """)

        main_layout = QVBoxLayout()

        title = QLabel("Metal Rates (Per Metal, Per Purity)")
        title.setStyleSheet("""
            font-size:26px;
            font-weight:bold;
            color:#D4AF37;
        """)

        card = QFrame()
        card_layout = QFormLayout()

        self.metal = QComboBox()
        self.metal.addItems(["Gold", "Silver", "Platinum"])

        self.purity = QComboBox()
        self.purity.addItems(GOLD_PURITIES + SILVER_PURITIES)
        self.purity.setEditable(True)

        self.metal.currentTextChanged.connect(self.on_metal_changed)

        self.rate_input = QLineEdit()
        self.rate_input.setPlaceholderText("Price per gram (₹)")

        card_layout.addRow("Metal", self.metal)
        card_layout.addRow("Purity / Carat", self.purity)
        card_layout.addRow("Price / Gram (₹)", self.rate_input)

        card.setLayout(card_layout)

        save_btn = QPushButton("Save / Update Rate")
        save_btn.clicked.connect(self.save_rate)

        delete_btn = QPushButton("Delete Selected Rate")
        delete_btn.clicked.connect(self.delete_rate)

        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.clear_form)

        style_buttons(save_btn, delete_btn, clear_btn)

        btn_layout = QHBoxLayout()
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(delete_btn)
        btn_layout.addWidget(clear_btn)

        self.history_table = QTableWidget()
        self.history_table.setColumnCount(4)
        self.history_table.setHorizontalHeaderLabels([
            "Metal",
            "Purity",
            "Price/Gram",
            "Updated At"
        ])
        self.history_table.horizontalHeader().setStretchLastSection(True)
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.history_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.history_table.setSelectionMode(QTableWidget.SingleSelection)
        self.history_table.cellClicked.connect(self.row_clicked)

        main_layout.addWidget(title)
        main_layout.addSpacing(10)
        main_layout.addWidget(card)
        main_layout.addSpacing(10)
        main_layout.addLayout(btn_layout)
        main_layout.addSpacing(20)

        main_layout.addWidget(self.build_calculator_card())
        main_layout.addSpacing(20)

        history_lbl = QLabel("Current Rates")

        history_lbl.setStyleSheet("font-size:18px; font-weight:bold;")

        main_layout.addWidget(history_lbl)
        main_layout.addWidget(self.history_table)

        self.setLayout(main_layout)

    def build_calculator_card(self):
        """Simple calculator: base rate + purity % -> shows the rate.
        Display only — nothing is saved, nothing else is changed."""

        card = QFrame()
        layout = QVBoxLayout()

        heading = QLabel("Rate Calculator")
        heading.setStyleSheet("font-size:18px; font-weight:bold; color:#1F2937;")

        hint = QLabel("Enter base rate (24K / pure metal) and purity % to see the rate.")
        hint.setStyleSheet("color:#7f8c8d; font-size:12px;")

        form = QFormLayout()

        self.calc_base_rate = QLineEdit()
        self.calc_base_rate.setPlaceholderText("Base Rate per Gram (₹)")
        self.calc_base_rate.textChanged.connect(self.update_calculated_value)

        self.calc_percent = QLineEdit()
        self.calc_percent.setPlaceholderText("Purity % (e.g. 75)")
        self.calc_percent.textChanged.connect(self.update_calculated_value)

        form.addRow("Base Rate (₹/gram)", self.calc_base_rate)
        form.addRow("Purity %", self.calc_percent)

        self.calc_result = QLabel("Rate: ₹ 0.00")
        self.calc_result.setStyleSheet("""
            font-size:20px;
            font-weight:bold;
            color:#D4AF37;
            padding:10px;
        """)
        self.calc_result.setTextInteractionFlags(Qt.TextSelectableByMouse)
        copy_btn = QPushButton("Copy Rate")
        copy_btn.clicked.connect(self.copy_calculated_rate)

        layout.addWidget(heading)
        layout.addWidget(hint)
        layout.addSpacing(8)
        layout.addLayout(form)
        layout.addWidget(self.calc_result)
        layout.addWidget(copy_btn)

        card.setLayout(layout)
        return card

    def update_calculated_value(self):
        try:
            base_rate = float(self.calc_base_rate.text())
        except ValueError:
            base_rate = 0

        try:
            percent = float(self.calc_percent.text())
        except ValueError:
            percent = 0

        rate = round(base_rate * percent / 100, 2)
        self.last_calculated_rate = f"{rate:.2f}"
        self.calc_result.setText(f"Rate: ₹ {rate:.2f}")


    def copy_calculated_rate(self):
        rate_text = getattr(self, "last_calculated_rate", "0.00")
        QApplication.clipboard().setText(rate_text)
    
  

    def on_metal_changed(self, metal):
        current_purity = self.purity.currentText().strip()
        self.purity.blockSignals(True)

        if metal == "Silver":
            self.purity.clear()
            self.purity.addItems(SILVER_PURITIES)
            self.purity.setCurrentText("1")
        else:
            self.purity.clear()
            self.purity.addItems(GOLD_PURITIES + SILVER_PURITIES)
            if current_purity in [self.purity.itemText(i) for i in range(self.purity.count())]:
                self.purity.setCurrentText(current_purity)
            else:
                self.purity.setCurrentIndex(0)

        self.purity.blockSignals(False)

    def load_rates(self):
        rows = self.db.get_all_rates()
        self.history_table.setRowCount(len(rows))

        for row_no, row in enumerate(rows):
            metal, purity, rate, updated_at = row
            self.history_table.setItem(row_no, 0, QTableWidgetItem(str(metal)))
            self.history_table.setItem(row_no, 1, QTableWidgetItem(str(purity)))
            self.history_table.setItem(row_no, 2, QTableWidgetItem(f"₹ {rate}"))
            self.history_table.setItem(row_no, 3, QTableWidgetItem(str(updated_at)))

    def row_clicked(self, row, column):
        metal = self.history_table.item(row, 0).text()
        purity = self.history_table.item(row, 1).text()
        rate_text = self.history_table.item(row, 2).text().replace("₹", "").strip()

        idx = self.metal.findText(metal)
        if idx >= 0:
            self.metal.blockSignals(True)
            self.metal.setCurrentIndex(idx)
            self.metal.blockSignals(False)
            self.on_metal_changed(metal)

        self.purity.setCurrentText(purity)
        self.rate_input.setText(rate_text)

    def save_rate(self):
        try:
            metal = self.metal.currentText().strip()
            purity = self.purity.currentText().strip()
            rate = float(self.rate_input.text())

            if not metal or not purity:
                QMessageBox.warning(self, "Error", "Metal and Purity are required.")
                return

            self.db.add_or_update_rate(metal, purity, rate)
            QMessageBox.information(self, "Success", "Rate Saved Successfully")
            self.load_rates()
            self.clear_form()

        except ValueError:
            QMessageBox.warning(
                self,
                "Error",
                "Please enter a valid numeric rate."
            )

    def delete_rate(self):
        selected_row = self.history_table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Selection Required", "Please select a rate row to delete.")
            return

        metal = self.history_table.item(selected_row, 0).text()
        purity = self.history_table.item(selected_row, 1).text()

        confirm = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Delete rate for {metal} {purity}?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if confirm == QMessageBox.Yes:
            self.db.delete_rate(metal, purity)
            self.load_rates()
            self.clear_form()

    def clear_form(self):
        self.metal.setCurrentIndex(0)
        self.on_metal_changed(self.metal.currentText())
        self.rate_input.clear()
        self.history_table.clearSelection()
