import io
import tomllib
from datetime import datetime, timezone, timedelta
from pathlib import Path
import matplotlib
import pandas as pd
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import portrait, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    PageTemplate,
    Frame,
    NextPageTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_PDF = ROOT_DIR / "Global_Exchanges_Master_Report.pdf"


def _load_brand_config() -> dict:
    try:
        import streamlit as st
        if "header" in st.secrets or "footer" in st.secrets:
            return {
                "header": dict(st.secrets.get("header", {})),
                "footer": dict(st.secrets.get("footer", {})),
            }
    except Exception:
        pass

    for candidate in [
        ROOT_DIR / ".streamlit" / "secrets.toml",
        ROOT_DIR / "secrets.toml",
        ROOT_DIR / "config.toml",
        ROOT_DIR / ".streamlit" / "config.toml",
    ]:
        if candidate.exists():
            with open(candidate, "rb") as f:
                return tomllib.load(f)
    return {}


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


def _draw_footer(canvas, doc, cfg: dict):
    page_w, _ = A4
    margin = 36
    brand_navy = colors.HexColor("#0B1F3A")
    brand_slate = colors.HexColor("#475569")

    hdr = cfg.get("header", {})
    ftr = cfg.get("footer", {})

    email_str = hdr.get("username", "")
    phone_str = hdr.get("phone", "")
    footer_company = ftr.get("company_name", "")
    footer_founder = ftr.get("founder_name", "")
    footer_services = ftr.get("services", "")
    footer_location = ftr.get("location", "")

    footer_y = 38
    canvas.setStrokeColor(colors.HexColor("#cbd5e1"))
    canvas.setLineWidth(0.8)
    canvas.line(margin, footer_y + 12, page_w - margin, footer_y + 12)

    footer_title = " — ".join(filter(None, [footer_company, footer_founder]))
    if footer_title:
        canvas.setFillColor(brand_navy)
        canvas.setFont("Helvetica-Bold", 8.5)
        canvas.drawString(margin, footer_y, footer_title)

    canvas.setFillColor(brand_slate)
    canvas.setFont("Helvetica", 8)
    if footer_services:
        canvas.drawString(margin, footer_y - 11, footer_services)

    footer_contact_line = " | ".join(filter(None, [email_str, phone_str, footer_location]))
    if footer_contact_line:
        canvas.drawString(margin, footer_y - 21, footer_contact_line)

    canvas.drawRightString(page_w - margin, footer_y - 5, f"Page {doc.page}")

    canvas.setFillColor(brand_navy)
    canvas.rect(0, 0, page_w, 8, fill=1, stroke=0)
