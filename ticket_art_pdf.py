"""Localized A4 artwork for festival tickets with editable text."""

import io
import json
from pathlib import Path
from xml.sax.saxutils import escape

import qrcode
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

from ticketing import ticket_checkin_url


_ROOT = Path(__file__).resolve().parent
_ART = _ROOT / "assets" / "ticket_templates"
_COPY = json.loads((_ART / "third_batch_copy.json").read_text(encoding="utf-8"))
_WEEKEND_COPY = json.loads((_ART / "weekend_copy.json").read_text(encoding="utf-8"))
_FAMILY_COPY = json.loads((_ART / "family_copy.json").read_text(encoding="utf-8"))
_LOGO = _ROOT / "static" / "icons" / "favicon.png"
pdfmetrics.registerFont(TTFont("HimTicketBody", str(_ROOT / "static/fonts/Abel-Regular.ttf")))

_WIDTH, _HEIGHT = landscape(A4)
_MARGIN = 22
_ART_WIDTH, _ART_HEIGHT = _WIDTH - 2 * _MARGIN, _HEIGHT - 2 * _MARGIN
_CREAM, _DARK = HexColor("#fef0cf"), HexColor("#1b241b")
_QR_INK, _QR_PAPER = HexColor("#101510"), HexColor("#eee0c4")


def _x(value):
    return _MARGIN + _ART_WIDTH * value / 1000


def _top(value):
    return _MARGIN + _ART_HEIGHT * value / 884


def _style(size, leading, *, bold=False, centered=True, color=_CREAM):
    return ParagraphStyle(
        "ticket", fontName="Helvetica-Bold" if bold else "HimTicketBody",
        fontSize=size, leading=leading, textColor=color,
        alignment=TA_CENTER if centered else TA_LEFT,
    )


def _paragraph(pdf, copy, left, top, width, style):
    paragraph = Paragraph(escape(copy), style)
    _, height = paragraph.wrap(width * _ART_WIDTH / 1000, _HEIGHT)
    paragraph.drawOn(pdf, _x(left), _HEIGHT - top - height)
    return top + height


def _label(pdf, copy, x, top, size, *, bold=False, dark=False, right=False):
    pdf.setFillColor(_DARK if dark else _CREAM)
    pdf.setFont("Helvetica-Bold" if bold else "HimTicketBody", size)
    draw = pdf.drawRightString if right else pdf.drawString
    draw(_x(x), _HEIGHT - _top(top) - size * .82, copy)


def _header(pdf, left, top, width, title, subtitle, symbol, dates, price):
    y = _paragraph(pdf, title, left, _top(top), width, _style(11.9, 12.6, bold=True))
    y = _paragraph(pdf, subtitle, left, y + 1, width, _style(8.2, 9.3))
    _paragraph(pdf, symbol, left, y + 1, width, _style(9.8, 10.4, bold=True))
    if price:
        _label(pdf, price, left + width + 4, top + 67, 11.6, bold=True, right=True)
    _label(pdf, dates, left - 66, top + 86, 8.2)
    _label(pdf, "Rapoula do Côa · Portugal", left + width + 4, top + 86, 8.2, right=True)


def _message(pdf, welcome, body, left, start, width, end, *, compact=False):
    size, leading, gap = (8.9, 10.2, 4) if compact else (10.1, 12, 6)
    max_width = width * _ART_WIDTH / 1000
    content = [welcome, *body]
    for _ in range(14):
        paragraphs = [
            Paragraph(escape(copy), _style(size, leading, bold=index == 0))
            for index, copy in enumerate(content)
        ]
        heights = [para.wrap(max_width, _HEIGHT)[1] for para in paragraphs]
        if _top(start) + sum(heights) + gap * (len(heights) - 1) <= _top(end):
            break
        size -= .13
        leading -= .17
        gap -= .16
    else:
        raise ValueError("The ticket welcome text does not fit its artwork")
    y = _top(start)
    for para, height in zip(paragraphs, heights):
        y += height
        para.drawOn(pdf, _x(left), _HEIGHT - y)
        y += gap


def _qr(pdf, value, *, size=96, logo_modules=7, center_y=158):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, border=4)
    qr.add_data(value)
    qr.make(fit=True)
    matrix = qr.get_matrix()
    x = _x(637) - size / 2
    top = _top(center_y) - size / 2
    unit = size / len(matrix)
    pdf.setFillColor(_QR_INK)
    path = pdf.beginPath()
    for row_index, row in enumerate(matrix):
        for column, dark in enumerate(row):
            if dark:
                path.rect(x + column * unit, _HEIGHT - top - (row_index + 1) * unit, unit, unit)
    pdf.drawPath(path, stroke=0, fill=1)
    # Versions 7 and above may place an alignment pattern in the centre.
    # Keep it intact, particularly if a different check-in domain lengthens the payload.
    if qr.version <= 6:
        clearance = logo_modules + 2
        inset = (len(matrix) - clearance) // 2
        lower = _HEIGHT - top - (inset + clearance) * unit
        left = x + inset * unit
        pdf.setFillColor(_QR_PAPER)
        pdf.rect(left, lower, clearance * unit, clearance * unit, stroke=0, fill=1)
        pdf.drawImage(str(_LOGO), left + unit, lower + unit,
                      logo_modules * unit, logo_modules * unit, mask="auto")


