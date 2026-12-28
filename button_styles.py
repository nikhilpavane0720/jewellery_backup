"""Shared button styling based on button label keywords."""

from PyQt5.QtWidgets import QDialogButtonBox, QPushButton

BUTTON_COLOR_RULES = [
    ("add adjustment", "#FFAE6E"),
    ("add customer", "#6FCF97"),
    ("add barcode", "#6FCF97"),
    ("add to cart", "#6FCF97"),
    ("barcode", "#6FCF97"),
    ("print invoice", "#AD5C71"),
    ("view detail", "#C2D6D6"),
    ("clear", "#E4D329"),
    ("delete", "#FF6666"),
    ("edit", "#1591DC"),
    ("update", "#95CCDD"),
    ("save", "#A5E9DD"),
    ("add", "#6FCF97"),
]

LUMINANCE_THRESHOLD = 0.45


def _hex_to_rgb(hex_color):
    hex_color = hex_color.lstrip("#")
    return (
        int(hex_color[0:2], 16),
        int(hex_color[2:4], 16),
        int(hex_color[4:6], 16),
    )


def _relative_luminance(hex_color):
    def adjust(channel):
        c = channel / 255.0
        if c <= 0.03928:
            return c / 12.92
        return ((c + 0.055) / 1.055) ** 2.4

    r, g, b = _hex_to_rgb(hex_color)
    return 0.2126 * adjust(r) + 0.7152 * adjust(g) + 0.0722 * adjust(b)


def _text_color_for_background(bg_color):
    return "#FFFFFF" if _relative_luminance(bg_color) < LUMINANCE_THRESHOLD else "#000000"


def _darker(hex_color, factor=0.88):
    r, g, b = _hex_to_rgb(hex_color)
    return f"#{int(r * factor):02X}{int(g * factor):02X}{int(b * factor):02X}"


def button_background_color(text):
    normalized = (text or "").strip().lower()
    for keyword, color in BUTTON_COLOR_RULES:
        if keyword in normalized:
            return color
    return None


def style_button(button):
    if button is None:
        return

    bg = button_background_color(button.text())
    if not bg:
        return

    fg = _text_color_for_background(bg)
    hover = _darker(bg)
    button.setStyleSheet(
        f"""
        QPushButton {{
            background-color: {bg};
            color: {fg};
            font-weight: bold;
            border: none;
            border-radius: 8px;
            padding: 8px 14px;
        }}
        QPushButton:hover {{
            background-color: {hover};
        }}
        """
    )


def style_buttons(*buttons):
    for button in buttons:
        style_button(button)


def style_dialog_button_box(button_box):
    if button_box is None:
        return

    save_btn = button_box.button(QDialogButtonBox.Save)
    if save_btn:
        style_button(save_btn)
