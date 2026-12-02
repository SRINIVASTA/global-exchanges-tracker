import io
from datetime import datetime, timezone, timedelta
from pathlib import Path
import matplotlib
import pandas as pd
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import portrait, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_PDF = ROOT_DIR / "Global_Exchanges_Master_Report.pdf"

CURRENCY_MAP = {
    "India": "₹",
    "USA": "$",
    "China": "¥",
    "Hong Kong": "HK$",
    "Singapore": "S$",
    "Japan": "¥",
    "UK": "£",
    "Germany": "€",
}

# Register Unicode TTF fonts from Matplotlib so ₹, ▲, ▼ render cleanly
_MPL_FONTS = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("DejaVuSans", str(_MPL_FONTS / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", str(_MPL_FONTS / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFontFamily(
    "DejaVuSans",
    normal="DejaVuSans",
    bold="DejaVuSans-Bold",
)


def _find_logo_path() -> Path | None:
    for candidate in [
        ROOT_DIR / "assets" / "logo.png",
        ROOT_DIR / "assets" / "logo.jpg",
        ROOT_DIR / "logo.png",
        ROOT_DIR / "logo.jpg",
    ]:
        if candidate.exists():
            return candidate
    return None


def _find_qr_path() -> Path | None:
    for candidate in [
        ROOT_DIR / "assets" / "qr.png",
        ROOT_DIR / "assets" / "qr.jpg",
        ROOT_DIR / "qr.png",
        ROOT_DIR / "qr.jpg",
    ]:
        if candidate.exists():
            return candidate
    return None


def _draw_header_footer(canvas, doc):
    canvas.saveState()
    page_w, page_h = A4
    margin = 36
    brand_navy = colors.HexColor("#0B1F3A")
    brand_slate = colors.HexColor("#475569")

    # Top Header Band
    top_y = page_h - 28
    logo_path = _find_logo_path()
    qr_path = _find_qr_path()

    # 1. Left Logo (Auto-trimmed for both transparent and white padding)
    logo_size = 48
    logo_y = top_y - 46
    text_x = margin
    if logo_path:
        with PILImage.open(logo_path) as im:
            im = im.convert("RGBA")
            alpha_mask = im.split()[3]
            gray_mask = im.convert("L").point(lambda p: 255 if p < 245 else 0)
            combined_mask = PILImage.eval(
                PILImage.composite(gray_mask, PILImage.new("L", im.size, 0), alpha_mask),
                lambda p: p,
            )
            bbox = combined_mask.getbbox() or im.getbbox()
            if bbox:
                im = im.crop(bbox)
            buf = io.BytesIO()
            im.save(buf, format="PNG")
            buf.seek(0)
            canvas.drawImage(
                ImageReader(buf),
                margin,
                logo_y,
                width=logo_size,
                height=logo_size,
                preserveAspectRatio=True,
                mask="auto",
            )
        text_x = margin + logo_size + 10

    # 2. Left Company, Founder & Location Block (with Navy Location Pin Emblem)
    canvas.setFillColor(brand_navy)
    canvas.setFont("Helvetica-Bold", 13.5)
    canvas.drawString(text_x, top_y - 10, "TANAKALA AI SOLUTIONS")

    canvas.setFillColor(colors.HexColor("#1e293b"))
    canvas.setFont("Helvetica", 8.5)
    canvas.drawString(text_x, top_y - 21, "Custom AI & Tailor-Made Application Development")

    canvas.setFillColor(brand_navy)
    canvas.setFont("Helvetica-Bold", 8.5)
    canvas.drawString(text_x, top_y - 33, "Appala Srinivas Tanakala")
    canvas.setFillColor(brand_slate)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(text_x + 106, top_y - 33, "| Founder & Principal AI Developer")

    # Draw Navy Location Pin Emblem next to address
    pin_cx = text_x + 3.5
    pin_cy = top_y - 40.2
    canvas.setFillColor(brand_navy)
    canvas.circle(pin_cx, pin_cy, 3.0, fill=1, stroke=0)
    pin_tip = canvas.beginPath()
    pin_tip.moveTo(pin_cx - 2.6, pin_cy - 1.0)
    pin_tip.lineTo(pin_cx + 2.6, pin_cy - 1.0)
    pin_tip.lineTo(pin_cx, pin_cy - 5.2)
    pin_tip.close()
    canvas.drawPath(pin_tip, stroke=0, fill=1)
    canvas.setFillColor(colors.white)
    canvas.circle(pin_cx, pin_cy, 1.1, fill=1, stroke=0)

    canvas.setFillColor(brand_slate)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(text_x + 10, top_y - 43.5, "Visakhapatnam, Andhra Pradesh, India")

    # 3. Top-Right QR Code + "Scan for Portfolio & Website" Caption
    if qr_path:
        qr_size = 42
        qr_x = page_w - margin - qr_size - 12
        qr_y = top_y - 40
        canvas.drawImage(
            str(qr_path),
            qr_x,
            qr_y,
            width=qr_size,
            height=qr_size,
            preserveAspectRatio=True,
            mask="auto",
        )
        canvas.setFillColor(brand_navy)
        canvas.setFont("Helvetica", 6.2)
        canvas.drawCentredString(qr_x + (qr_size / 2), qr_y - 7, "Scan for Portfolio & Website")
        contact_right_x = qr_x - 14
    else:
        contact_right_x = page_w - margin

    # 4. Right Contact & IST Timestamp Block (with Vector Envelope & Phone Emblems)
    ist_now = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%d %b %Y, %I:%M %p IST")
    canvas.setFillColor(colors.HexColor("#1e293b"))
    canvas.setFont("Helvetica", 8)

    email_str = "tasrinivass@gmail.com"
    phone_str = "+91-8897415303"
    gen_str = f"Generated: {ist_now}"

    canvas.drawRightString(contact_right_x, top_y - 11, email_str)
    canvas.drawRightString(contact_right_x, top_y - 22, phone_str)
    canvas.drawRightString(contact_right_x, top_y - 33, gen_str)

    # Navy Envelope Emblem next to Email
    email_w = canvas.stringWidth(email_str, "Helvetica", 8)
    env_x = contact_right_x - email_w - 13
    env_y = top_y - 11.5
    canvas.setFillColor(brand_navy)
    canvas.roundRect(env_x, env_y, 9.5, 6.5, 1, fill=1, stroke=0)
    canvas.setStrokeColor(colors.white)
    canvas.setLineWidth(0.8)
    p = canvas.beginPath()
    p.moveTo(env_x + 0.8, env_y + 5.8)
    p.lineTo(env_x + 4.75, env_y + 2.8)
    p.lineTo(env_x + 8.7, env_y + 5.8)
    canvas.drawPath(p, stroke=1, fill=0)

    # Navy Phone Emblem next to Phone Number (crisp vector handset curve)
    phone_w = canvas.stringWidth(phone_str, "Helvetica", 8)
    ph_x = contact_right_x - phone_w - 12
    ph_y = top_y - 22.5
    canvas.setFillColor(brand_navy)
    canvas.circle(ph_x + 4.5, ph_y + 3.2, 4.3, fill=1, stroke=0)
    canvas.setStrokeColor(colors.white)
    canvas.setLineWidth(1.1)
    canvas.arc(ph_x + 2.3, ph_y + 1.0, ph_x + 6.7, ph_y + 5.4, 45, 180)

    # Header Divider Line
    canvas.setStrokeColor(brand_navy)
    canvas.setLineWidth(1.2)
    canvas.line(margin, top_y - 52, page_w - margin, top_y - 52)

    # Bottom Footer Band
    footer_y = 38
    canvas.setStrokeColor(colors.HexColor("#cbd5e1"))
    canvas.setLineWidth(0.8)
    canvas.line(margin, footer_y + 12, page_w - margin, footer_y + 12)

    canvas.setFillColor(brand_navy)
    canvas.setFont("Helvetica-Bold", 8.5)
    canvas.drawString(margin, footer_y, "TANAKALA AI SOLUTIONS — Appala Srinivas Tanakala")

    canvas.setFillColor(brand_slate)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(margin, footer_y - 11, "Web Apps • Mobile Apps • AI Automation • Custom Software")
    canvas.drawString(margin, footer_y - 21, "tasrinivass@gmail.com | +91-8897415303 | Visakhapatnam, Andhra Pradesh, India")
    canvas.drawRightString(page_w - margin, footer_y - 5, f"Page {doc.page}")

    # Bottom Navy Accent Bar
    canvas.setFillColor(brand_navy)
    canvas.rect(0, 0, page_w, 8, fill=1, stroke=0)

    canvas.restoreState()
def generate_pdf_report(
    df: pd.DataFrame,
    report_title: str | None = None,
    summary_text: str | None = None,
    selected_cols: list[str] | None = None,
) -> Path:
    export_df = df.copy()

    if "Last_Price" in export_df.columns and "Prev_Close" in export_df.columns:
        export_df["Last Closing Price"] = export_df["Last_Price"]
        export_df["Price Change"] = (export_df["Last_Price"] - export_df["Prev_Close"]).round(2)

    # Build title automatically from active selection
    if not report_title:
        if "Index / Benchmark Name" in export_df.columns and export_df["Index / Benchmark Name"].nunique() == 1:
            idx_name = str(export_df["Index / Benchmark Name"].dropna().iloc[0])
            report_title = f"Filtered {idx_name} Market Performance Ledger"
        elif "Exchange" in export_df.columns and export_df["Exchange"].nunique() == 1:
            ex_name = str(export_df["Exchange"].dropna().iloc[0])
            report_title = f"Filtered {ex_name} Market Performance Ledger"
        elif "Country" in export_df.columns and export_df["Country"].nunique() == 1:
            ctry_name = str(export_df["Country"].dropna().iloc[0])
            report_title = f"Filtered {ctry_name} Market Performance Ledger"
        else:
            report_title = "Filtered Global Exchanges Market Performance Ledger"

    exchanges = export_df["Exchange"].dropna().unique().tolist() if "Exchange" in export_df.columns else []
    ticker_label = f"{exchanges[0]} Ticker Symbol" if len(exchanges) == 1 else "Exchange Ticker Symbol"

    all_col_keys = [
        "Ticker Symbol",
        "Company / Scrip Name",
        "Enddate Close Price",
        "Price Change",
        "up/down",
    ]
    active_cols = [c for c in (selected_cols or all_col_keys) if c in all_col_keys]
    if not active_cols:
        active_cols = all_col_keys

    header_display_map = {
        "Ticker Symbol": ticker_label.replace("Ticker Symbol", "Ticker<br/>Symbol"),
        "Company / Scrip Name": "Company / Scrip Name",
        "Enddate Close Price": "Enddate Close<br/>Price",
        "Price Change": "Price Change",
        "up/down": "up/down",
    }

    weight_map = {
        "Ticker Symbol": 1.15,
        "Company / Scrip Name": 2.25,
        "Enddate Close Price": 1.15,
        "Price Change": 1.05,
        "up/down": 0.90,
    }

    doc = SimpleDocTemplate(
        str(OUTPUT_PDF),
        pagesize=portrait(A4),
        rightMargin=36,
        leftMargin=36,
        topMargin=98,
        bottomMargin=62,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "LedgerTitle",
        parent=styles["Title"],
        alignment=TA_LEFT,
        fontName="DejaVuSans-Bold",
        fontSize=15,
        textColor=colors.HexColor("#0B1F3A"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "LedgerSubtitle",
        parent=styles["Normal"],
        alignment=TA_LEFT,
        fontName="DejaVuSans",
        fontSize=9,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )
    th_style = ParagraphStyle(
        "TableHeader",
        parent=styles["Normal"],
        fontName="DejaVuSans-Bold",
        fontSize=8.5,
        textColor=colors.white,
        leading=11,
    )
    cell_bold = ParagraphStyle(
        "CellBold",
        parent=styles["Normal"],
        fontName="DejaVuSans-Bold",
        fontSize=8.5,
        textColor=colors.HexColor("#0B1F3A"),
        leading=11,
    )
    cell_norm = ParagraphStyle(
        "CellNorm",
        parent=styles["Normal"],
        fontName="DejaVuSans",
        fontSize=8.5,
        textColor=colors.HexColor("#1e293b"),
        leading=11,
    )

    elements = [Spacer(1, 4)]

    headers = [Paragraph(header_display_map[col], th_style) for col in active_cols]
    table_data = [headers]

    name_col = (
        "Scrip / Constituent Name"
        if "Scrip / Constituent Name" in export_df.columns
        else "Index / Benchmark Name"
    )

    for _, row in export_df.iterrows():
        raw_ticker = str(row.get("yfinance Ticker", "-")).strip()
        display_ticker = raw_ticker.replace(".NS", "").replace(".BO", "").replace("&", "&amp;")
        company_name = str(row.get(name_col, "-")).strip().replace("&", "&amp;")
        country = str(row.get("Country", "")).strip()
        curr = CURRENCY_MAP.get(country, "")

        close_val = row.get("Last Closing Price")
        diff_val = row.get("Price Change")

        close_str = f"{curr}{float(close_val):,.2f}" if pd.notna(close_val) else "-"

        if pd.notna(diff_val):
            d_float = float(diff_val)
            if d_float > 0:
                diff_html = f'<font color="#16a34a"><b>+{curr}{d_float:,.2f}</b></font>'
                status_html = '<font color="#16a34a"><b>▲ Up</b></font>'
            elif d_float < 0:
                diff_html = f'<font color="#dc2626"><b>-{curr}{abs(d_float):,.2f}</b></font>'
                status_html = '<font color="#dc2626"><b>▼ Down</b></font>'
            else:
                diff_html = f"{curr}0.00"
                status_html = "— Flat"
        else:
            diff_html = "-"
            status_html = "-"

        row_cells_map = {
            "Ticker Symbol": Paragraph(display_ticker, cell_bold),
            "Company / Scrip Name": Paragraph(company_name, cell_norm),
            "Enddate Close Price": Paragraph(close_str, cell_norm),
            "Price Change": Paragraph(diff_html, cell_norm),
            "up/down": Paragraph(status_html, cell_norm),
        }
        table_data.append([row_cells_map[col] for col in active_cols])

    total_weight = sum(weight_map[col] for col in active_cols)
    col_widths = [(weight_map[col] / total_weight) * 523.0 for col in active_cols]

    table = Table(table_data, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B1F3A")),
        ("TOPPADDING", (0, 0), (-1, 0), 8),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
        ("TOPPADDING", (0, 1), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
    ]))

    elements.append(table)
    doc.build(elements, onFirstPage=_draw_header_footer, onLaterPages=_draw_header_footer)
    return OUTPUT_PDF
