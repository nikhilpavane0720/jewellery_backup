import logging

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *

from db_connection import Database
from dashboard import Dashboard


class LoginWindow(QWidget):

    def __init__(self):
        super().__init__()

        self.db = Database()

        self.setWindowTitle("Jewellery Shop Login")
        self.setFixedSize(450, 550)

        self.setup_ui()

    def setup_ui(self):

        self.setStyleSheet("""
            QWidget{
                background:#F5F7FA;
            }

            QLineEdit{
                padding:12px;
                border:2px solid #D6D6D6;
                border-radius:8px;
                font-size:14px;
            }

            QPushButton{
                background:#D4AF37;
                color:black;
                border:none;
                border-radius:8px;
                padding:12px;
                font-weight:bold;
            }

            QPushButton:hover{
                background:#E8C65A;
            }
        """)

        layout = QVBoxLayout()

        layout.addStretch()

        title = QLabel("JEWELLERY SHOP")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Segoe UI", 20, QFont.Bold))

        subtitle = QLabel("Management System")
        subtitle.setAlignment(Qt.AlignCenter)

        self.username = QLineEdit()
        self.username.setPlaceholderText("Username")

        self.password = QLineEdit()
        self.password.setPlaceholderText("Password")
        self.password.setEchoMode(QLineEdit.Password)

        login_btn = QPushButton("Login")
        login_btn.clicked.connect(self.login)

        layout.addWidget(title)
        layout.addWidget(subtitle)

        layout.addSpacing(30)

        layout.addWidget(self.username)
        layout.addWidget(self.password)

        layout.addSpacing(20)

        layout.addWidget(login_btn)

        layout.addStretch()

        self.setLayout(layout)

    def login(self):

        username = self.username.text().strip()
        password = self.password.text().strip()

        try:
            user = self.db.validate_login(username, password)
            if user:
                self.dashboard = Dashboard(user[3])
                self.dashboard.show()
                self.close()
                return
        except Exception:
            logging.getLogger(__name__).exception("Could not open the application after login")
            QMessageBox.critical(
                self, "Application Error",
                "Could not open Jewellery Shop. See jewellery-shop.log in the application data folder.",
            )
            return

        QMessageBox.warning(
            self, "Login Failed", "Invalid Username or Password"
        )
