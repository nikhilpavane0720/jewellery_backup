from PyQt5.QtCore import QSizeF, Qt
from PyQt5.QtGui import QFont, QPainter, QPageSize
from PyQt5.QtPrintSupport import QPrinter, QPrinterInfo
from PyQt5.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QMessageBox,
    QVBoxLayout,
)


PRINTER_NAMES = ("POSIFLOW PS20", "SR20")
LABEL_SIZE_MM = QSizeF(30, 20)


def build_label_ids(product_id, quantity):
    """Build one printable ID per unit, preserving three-digit minimum padding."""
    return [
        f"{product_id}-{serial:03d}"
        for serial in range(1, int(quantity) + 1)
    ]


class PrintLabelDialog(QDialog):
    def __init__(
        self,
        parent,
        product_id,
        weight,
        quantity,
        product_name="",
        net_weight=None,
        purity="",
    ):
        super().__init__(parent)
        self.product_id = str(product_id)
        self.weight = weight
        self.product_name = product_name
        self.net_weight = weight if net_weight is None else net_weight
        self.purity = purity
        self.label_ids = build_label_ids(self.product_id, quantity)

        self.setWindowTitle("Confirm Label Printing")
        self.setMinimumWidth(360)

        layout = QVBoxLayout(self)
        details = QFormLayout()
        details.addRow("Product ID:", QLabel(self.product_id))
        details.addRow("Product Name:", QLabel(str(self.product_name or "")))
        details.addRow("Net Weight (gm):", QLabel(f"{self.net_weight:g}"))
        details.addRow("Gross Weight (gm):", QLabel(f"{self.weight:g}"))
        details.addRow("Purity:", QLabel(str(self.purity or "")))
        details.addRow("Labels to print:", QLabel(str(len(self.label_ids))))
        layout.addLayout(details)

        buttons = QDialogButtonBox()
        self.print_button = buttons.addButton(
            "Print", QDialogButtonBox.AcceptRole
        )
        buttons.addButton("Cancel", QDialogButtonBox.RejectRole)
        self.print_button.clicked.connect(self.print_labels)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def print_labels(self):
        printer_info = next(
            (
                info
                for info in QPrinterInfo.availablePrinters()
                if info.printerName().casefold()
                in {name.casefold() for name in PRINTER_NAMES}
            ),
            None,
        )
        if printer_info is None:
            QMessageBox.warning(
                self,
                "Printer Unavailable",
                "POSIFLOW PS20 is not installed or available.",
            )
            return

        printer = QPrinter(QPrinter.HighResolution)
        printer.setPrinterName(printer_info.printerName())
        printer.setOutputFormat(QPrinter.NativeFormat)
        printer.setResolution(203)
        printer.setPageSize(
            QPageSize(
                LABEL_SIZE_MM,
                QPageSize.Millimeter,
                "30 x 20 mm label",
                QPageSize.ExactMatch,
            )
        )
        printer.setPageMargins(0, 0, 0, 0, QPrinter.Millimeter)

        painter = QPainter()
        if not painter.begin(printer):
            QMessageBox.warning(
                self,
                "Print Failed",
                f"Could not start printing to '{printer_info.printerName()}'.",
            )
            return

        try:
            painter.setFont(QFont("Arial", 10))
            page_rect = printer.pageRect(QPrinter.DevicePixel)
            for index, label_id in enumerate(self.label_ids):
                if index and not printer.newPage():
                    raise RuntimeError("Could not create the next label page.")
                margin = max(3, int(round(page_rect.width() * 0.04)))
                label_rect = page_rect.adjusted(
                    margin, margin, -margin, -margin
                )
                rows = (
                    (0.00, 0.19, "Devaru Jewellers", 10.0, True),
                    (0.20, 0.39, f"ID: {label_id}", 10.0, False),
                    (
                        0.40,
                        0.58,
                        str(self.product_name or ""),
                        10.0,
                        False,
                    ),
                    (
                        0.59,
                        0.78,
                        f"Net: {self.net_weight:g} gm  "
                        f"Gross: {self.weight:g} gm",
                        10.0,
                        False,
                    ),
                    (
                        0.79,
                        1.00,
                        f"Purity: {self.purity or ''}",
                        10.0,
                        False,
                    ),
                )
                for row_start, row_end, text, point_size, bold in rows:
                    font = QFont("Arial")
                    font.setPointSizeF(point_size)
                    font.setBold(bold)
                    painter.setFont(font)
                    row_rect = label_rect.adjusted(
                        0,
                        round(label_rect.height() * row_start),
                        0,
                        -round(label_rect.height() * (1 - row_end)),
                    )
                    display_text = painter.fontMetrics().elidedText(
                        text, Qt.ElideMiddle, int(row_rect.width())
                    )
                    painter.drawText(
                        row_rect,
                        Qt.AlignCenter | Qt.TextSingleLine,
                        display_text,
                    )

                divider_y = int(
                    round(label_rect.top() + label_rect.height() * 0.195)
                )
                painter.drawLine(
                    int(round(label_rect.left())),
                    divider_y,
                    int(round(label_rect.right())),
                    divider_y,
                )
        except Exception as error:
            QMessageBox.warning(self, "Print Failed", str(error))
            return
        finally:
            painter.end()

        self.accept()
