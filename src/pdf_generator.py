from datetime import datetime, timezone, timedelta
from pathlib import Path
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import portrait, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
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


def _draw_header_footer(canvas, doc):
    canvas.saveState()
    page_w, page_h = A4
    margin = 36

    # Top Header Band
    top_y = page_h - 32
    logo_path = _find_logo_path()

    if logo_path:
        canvas.drawImage(
            str(logo_path),
            margin,
            top_y - 36,
            width=40,
            height=40,
            preserveAspectRatio=True,
            mask="auto",
        )
        text_x = margin + 48
    else:
        canvas.setFillColor(colors.HexColor("#1e293b"))
        canvas.roundRect(margin, top_y - 34, 36, 36, 4, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 18)
        canvas.drawCentredString(margin + 18, top_y - 23, "T")
        text_x = margin + 46

    # Left Company Block
    canvas.setFillColor(colors.HexColor("#1e293b"))
    canvas.setFont("Helvetica-Bold", 13)
    canvas.drawString(text_x, top_y - 10, "TANAKALA AI SOLUTIONS")

    canvas.setFillColor(colors.HexColor("#475569"))
    canvas.setFont("Helvetica", 8.5)
    canvas.drawString(text_x, top_y - 22, "Custom AI & Tailor-Made Application Development")
    canvas.drawString(text_x, top_y - 33, "Visakhapatnam, Andhra Pradesh, India")

    # Right Contact & IST Timestamp Block
    ist_now = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%d %b %Y, %I:%M %p IST")
    canvas.setFillColor(colors.HexColor("#334155"))
    canvas.setFont("Helvetica", 8.5)
    canvas.drawRightString(page_w - margin, top_y - 10, "Email: tasrinivass@gmail.com")
    canvas.drawRightString(page_w - margin, top_y - 22, "Phone: +91-8897415303")
    canvas.drawRightString(page_w - margin, top_y - 33, f"Generated: {ist_now}")

    # Header Divider Line
    canvas.setStrokeColor(colors.HexColor("#cbd5e1"))
    canvas.setLineWidth(1)
    canvas.line(margin, top_y - 44, page_w - margin, top_y - 44)

    # Bottom Footer Band
    footer_y = 38
    canvas.line(margin, footer_y + 12, page_w - margin, footer_y + 12)

    canvas.setFillColor(colors.HexColor("#1e293b"))
    canvas.setFont("Helvetica-Bold", 8.5)
    canvas.drawString(margin, footer_y, "TANAKALA AI SOLUTIONS")

    canvas.setFillColor(colors.HexColor("#475569"))
    canvas.setFont("Helvetica", 8)
    canvas.drawString(margin, footer_y - 11, "Specializing in Web Apps • Mobile Apps • AI Automation • Custom Software")
    canvas.drawString(margin, footer_y - 21, "tasrinivass@gmail.com | +91-8897415303 | Visakhapatnam, India")
    canvas.drawRightString(page_w - margin, footer_y - 5, f"Page {doc.page}")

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
        topMargin=92,
        bottomMargin=62,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "LedgerTitle",
        parent=styles["Title"],
        alignment=TA_LEFT,
        fontName="Helvetica-Bold",
        fontSize=15,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "LedgerSubtitle",
        parent=styles["Normal"],
        alignment=TA_LEFT,
        fontName="Helvetica",
        fontSize=9,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )
    th_style = ParagraphStyle(
        "TableHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        textColor=colors.white,
        leading=11,
    )
    cell_bold = ParagraphStyle(
        "CellBold",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        textColor=colors.HexColor("#1e293b"),
        leading=11,
    )
    cell_norm = ParagraphStyle(
        "CellNorm",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        textColor=colors.HexColor("#1e293b"),
        leading=11,
    )

    elements = [Paragraph(report_title, title_style)]
    if summary_text:
        elements.append(Paragraph(summary_text, subtitle_style))
    else:
        elements.append(Spacer(1, 8))

    headers = [Paragraph(header_display_map[col], th_style) for col in active_cols]
    table_data = [headers]

    name_col = (
        "Scrip / Constituent Name"
        if "Scrip / Constituent Name" in export_df.columns
        else "Index / Benchmark Name"
    )

    for _, row in export_df.iterrows():
        raw_ticker = str(row.get("yfinance Ticker", "-")).strip()
        display_ticker = raw_ticker.replace(".NS", "").replace(".BO", "")
        company_name = str(row.get(name_col, "-")).strip()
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

    # Auto-scale column widths proportionally to fit usable A4 width (523 pt)
    total_weight = sum(weight_map[col] for col in active_cols)
    col_widths = [(weight_map[col] / total_weight) * 523.0 for col in active_cols]

    table = Table(table_data, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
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
