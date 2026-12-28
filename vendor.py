import logging

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import QRegExpValidator

from vendor_db import VendorDB
from button_styles import style_buttons


class VendorPage(QWidget):

    vendor_created = pyqtSignal(int)

    def __init__(self):

        super().__init__()

        self.db = VendorDB()

        self.setup_ui()
        self.load_vendors()

    def setup_ui(self):

        # ==========================================
        # MAIN LAYOUT
        # ==========================================
        main_layout = QVBoxLayout()

        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(10)

        # ==========================================
        # TITLE
        # ==========================================
        title = QLabel("Vendor Management")

        title.setStyleSheet("""
            font-size: 24px;
            font-weight: bold;
            color: #D4AF37;
        """)

        main_layout.addWidget(title)

        # ==========================================
        # FORM LAYOUT
        # ==========================================
        form_layout = QGridLayout()

        form_layout.setContentsMargins(0, 10, 0, 0)
        form_layout.setHorizontalSpacing(10)
        form_layout.setVerticalSpacing(10)

        # ==========================================
        # VENDOR NAME
        # ==========================================
        vendor_name_label = QLabel("Vendor Name")

        self.name = QLineEdit()

        form_layout.addWidget(
            vendor_name_label,
            0,
            0
        )

        form_layout.addWidget(
            self.name,
            0,
            1
        )

        # ==========================================
        # CONTACT
        # ==========================================
        contact_label = QLabel("Contact")

        self.contact = QLineEdit()

        self.contact.setValidator(
            QRegExpValidator(
                QRegExp(r"\d{0,10}"),
                self
            )
        )

        form_layout.addWidget(
            contact_label,
            1,
            0
        )

        form_layout.addWidget(
            self.contact,
            1,
            1
        )

        # ==========================================
        # ADDRESS
        # ==========================================
        address_label = QLabel("Address")

        self.address = QTextEdit()

        # IMPORTANT:
        # Keep address normal height.
        # Do NOT allow it to expand vertically.
        self.address.setFixedHeight(60)

        form_layout.addWidget(
            address_label,
            2,
            0
        )

        form_layout.addWidget(
            self.address,
            2,
            1
        )

        # ==========================================
        # LABEL COLUMN WIDTH
        # ==========================================
        form_layout.setColumnMinimumWidth(
            0,
            85
        )

        # Prevent form rows from expanding
        form_layout.setRowStretch(0, 0)
        form_layout.setRowStretch(1, 0)
        form_layout.setRowStretch(2, 0)

        # ==========================================
        # ADD FORM
        # ==========================================
        main_layout.addLayout(form_layout)

        # ==========================================
        # BUTTONS
        # ==========================================
        add_btn = QPushButton("Add Vendor")

        add_btn.clicked.connect(
            self.add_vendor
        )

        clear_btn = QPushButton("Clear")

        clear_btn.clicked.connect(
            self.clear_form
        )

        button_layout = QHBoxLayout()

        button_layout.setSpacing(8)

        button_layout.addWidget(add_btn)
        button_layout.addWidget(clear_btn)

        # Existing button styling
        style_buttons(
            add_btn,
            clear_btn
        )

        # ==========================================
        # ADD BUTTONS
        # ==========================================
        main_layout.addLayout(
            button_layout
        )

        gold_layout = QGridLayout()
        gold_layout.setHorizontalSpacing(10)
        gold_layout.setVerticalSpacing(10)

        self.vendor_select = QComboBox()
        self.gold_given = QLineEdit()
        self.gold_given.setPlaceholderText("0")
        self.gold_taken = QLineEdit()
        self.gold_taken.setPlaceholderText("0")
        submit_gold_btn = QPushButton("Submit")
        submit_gold_btn.clicked.connect(self.submit_gold_transaction)
        style_buttons(submit_gold_btn)

        gold_layout.addWidget(QLabel("Vendor"), 0, 0)
        gold_layout.addWidget(self.vendor_select, 0, 1)
        gold_layout.addWidget(QLabel("Gold Given (gm)"), 1, 0)
        gold_layout.addWidget(self.gold_given, 1, 1)
        gold_layout.addWidget(QLabel("Gold Taken (gm)"), 2, 0)
        gold_layout.addWidget(self.gold_taken, 2, 1)
        gold_layout.addWidget(submit_gold_btn, 3, 1)
        main_layout.addLayout(gold_layout)

        # ==========================================
        # IMPORTANT
        # ALL EXTRA SPACE GOES BELOW
        # ==========================================
        main_layout.addStretch(1)

        # ==========================================
        # SET LAYOUT
        # ==========================================
        self.setLayout(
            main_layout
        )

    def load_vendors(self, selected_vendor_id=None):
        self.vendor_select.blockSignals(True)
        self.vendor_select.clear()
        self.vendor_select.addItem("Select Vendor", None)
        for vendor in self.db.get_vendors():
            self.vendor_select.addItem(vendor[1], vendor[0])
        if selected_vendor_id is not None:
            index = self.vendor_select.findData(selected_vendor_id)
            if index >= 0:
                self.vendor_select.setCurrentIndex(index)
        self.vendor_select.blockSignals(False)

    def submit_gold_transaction(self):
        vendor_id = self.vendor_select.currentData()
        if vendor_id is None:
            QMessageBox.warning(self, "Vendor Required", "Please select a vendor.")
            return

        try:
            gold_given = float(self.gold_given.text().strip() or 0)
            gold_taken = float(self.gold_taken.text().strip() or 0)
            self.db.add_gold_transaction(vendor_id, gold_given, gold_taken)
        except ValueError as e:
            QMessageBox.warning(self, "Invalid Input", str(e))
            return
        except Exception as e:
            logging.getLogger(__name__).exception("Page operation failed")
            QMessageBox.warning(self, "Error", f"Could not save gold transaction: {str(e)}")
            return

        self.gold_given.clear()
        self.gold_taken.clear()
        QMessageBox.information(self, "Success", "Gold transaction recorded.")

    # ==========================================
    # ADD VENDOR
    # ==========================================
    def add_vendor(self):

        name = self.name.text().strip()

        contact = self.contact.text().strip()

        address = self.address.toPlainText().strip()

        # ==========================================
        # VALIDATE VENDOR NAME
        # ==========================================
        if not name:

            QMessageBox.warning(
                self,
                "Missing Data",
                "Vendor name is required."
            )

            return

        # ==========================================
        # VALIDATE CONTACT
        # ==========================================
        if not contact:

            QMessageBox.warning(
                self,
                "Missing Data",
                "Contact number is required."
            )

            return

        # ==========================================
        # SAVE VENDOR
        # ==========================================
        try:

            vendor_id = self.db.add_vendor(
                name,
                contact,
                address
            )

        except Exception as e:
            logging.getLogger(__name__).exception("Page operation failed")

            QMessageBox.warning(
                self,
                "Error",
                f"Could not add vendor: {str(e)}"
            )

            return

        # ==========================================
        # SUCCESS
        # ==========================================
        QMessageBox.information(
            self,
            "Success",
            "Vendor added successfully."
        )

        # Clear form
        self.clear_form()

        # Notify parent
        self.vendor_created.emit(
            vendor_id
        )
        self.load_vendors(vendor_id)

    # ==========================================
    # CLEAR FORM
    # ==========================================
    def clear_form(self):

        self.name.clear()

        self.contact.clear()

        self.address.clear()

    def showEvent(self, event):
        selected_vendor_id = self.vendor_select.currentData()
        self.load_vendors(selected_vendor_id)
        super().showEvent(event)