import os
import smtplib
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path


class EnterpriseEmailService:
    """SMTP Pipeline supporting multi-part payloads for secure document distribution."""

    @staticmethod
    def send_report(
        recipient_string: str,
        attachment_path: str | Path,
        sender_email: str,
        app_password: str,
        subject: str | None = None,
        body: str | None = None,
    ) -> int:
        file_path = Path(attachment_path)
        if not file_path.is_file():
            raise FileNotFoundError(f"Attachment target missing: {file_path}")

        recipient_list = [email.strip() for email in recipient_string.split(",") if email.strip()]
        if not recipient_list:
            raise ValueError("No valid recipient email addresses found.")

        clean_sender = sender_email.strip()
        clean_password = app_password.replace(" ", "").strip()

        email_subject = subject or "Automated Executive Briefing: Nifty 500 Market Matrix"
        email_body = body or "Team,\n\nPlease find attached the automated tracking matrix report."

        msg = MIMEMultipart()
        msg["From"] = clean_sender
        msg["To"] = clean_sender
        msg["Subject"] = email_subject

        msg.attach(MIMEText(email_body, "plain"))

        with file_path.open("rb") as f:
            part = MIMEApplication(f.read(), _subtype="pdf", Name=file_path.name)
            part["Content-Disposition"] = f'attachment; filename="{file_path.name}"'
            msg.attach(part)

        server = smtplib.SMTP("://gmail.com", 587, timeout=30)
        try:
            server.starttls()
            server.login(clean_sender, clean_password)
            server.sendmail(clean_sender, recipient_list, msg.as_string())
        finally:
            server.quit()

        return len(recipient_list)


def send_report_email(pdf_path: Path, secrets_dict: dict | None = None) -> tuple[bool, str]:
    """Bridge helper connecting Streamlit secrets and GitHub Actions env vars to EnterpriseEmailService."""
    cfg = secrets_dict or {}

    sender = cfg.get("username") or cfg.get("sender_email") or os.getenv("SENDER_EMAIL")
    password = cfg.get("app_password") or os.getenv("APP_PASSWORD")
    raw_recipients = cfg.get("to_email") or cfg.get("recipients") or os.getenv("RECIPIENTS", "")

    if isinstance(raw_recipients, list):
        recipient_string = ", ".join(str(r).strip() for r in raw_recipients if str(r).strip())
    else:
        recipient_string = str(raw_recipients).strip()

    if not sender or not password or not recipient_string:
        return False, "Missing SMTP credentials (username, app_password, or to_email)."

    try:
        sent_count = EnterpriseEmailService.send_report(
            recipient_string=recipient_string,
            attachment_path=pdf_path,
            sender_email=str(sender),
            app_password=str(password),
        )
        return True, f"Dispatched PDF report to {sent_count} recipient(s)."
    except Exception as e:
        return False, f"SMTP Error: {e}"