def _draw_first_page(canvas, doc):
    canvas.saveState()
    page_w, page_h = A4
    margin = 36
    brand_navy = colors.HexColor("#0B1F3A")
    brand_slate = colors.HexColor("#475569")

    cfg = _load_brand_config()
    hdr = cfg.get("header", {})

    company_name = hdr.get("company_name", "")
    tagline = hdr.get("tagline", "")
    founder_name = hdr.get("founder_name", "")
    founder_title = hdr.get("founder_title", "")
    address_str = hdr.get("address", "")
    email_str = hdr.get("username", "")
    phone_str = hdr.get("phone", "")
    qr_label = hdr.get("qr_label", "")

    top_y = page_h - 28
    logo_path = _find_logo_path()
    qr_path = _find_qr_path()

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

    if company_name:
        canvas.setFillColor(brand_navy)
        canvas.setFont("Helvetica-Bold", 13.5)
        canvas.drawString(text_x, top_y - 10, company_name)

    if tagline:
        canvas.setFillColor(colors.HexColor("#1e293b"))
        canvas.setFont("Helvetica", 8.5)
        canvas.drawString(text_x, top_y - 21, tagline)

    if founder_name:
        canvas.setFillColor(brand_navy)
        canvas.setFont("Helvetica-Bold", 8.5)
        canvas.drawString(text_x, top_y - 33, founder_name)
        if founder_title:
            founder_w = canvas.stringWidth(founder_name, "Helvetica-Bold", 8.5)
            canvas.setFillColor(brand_slate)
            canvas.setFont("Helvetica", 8)
            canvas.drawString(text_x + founder_w + 4, top_y - 33, f"| {founder_title}")
    elif founder_title:
        canvas.setFillColor(brand_slate)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(text_x, top_y - 33, founder_title)

    if address_str:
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
        canvas.drawString(text_x + 10, top_y - 43.5, address_str)

    if qr_path:
        qr_size = 42
        qr_x = page_w - margin - qr_size - 6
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
        if qr_label:
            canvas.setFillColor(brand_navy)
            canvas.setFont("Helvetica", 6.2)
            canvas.drawCentredString(qr_x + (qr_size / 2), qr_y - 7, qr_label)
        contact_right_x = qr_x - 14
    else:
        contact_right_x = page_w - margin

    ist_now = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%d %b %Y, %I:%M %p IST")
    canvas.setFillColor(colors.HexColor("#1e293b"))
    canvas.setFont("Helvetica", 8)

    if email_str:
        canvas.drawRightString(contact_right_x, top_y - 11, email_str)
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

    if phone_str:
        canvas.setFillColor(colors.HexColor("#1e293b"))
        canvas.drawRightString(contact_right_x, top_y - 22, phone_str)
        phone_w = canvas.stringWidth(phone_str, "Helvetica", 8)
        ph_x = contact_right_x - phone_w - 12
        ph_y = top_y - 22.5
        canvas.setFillColor(brand_navy)
        canvas.circle(ph_x + 4.5, ph_y + 3.2, 4.3, fill=1, stroke=0)
        canvas.setStrokeColor(colors.white)
        canvas.setLineWidth(1.1)
        canvas.arc(ph_x + 2.3, ph_y + 1.0, ph_x + 6.7, ph_y + 5.4, 45, 180)

    canvas.setFillColor(colors.HexColor("#1e293b"))
    canvas.drawRightString(contact_right_x, top_y - 33, f"Generated: {ist_now}")

    canvas.setStrokeColor(brand_navy)
    canvas.setLineWidth(1.2)
    canvas.line(margin, top_y - 52, page_w - margin, top_y - 52)

    _draw_footer(canvas, doc, cfg)
    canvas.restoreState()


def _draw_later_pages(canvas, doc):
    canvas.saveState()
    page_w, page_h = A4
    margin = 36
    brand_navy = colors.HexColor("#0B1F3A")

    cfg = _load_brand_config()
    company_name = cfg.get("header", {}).get("company_name", "")

    if company_name:
        canvas.setFillColor(brand_navy)
        canvas.setFont("Helvetica-Bold", 8.5)
        canvas.drawString(margin, page_h - 32, company_name)

    canvas.setStrokeColor(colors.HexColor("#cbd5e1"))
    canvas.setLineWidth(0.8)
    canvas.line(margin, page_h - 38, page_w - margin, page_h - 38)

    _draw_footer(canvas, doc, cfg)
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

    page_w, page_h = portrait(A4)
    margin = 36
    bottom_margin = 62

    doc = BaseDocTemplate(
        str(OUTPUT_PDF),
        pagesize=portrait(A4),
        rightMargin=margin,
        leftMargin=margin,
        topMargin=98,
        bottomMargin=bottom_margin,
    )

    # Frame 1: Starts below full header (topMargin = 98)
    frame_first = Frame(
        margin,
        bottom_margin,
        page_w - 2 * margin,
        page_h - 98 - bottom_margin,
        id="first_frame",
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
    )

    # Frame 2+: Starts right below compact header line at page_h - 38 (topMargin = 50)
    frame_later = Frame(
        margin,
        bottom_margin,
        page_w - 2 * margin,
        page_h - 50 - bottom_margin,
        id="later_frame",
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
    )

    doc.addPageTemplates([
        PageTemplate(id="FirstPage", frames=[frame_first], onPage=_draw_first_page),
        PageTemplate(id="LaterPages", frames=[frame_later], onPage=_draw_later_pages),
    ])

    styles = getSampleStyleSheet()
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

    # Switch automatically to LaterPages template as soon as Page 1 overflows
    elements = [NextPageTemplate("LaterPages"), Spacer(1, 4)]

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
    doc.build(elements)
    return OUTPUT_PDF
