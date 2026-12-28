from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import QRegExpValidator

from customer_db import CustomerDB
from button_styles import style_buttons


class CustomerPage(QWidget):

    open_customer_detail = pyqtSignal(int)
    customer_created = pyqtSignal(int)

    def __init__(self):

        super().__init__()

        self.db = CustomerDB()

        self.setup_ui()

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
        title = QLabel("Customer Management")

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

        form_layout.setContentsMargins(0, 15, 0, 0)
        form_layout.setHorizontalSpacing(10)
        form_layout.setVerticalSpacing(15)

        # ==========================================
        # CUSTOMER NAME
        # ==========================================
        name_label = QLabel("Customer Name")

        self.name = QLineEdit()

        form_layout.addWidget(name_label, 0, 0)
        form_layout.addWidget(self.name, 0, 1)

        # ==========================================
        # MOBILE
        # ==========================================
        mobile_label = QLabel("Mobile")

        self.mobile = QLineEdit()

        self.mobile.setValidator(
            QRegExpValidator(
                QRegExp(r"\d{0,10}"),
                self
            )
        )

        form_layout.addWidget(mobile_label, 1, 0)
        form_layout.addWidget(self.mobile, 1, 1)

        # ==========================================
        # ADDRESS
        # ==========================================
        address_label = QLabel("Address")

        self.address = QTextEdit()

        self.address.setFixedHeight(60)

        form_layout.addWidget(address_label, 2, 0)
        form_layout.addWidget(self.address, 2, 1)

        # ==========================================
        # BIRTHDATE
        # ==========================================
        birthdate_label = QLabel("Birthdate")

        self.birthdate = QDateEdit()

        self.birthdate.setCalendarPopup(True)

        self.birthdate.setDisplayFormat("yyyy-MM-dd")

        self.birthdate.setDate(QDate.currentDate())

        form_layout.addWidget(birthdate_label, 3, 0)
        form_layout.addWidget(self.birthdate, 3, 1)

        # ==========================================
        # LABEL COLUMN WIDTH
        # ==========================================
        form_layout.setColumnMinimumWidth(0, 95)

        # Prevent vertical expansion of form rows
        form_layout.setRowStretch(0, 0)
        form_layout.setRowStretch(1, 0)
        form_layout.setRowStretch(2, 0)
        form_layout.setRowStretch(3, 0)

        # ==========================================
        # ADD FORM TO MAIN LAYOUT
        # ==========================================
        main_layout.addLayout(form_layout)

        # ==========================================
        # BUTTONS
        # ==========================================
        btn = QPushButton("Add Customer")

        btn.clicked.connect(self.add_customer)

        clear_btn = QPushButton("Clear")

        clear_btn.clicked.connect(self.clear_form)

        form_btn_layout = QHBoxLayout()

        form_btn_layout.setSpacing(8)

        form_btn_layout.addWidget(btn)
        form_btn_layout.addWidget(clear_btn)

        # Apply existing button styling
        style_buttons(btn, clear_btn)

        # ==========================================
        # ADD BUTTONS TO MAIN LAYOUT
        # ==========================================
        main_layout.addLayout(form_btn_layout)

        # ==========================================
        # IMPORTANT:
        # ALL REMAINING SPACE GOES BELOW
        # ==========================================
        main_layout.addStretch(1)

        # ==========================================
        # SET MAIN LAYOUT
        # ==========================================
        self.setLayout(main_layout)

    # ==========================================
    # VIEW CUSTOMER DETAILS
    # ==========================================
    def view_details(self):

        selected_row = self.table.currentRow()

        if selected_row < 0:

            QMessageBox.warning(
                self,
                "Selection Required",
                "Please select a customer to view."
            )

            return

        customer_id = int(
            self.table.item(selected_row, 0).text()
        )

        self.open_customer_detail.emit(customer_id)

    # ==========================================
    # ADD CUSTOMER
    # ==========================================
    def add_customer(self):

        name = self.name.text().strip()

        mobile = self.mobile.text().strip()

        # Check name
        if not name:

            QMessageBox.warning(
                self,
                "Missing Data",
                "Name is required."
            )

            return

        # Validate mobile number
        is_valid, message = self.db.validate_contact_number(mobile)

        if not is_valid:

            QMessageBox.warning(
                self,
                "Invalid Contact Number",
                message
            )

            return

        try:

            customer_id = self.db.add_customer(
                name,
                mobile,
                self.address.toPlainText(),
                self.birthdate.date().toString("yyyy-MM-dd")
            )

        except Exception as e:

            QMessageBox.warning(
                self,
                "Error",
                f"Could not add customer: {str(e)}"
            )

            return

        QMessageBox.information(
            self,
            "Success",
            "Customer added successfully."
        )

        self.clear_form()

        self.customer_created.emit(customer_id)

    # ==========================================
    # CLEAR FORM
    # ==========================================
    def clear_form(self):

        self.name.clear()

        self.mobile.clear()

        self.address.clear()

        self.birthdate.setDate(
            QDate.currentDate()
        )

    # ==========================================
    # SHOW EVENT
    # ==========================================
    def showEvent(self, event):

        super().showEvent(event)