def _price(cents, lang):
    if cents is None:
        return ""
    amount = f"{cents / 100:.2f}" if cents % 100 else str(cents // 100)
    return f"€{amount}" if lang == "en" else f"{amount.replace('.', ',')} €"


def render_ticket_art_pdf(ticket, domain, lang_code, *, slug, price_cents):
    lang = lang_code if lang_code in _COPY else "en"
    copy = _COPY[lang]
    bundled = slug == "full-pass-caravan"
    weekend = slug == "bilhete-fim-de-semana"
    family = slug == "bilhete-familia"
    symbol = "Ananse Ntontan"
    art_name = "full_pass_caravan_3rd.jpg" if bundled else "full_pass_3rd.jpg"
    if weekend:
        art_name = "weekend_pass_2027.jpg"
        copy = {**copy, **_WEEKEND_COPY[lang]}
        symbol = "Bi Nka Bi"
    elif family:
        art_name = "family_ticket_2027.jpg"
        copy = {**copy, **_FAMILY_COPY[lang]}
        symbol = "Sankofa"
    title = copy["bundle"] if bundled else copy["title"]
    buffer = io.BytesIO()
    # Retries in the email outbox must reproduce the same attachment bytes.
    pdf = canvas.Canvas(buffer, pagesize=(_WIDTH, _HEIGHT), pageCompression=1, lang=lang, invariant=True)
    pdf.setTitle(f"{title} | HIM Dub Festival 2027")
    pdf.setAuthor("HIM Dub Festival")
    pdf.drawImage(str(_ART / art_name), _MARGIN, _MARGIN, _ART_WIDTH, _ART_HEIGHT)

    if bundled:
        # The approved artwork shows the two advertised components. If pricing
        # changes, use the actual order total in the footer rather than guessing a split.
        full_price = _price(22000, lang) if price_cents == 30000 else ""
        caravan_price = _price(8000, lang) if price_cents == 30000 else ""
        _header(pdf, 84, 86, 139, copy["caravan_title"], copy["caravan_subtitle"],
                "Fofo", copy["caravan_dates"], caravan_price)
        _header(pdf, 328, 86, 144, copy["title"], copy["tier"],
                "Ananse Ntontan", copy["dates"], full_price)
        _message(pdf, copy["welcome"], copy["caravan"], 25, 218, 205, 636, compact=True)
        _message(pdf, copy["welcome"], copy["paragraphs"], 269, 218, 204, 626, compact=True)
    else:
        _header(pdf, 202, 58, 150, title, copy["tier"], symbol,
                copy["dates"], _price(price_cents, lang))
        _message(pdf, copy["welcome"], copy["paragraphs"], 137, 201, 220, 654)

    qr_size, logo_modules = (104, 5) if weekend or family else (96, 7)
    _qr(pdf, ticket_checkin_url(ticket, domain), size=qr_size, logo_modules=logo_modules,
        center_y=142 if family else 158)
    y = _top(589)
    for index, note in enumerate(copy["note"]):
        y = _paragraph(pdf, note, 559, y, 392, _style(8.3, 8.7, bold=index == 0, centered=False)) + 1.4

    holder = (getattr(ticket, "holder_name", "") or "").strip() or (ticket.order.name or "").strip() or "-"
    for x, width, label, value in [
        (36, 325, copy["category"], title),
        (391, 318, copy["holder"], holder),
        (739, 230, copy["code"], ticket.code),
    ]:
        _label(pdf, label, x, 743, 8.6, bold=True, dark=True)
        max_width = width * _ART_WIDTH / 1000
        natural_width = pdfmetrics.stringWidth(value, "Helvetica-Bold", 12.4)
        size = max(8.5, min(12.4, 12.4 * max_width / max(natural_width, 1) - .1))
        _paragraph(pdf, value, x, _top(765), width,
                   _style(size, size + 2, bold=True, centered=False, color=_DARK))
    if bundled and price_cents is not None and price_cents != 30000:
        _label(pdf, _price(price_cents, lang), 36, 804, 10.3, dark=True)
    if family and (children := getattr(ticket, "formatted_kids_names", "")):
        _label(pdf, copy["children"], 391, 799, 8.6, bold=True, dark=True)
        _paragraph(pdf, children, 391, _top(818), 578,
                   _style(9.4, 10.8, centered=False, color=_DARK))
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()
