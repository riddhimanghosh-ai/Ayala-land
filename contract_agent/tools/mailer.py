"""
Real email sending for the Review Queue's "Approve & send" action.

Uses Gmail's SMTP relay with an App Password — no new dependency, just the
standard library. See .env.example for the two-step setup (2-Step
Verification + App Password) a user needs to complete themselves; this
module never handles or stores credentials beyond reading them from the
process environment (contract_agent.config).

Gmail enforces that the authenticated account is the actual sender: it
rewrites or rejects a "From" that isn't the logged-in address (or one of its
verified "Send mail as" aliases). We don't fight that here — we send exactly
what's configured and surface whatever Gmail does with it via the response/
exception, rather than silently overriding the user's typed From address.
"""

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from contract_agent import config

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587


class MailerNotConfigured(RuntimeError):
    pass


def is_configured() -> bool:
    return bool(config.GMAIL_ADDRESS and config.GMAIL_APP_PASSWORD)


def _split_recipients(value: str) -> list[str]:
    """Accept comma- or semicolon-separated recipient strings."""
    if not value:
        return []
    parts = value.replace(";", ",").split(",")
    return [p.strip() for p in parts if p.strip()]


def send_email(to: str, cc: str, subject: str, body: str, from_addr: str | None = None) -> dict:
    """Send a plain-text email via Gmail SMTP. Raises MailerNotConfigured if
    credentials aren't set, or smtplib.SMTPException on a real send failure —
    callers should catch both and surface a clear error rather than silently
    marking the item as sent."""
    if not is_configured():
        raise MailerNotConfigured(
            "Gmail is not configured. Add GMAIL_ADDRESS and GMAIL_APP_PASSWORD "
            "to your .env file (see .env.example), then restart the server."
        )

    to_list = _split_recipients(to)
    cc_list = _split_recipients(cc)
    if not to_list:
        raise ValueError("At least one 'To' recipient is required.")

    msg = MIMEMultipart()
    msg["From"] = from_addr or config.GMAIL_ADDRESS
    msg["To"] = ", ".join(to_list)
    if cc_list:
        msg["Cc"] = ", ".join(cc_list)
    msg["Subject"] = subject or "(no subject)"
    msg.attach(MIMEText(body or "", "plain"))

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
        server.starttls()
        server.login(config.GMAIL_ADDRESS, config.GMAIL_APP_PASSWORD)
        server.sendmail(config.GMAIL_ADDRESS, to_list + cc_list, msg.as_string())

    return {"sent": True, "to": to_list, "cc": cc_list, "sent_from": msg["From"]}
