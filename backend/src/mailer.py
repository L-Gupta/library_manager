"""
Sends email through the SMTP server in .env
"""
import os
import smtplib
from email.message import EmailMessage


class MailError(Exception):
    """The email could not be sent"""


def send_email(to, subject, text):
    """Send a plain text email. Without settings, uses the test mailbox on localhost:1025."""
    message = EmailMessage()
    message["From"] = os.getenv("MAIL_FROM") or "library@example.com"
    message["To"] = to
    message["Subject"] = subject
    message.set_content(text)

    host = os.getenv("SMTP_HOST") or "localhost"
    port = int(os.getenv("SMTP_PORT") or 1025)
    security = (os.getenv("SMTP_SECURITY") or "none").lower()
    if security not in ("none", "starttls", "ssl"):
        raise MailError("SMTP_SECURITY must be none, starttls or ssl")
    connection_type = smtplib.SMTP_SSL if security == "ssl" else smtplib.SMTP
    try:
        with connection_type(host, port, timeout=15) as server:
            if security == "starttls":
                server.starttls()
            if os.getenv("SMTP_USER"):
                server.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD") or "")
            server.send_message(message)
    except (OSError, smtplib.SMTPException) as error:
        raise MailError(f"The email could not be sent: {error}") from error
