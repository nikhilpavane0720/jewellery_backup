import logging
import sys
from logging.handlers import RotatingFileHandler

from PyQt5.QtWidgets import QApplication, QMessageBox

from db_connection import get_app_data_dir


def main():
    app = QApplication(sys.argv)
    log_file = None

    def report_error(exc_type, error, traceback):
        logging.getLogger(__name__).error(
            "Unhandled application error", exc_info=(exc_type, error, traceback)
        )
        detail = f" Details were written to {log_file}." if log_file else ""
        QMessageBox.critical(None, "Jewellery Shop Error", f"The operation failed.{detail}")

    sys.excepthook = report_error
    try:
        target = get_app_data_dir() / "jewellery-shop.log"
        handler = RotatingFileHandler(target, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(name)s %(message)s",
            handlers=[handler],
        )
        log_file = target
        from login import LoginWindow

        window = LoginWindow()
        window.show()
    except Exception:
        report_error(*sys.exc_info())
        return 1

    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
