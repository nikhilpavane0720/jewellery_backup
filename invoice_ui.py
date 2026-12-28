from datetime import datetime
from html import escape
from pathlib import Path
import re

from billing_db import BillingDB


def _cell_text(value, chunk_size=24):
    text = str(value if value is not None else "")
    parts = re.split(r"(\s+)", text)
    escaped_parts = []

    for part in parts:
        if part.isspace():
            escaped_parts.append(part)
            continue

        chunks = [
            escape(part[index:index + chunk_size])
            for index in range(0, len(part), chunk_size)
        ]
        escaped_parts.append("&#8203;".join(chunks))

    return "".join(escaped_parts)


def _column_widths(items):
    product_length = max(
        (len(str(item[3] or "")) for item in items),
        default=0,
    )
    purity_length = max(
        (len(str(item[5] or "")) for item in items),
        default=0,
    )
    product_width = min(
        36,
        max(25, 25 + round(max(0, product_length - 20) * 0.16)),
    )
    purity_width = min(
        14,
        max(9, 9 + round(max(0, purity_length - 6) * 0.45)),
    )
    excess = product_width + purity_width - 40

    reduction = min(excess, product_width - 25)
    product_width -= reduction
    excess -= reduction
    purity_width -= min(excess, purity_width - 9)

    return [4, product_width, purity_width, 5, 11, 13, 12, 100 - (
        4 + product_width + purity_width + 5 + 11 + 13 + 12
    )]


def _money(value):
    try:
        return f"Rs. {float(value):,.2f}"
    except (TypeError, ValueError):
        return "Rs. 0.00"


def _text(value):
    return escape(str(value if value is not None else ""))


def _format_date(value):
    if not value:
        return ""

    raw_date = str(value)
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw_date, fmt).strftime("%d %b %Y, %I:%M %p")
        except ValueError:
            continue

    return _text(raw_date)


