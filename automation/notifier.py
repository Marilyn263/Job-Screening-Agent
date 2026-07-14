"""
Notification layer (PRD section 4).

Two options, user-selectable via NOTIFY_METHOD in .env:
  "webpage" -- recommendations are simply served by the FastAPI backend
              at GET /jobs/today, and the React frontend renders the table.
              (Nothing to "send" -- you just open the page.)
  "email"   -- a plain HTML table of today's matches is emailed to you.
"""
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from backend.core.config import settings


def build_email_html(matches: list[dict]) -> str:
    rows = "\n".join(
        f"<tr>"
        f"<td>{m['overall_score']}%</td>"
        f"<td>{m['title']}</td>"
        f"<td>{m['company']}</td>"
        f"<td>{m['location']}</td>"
        f"<td><a href='{m['job_url']}'>Open Job</a></td>"
        f"</tr>"
        for m in matches
    )
    return f"""
    <html><body>
    <h3>Today's Recommended Jobs</h3>
    <table border="1" cellpadding="6" cellspacing="0">
      <tr><th>Match</th><th>Position</th><th>Company</th><th>Location</th><th>Link</th></tr>
      {rows}
    </table>
    </body></html>
    """


def send_email_notification(matches: list[dict]):
    if not settings.smtp_host or not settings.notify_email_to:
        raise RuntimeError("SMTP settings are not configured in .env")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"Career Agent: {len(matches)} new job matches today"
    msg["From"] = settings.smtp_username
    msg["To"] = settings.notify_email_to
    msg.attach(MIMEText(build_email_html(matches), "html"))

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
        server.starttls()
        server.login(settings.smtp_username, settings.smtp_password)
        server.sendmail(settings.smtp_username, settings.notify_email_to, msg.as_string())


def notify(matches: list[dict]):
    if settings.notify_method == "email":
        send_email_notification(matches)
    # "webpage" mode needs no action here -- the frontend just polls
    # GET /jobs/today whenever you open it.