def _under_thousand(number):
    small_numbers = (
        "Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven",
        "Eight", "Nine", "Ten", "Eleven", "Twelve", "Thirteen",
        "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen",
        "Nineteen",
    )
    tens = (
        "", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty",
        "Seventy", "Eighty", "Ninety",
    )
    words = []

    if number >= 100:
        words.extend((small_numbers[number // 100], "Hundred"))
        number %= 100
    if number >= 20:
        words.append(tens[number // 10])
        number %= 10
    if number:
        words.append(small_numbers[number])

    return " ".join(words)


def _number_to_words(number):
    if number == 0:
        return "Zero"

    scales = ("", "Thousand", "Lakh", "Crore", "Arab", "Kharab", "Neel")
    groups = []
    scale_index = 0

    while number:
        group_size = 3 if scale_index == 0 else 2
        group = number % (10 ** group_size)
        number //= 10 ** group_size

        if group:
            group_words = _under_thousand(group)
            scale = scales[scale_index] if scale_index < len(scales) else ""
            groups.append(" ".join(part for part in (group_words, scale) if part))
        scale_index += 1

    return " ".join(reversed(groups))


def _amount_in_words(value):
    amount = float(value or 0)
    paise_total = int(round(abs(amount) * 100))
    rupees, paise = divmod(paise_total, 100)
    words = f"Rupees {_number_to_words(rupees)}"
    if paise:
        words += f" and {_number_to_words(paise)} Paise"
    if amount < 0:
        words = f"Minus {words}"
    return f"{words} Only"


def _item_adjustments(item_id, item, cart_adjustments):
    adjustments = list(cart_adjustments.get(item_id, []))
    if not adjustments:
        saved_discount = float(item[9] or 0)
        if saved_discount > 0:
            adjustments.append({
                "name": "Discount",
                "type": "SUBTRACT",
                "amount": saved_discount
            })
    return adjustments


def _adjustment_rows(adjustments, label_colspan=6):
    rows = []
    for adj in adjustments or []:
        prefix = "+" if adj.get("type") == "ADD" else "-"
        rows.append(f"""
            <tr class="adjustment-row">
                <td width="4%"></td>
                <td colspan="{label_colspan}" class="adjustment-label">
                    {prefix} {_cell_text(adj.get("name", ""))}
                </td>
                <td width="15%" class="num">{_cell_text(_money(adj.get("amount", 0)))}</td>
            </tr>
        """)
    return "\n".join(rows)


def build_invoice_html(order, items, cart_adjustments=None, order_adjustments=None):
    cart_adjustments = cart_adjustments or {}
    order_adjustments = order_adjustments or []
    items = list(items)
    column_widths = _column_widths(items)
    billing_info = BillingDB().get_billing_info()

    registered_shop_name = billing_info[1] if billing_info else ""
    shop_address = billing_info[2] if billing_info else "Bajarpeth Uttur"
    shop_contact = billing_info[3] if billing_info else "7083935049"
    shop_gst = billing_info[4] if billing_info else ""
    bill_number = order[0] if len(order) > 0 else ""
    customer_name = order[1] if len(order) > 1 else ""
    order_date = order[2] if len(order) > 2 else ""
    subtotal = float((order[3] or 0) if len(order) > 3 else 0)
    discount_total = float((order[4] or 0) if len(order) > 4 else 0)
    exchange_total = float((order[5] or 0) if len(order) > 5 else 0)
    final_amount = float((order[6] or 0) if len(order) > 6 else 0)
    paid_amount = float((order[7] or 0) if len(order) > 7 else 0)
    remaining_amount = float((order[8] or 0) if len(order) > 8 else 0)
    phone_number = order[9] if len(order) > 9 else ""

    item_rows = []
    for index, item in enumerate(items, start=1):
        item_id = item[0]
        product_name = item[3]
        purity = item[5]
        weight = float(item[6] or 0)
        price = float(item[7] or 0)
        labour = float(item[8] or 0)
        exchange = float(item[13] or 0)
        amount = float(item[14] or 0)
        price_per_gram = round(price / weight, 2) if weight > 0 else price

        adjustments = _item_adjustments(item_id, item, cart_adjustments)
        adj_rows = _adjustment_rows(adjustments)
        if exchange:
            adj_rows += f"""
                <tr class="adjustment-row">
                    <td width="4%"></td>
                    <td colspan="6" class="adjustment-label">Exchange value</td>
                    <td width="15%" class="num">{_cell_text(_money(exchange))}</td>
                </tr>
            """

        item_rows.append(f"""
            <tr class="item-row">
                <td width="{column_widths[0]}%" class="center">{_cell_text(f"{index:02d}")}</td>
                <td width="{column_widths[1]}%" class="product-name">{_cell_text(product_name, 20)}</td>
                <td width="{column_widths[2]}%" class="center">{_cell_text(purity, 10)}</td>
                <td width="{column_widths[3]}%" class="center">1</td>
                <td width="{column_widths[4]}%" class="center">{_cell_text(f"{weight:,.2f}")}</td>
                <td width="{column_widths[5]}%" class="num">{_cell_text(_money(price_per_gram))}</td>
                <td width="{column_widths[6]}%" class="num">{_cell_text(_money(labour))}</td>
                <td width="{column_widths[7]}%" class="num item-total">{_cell_text(_money(amount))}</td>
            </tr>
            {adj_rows}
        """)

    items_body = "\n".join(item_rows) if item_rows else """
        <tr><td colspan="8" class="empty">No products found</td></tr>
    """

    summary_rows = [f"""
        <tr>
            <td>Item total</td>
            <td class="num">{_cell_text(_money(subtotal))}</td>
        </tr>
        <tr>
            <td>Exchange shown</td>
            <td class="num">{_cell_text(_money(exchange_total))}</td>
        </tr>
    """]

    if order_adjustments:
        for adj in order_adjustments:
            prefix = "+" if adj.get("type") == "ADD" else "-"
            summary_rows.append(f"""
                <tr>
                    <td>{prefix} {_cell_text(adj.get("name", ""))}</td>
                    <td class="num">{_cell_text(_money(adj.get("amount", 0)))}</td>
                </tr>
            """)
    elif discount_total > 0:
        summary_rows.append(f"""
            <tr>
                <td>Discount</td>
                <td class="num">{_cell_text(_money(discount_total))}</td>
            </tr>
        """)

    summary_rows.extend((
        f"""
            <tr>
                <td>Amount paid</td>
                <td class="num">{_cell_text(_money(paid_amount))}</td>
            </tr>
        """,
        f"""
            <tr class="balance-row">
                <td>Balance shown</td>
                <td class="num">{_cell_text(_money(remaining_amount))}</td>
            </tr>
        """,
    ))

    if remaining_amount <= 0:
        payment_status = "PAID"
    elif paid_amount > 0:
        payment_status = "PARTIALLY PAID"
    else:
        payment_status = "OUTSTANDING"

    logo_path = Path(__file__).with_name("jewellery_necklace_logo.svg").resolve().as_uri()
    registered_name_html = (
        f'<div class="registered-name">{_text(registered_shop_name)}</div>'
        if registered_shop_name else ""
    )

    return f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
    @page {{
        size: A4;
        margin: 12mm;
    }}

    body {{
        margin: 0;
        color: #382b31;
        background: #fffaf8;
        font-family: "Segoe UI", Arial, Helvetica, sans-serif;
        font-size: 9pt;
    }}

    .invoice {{
        width: 100%;
        border-top: 5px solid #702044;
        border-bottom: 5px solid #702044;
        box-sizing: border-box;
    }}

    .brand-header {{
        width: 100%;
        width: 100%;
        border: 1px solid #e6d9df;
        border-left: 6px solid #702044;
        border-radius: 8px;
        border-collapse: separate;
        border-spacing: 0;
        margin: 0 0 10px 0;
        page-break-inside: avoid;
    }}

    .brand-header td {{
        vertical-align: middle;
        padding: 10px 7px;
    }}

    .logo-cell {{
        width: 68px;
        text-align: center;
    }}

    .necklace-logo {{
        width: 58px;
        height: 56px;
    }}

    .brand-copy {{
        padding-left: 2px !important;
    }}

    .shop-title {{
        margin: 0;
        color: #542039;
        font-size: 19pt;
        font-weight: 700;
        line-height: 1.15;
        white-space: normal;
        word-wrap: break-word;
    }}

    .registered-name {{
        margin-top: 3px;
        color: #a87c38;
        font-size: 8pt;
        font-weight: 700;
    }}

    .tagline {{
        margin-top: 5px;
        color: #9c7439;
        font-size: 7.5pt;
        font-weight: 700;
        letter-spacing: 0.5px;
    }}

    .quality-line {{
        margin-top: 4px;
        color: #81747b;
        font-size: 7.5pt;
    }}

    .invoice-meta {{
        width: 29%;
        padding: 9px 10px !important;
        border-radius: 7px;
        background: #f7eff3;
        text-align: right;
    }}

    .invoice-label {{
        color: #702044;
        font-size: 10pt;
        font-weight: 700;
    }}

    .bill-number {{
        margin-top: 5px;
        padding: 4px 6px;
        color: #382b31;
        background: #ffffff;
        font-weight: 700;
        word-wrap: break-word;
        overflow-wrap: break-word;
    }}

    .date {{
        margin-top: 5px;
        color: #81747b;
        font-size: 8pt;
    }}

    .shop-strip {{
        width: 100%;
        border-collapse: separate;
        border-spacing: 0;
        margin-bottom: 10px;
        color: #ffffff;
        background: #702044;
        page-break-inside: avoid;
    }}

    .shop-strip td {{
        padding: 7px 10px;
        vertical-align: middle;
        font-size: 8pt;
    }}

    .shop-strip .owner {{
        font-weight: 700;
    }}

    .shop-strip .address {{
        text-align: right;
    }}

    .customer-card {{
        width: 100%;
        border: 1px solid #e6d9df;
        border-radius: 7px;
        border-collapse: separate;
        border-spacing: 0;
        margin-bottom: 14px;
        page-break-inside: avoid;
    }}

    .customer-heading {{
        padding: 6px 10px;
        color: #702044;
        background: #f7eff3;
        font-weight: 700;
        font-size: 8pt;
    }}

    .customer-detail {{
        padding: 6px 10px 9px 10px;
        line-height: 1.4;
    }}

    .customer-name {{
        color: #542039;
        font-size: 10pt;
        font-weight: 700;
    }}

    .section-heading {{
        margin: 12px 0 7px 0;
        color: #542039;
        font-size: 10pt;
        font-weight: 700;
    }}

    .section-note {{
        float: right;
        color: #81747b;
        font-size: 7.5pt;
        font-weight: 400;
    }}

    .items {{
        width: 100%;
        border-collapse: collapse;
        table-layout: fixed;
        border-spacing: 0;
    }}

    .items th {{
        padding: 7px 3px;
        border: 1px solid #702044;
        color: #ffffff;
        background: #702044;
        font-size: 7pt;
        font-weight: 700;
        text-align: center;
        vertical-align: middle;
        line-height: 1.15;
        white-space: normal;
        word-wrap: break-word;
        overflow-wrap: break-word;
    }}

    .items td {{
        padding: 7px 4px;
        border-bottom: 1px solid #e6d9df;
        color: #382b31;
        font-size: 8pt;
        line-height: 1.25;
        vertical-align: top;
        white-space: normal;
        word-wrap: break-word;
        overflow-wrap: break-word;
        page-break-inside: avoid;
    }}

    .items tbody tr:nth-child(even) td {{
        background: #fcf7fa;
    }}

    .items .product-name {{
        color: #542039;
        font-weight: 700;
    }}

    .items .adjustment-row td {{
        padding-top: 4px;
        padding-bottom: 4px;
        color: #81747b;
        background: #f7eff3;
        font-size: 7.5pt;
    }}

    .adjustment-label {{
        padding-left: 16px !important;
        text-align: left;
    }}

    .num {{
        text-align: right;
    }}

    .center {{
        text-align: center;
    }}

    .empty {{
        padding: 14px !important;
        color: #81747b !important;
        text-align: center;
    }}

    .payment-panels {{
        width: 100%;
        border-collapse: separate;
        border-spacing: 8px 0;
        margin: 13px 0 0 0;
        page-break-inside: avoid;
    }}

    .payment-panels > tbody > tr > td {{
        width: 50%;
        padding: 11px 13px;
        border-radius: 7px;
        vertical-align: top;
        page-break-inside: avoid;
    }}

    .payment-breakdown {{
        background: #f7eff3;
    }}

    .payment-breakdown-title {{
        margin-bottom: 7px;
        color: #702044;
        font-weight: 700;
        font-size: 9pt;
    }}

    .payment-rows {{
        width: 100%;
        border-collapse: collapse;
    }}

    .payment-rows td:first-child {{
        width: 68%;
        padding-right: 5px;
    }}

    .payment-rows td:last-child {{
        width: 32%;
    }}

    .payment-rows td {{
        padding: 5px 0;
        border-bottom: 1px solid #e6d9df;
        font-size: 8pt;
        word-wrap: break-word;
        overflow-wrap: break-word;
    }}

    .payment-rows .balance-row td {{
        border-bottom: 0;
        color: #542039;
        font-weight: 700;
    }}

    .final-panel {{
        color: #ffffff;
        background: #702044;
    }}

    .final-label {{
        color: #ead9e1;
        font-size: 8pt;
        font-weight: 700;
    }}

    .final-amount {{
        padding: 17px 0 12px 0;
        border-bottom: 1px solid #c6a05d;
        color: #ffffff;
        font-size: 19pt;
        font-weight: 700;
        word-wrap: break-word;
        overflow-wrap: break-word;
    }}

    .status-label {{
        padding-top: 10px;
        color: #ead9e1;
        font-size: 8pt;
    }}

    .status {{
        padding-top: 5px;
        font-size: 9pt;
        font-weight: 700;
    }}

    .words {{
        margin-top: 15px;
        page-break-inside: avoid;
    }}

    .words-label {{
        color: #702044;
        font-size: 8pt;
        font-weight: 700;
    }}

    .words-value {{
        margin-top: 7px;
        color: #382b31;
        font-weight: 700;
        line-height: 1.35;
        overflow-wrap: break-word;
        word-wrap: break-word;
    }}

    .closing {{
        width: 100%;
        border-collapse: collapse;
        border-top: 1px solid #c6a05d;
        margin-top: 15px;
        padding-top: 8px;
        page-break-inside: avoid;
    }}

    .closing td {{
        padding-top: 10px;
        vertical-align: bottom;
    }}

    .thanks {{
        color: #542039;
        font-weight: 700;
    }}

    .thanks-note {{
        padding-top: 5px;
        color: #81747b;
        font-size: 8pt;
    }}

    .signature {{
        width: 32%;
        text-align: right;
        color: #542039;
        font-size: 8pt;
        font-weight: 700;
    }}

    .signature-line {{
        width: 100%;
        height: 18px;
        border-bottom: 1px solid #81747b;
        margin-bottom: 5px;
    }}

    .footer {{
        padding: 5px 8px 0 8px;
        color: #ffffff;
        background: #702044;
        font-size: 7pt;
        font-weight: 700;
        text-align: right;
    }}
</style>
</head>
<body>
    <div class="invoice">
        <table class="brand-header" width="100%">
            <tbody><tr>
                <td class="logo-cell">
                    <img class="necklace-logo" src="{logo_path}" alt="Jewellery necklace">
                </td>
                <td class="brand-copy">
                    <h1 class="shop-title">DEVARU JEWELLERS UTTUR</h1>
                    {registered_name_html}
                    <div class="tagline">GOLD | SILVER | BRIDAL JEWELLERY</div>
                    <div class="quality-line">Quality | Trust | Service</div>
                </td>
                <td class="invoice-meta">
                    <div class="invoice-label">JEWELLERY INVOICE</div>
                    <div class="bill-number">BILL NO. {_cell_text(bill_number)}</div>
                    <div class="date">{_format_date(order_date)}</div>
                </td>
            </tr></tbody>
        </table>

        <table class="shop-strip" width="100%">
            <tbody><tr>
                <td class="owner">SHUBHAM DEVARU - {_text(shop_contact)}</td>
                <td class="address">
                    {_text(shop_address)}
                    {f' | GST: {_text(shop_gst)}' if shop_gst else ''}
                </td>
            </tr></tbody>
        </table>

        <table class="customer-card" width="100%">
            <tbody>
                <tr>
                    <td class="customer-heading" aria-label="Customer Information">BILL TO / CUSTOMER</td>
                </tr>
                <tr><td class="customer-detail">
                    <span class="customer-name">{_text(customer_name)}</span><br>
                    Mobile: {_text(phone_number)}
                </td></tr>
            </tbody>
        </table>

        <div class="section-heading">
            PURCHASE DETAILS
            <span class="section-note">All weights in grams | Amounts in INR</span>
        </div>
        <table class="items" width="100%">
            <thead>
                <tr>
                    <th width="{column_widths[0]}%">#</th>
                    <th width="{column_widths[1]}%">Description</th>
                    <th width="{column_widths[2]}%">Purity</th>
                    <th width="{column_widths[3]}%">Qty</th>
                    <th width="{column_widths[4]}%">Net wt.</th>
                    <th width="{column_widths[5]}%">Rate / g</th>
                    <th width="{column_widths[6]}%">Charges</th>
                    <th width="{column_widths[7]}%">Amount</th>
                </tr>
            </thead>
            <tbody>
                {items_body}
            </tbody>
        </table>

        <table class="payment-panels" width="100%">
            <tbody><tr>
                <td class="payment-breakdown">
                    <div class="payment-breakdown-title">PAYMENT SUMMARY</div>
                    <table class="payment-rows" width="100%"><tbody>
                        {"".join(summary_rows)}
                    </tbody></table>
                </td>
                <td class="final-panel">
                    <div class="final-label">FINAL AMOUNT (AS PROVIDED)</div>
                    <div class="final-amount">{_cell_text(_money(final_amount))}</div>
                    <div class="status-label">Payment status</div>
                    <div class="status">{payment_status}</div>
                </td>
            </tr></tbody>
        </table>

        <div class="words">
            <div class="words-label">AMOUNT IN WORDS</div>
            <div class="words-value">{_text(_amount_in_words(final_amount))}</div>
        </div>

        <table class="closing" width="100%">
            <tbody><tr>
                <td>
                    <div class="thanks">Thank you for choosing Devaru Jewellers.</div>
                    <div class="thanks-note">We value your trust and look forward to serving you again.</div>
                </td>
                <td class="signature">
                    <div class="signature-line"></div>
                    Authorized Signatory
                </td>
            </tr></tbody>
        </table>
        <div class="footer">DEVARU JEWELLERS UTTUR</div>
    </div>
</body>
</html>
"""
