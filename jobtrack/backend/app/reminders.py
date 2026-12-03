import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from .config import settings
from .db import SessionLocal
from .models import Application, User

def send_mail(to: str, subject: str, body: str):
    if not settings.smtp_host:
        print(f"[reminder:dry-run] {to}: {subject}"); return
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = settings.mail_from, to, subject
    msg.set_content(body)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as s:
        s.starttls(); s.login(settings.smtp_user, settings.smtp_password); s.send_message(msg)

def send_due_reminders():
    """Runs every 15 min: emails once for interviews starting within 24 hours."""
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        due = db.query(Application).filter(
            Application.interview_at.isnot(None), Application.reminder_sent.is_(False),
            Application.interview_at > now, Application.interview_at <= now + timedelta(hours=24)).all()
        for a in due:
            user = db.get(User, a.user_id)
            when = a.interview_at.strftime("%A %b %d at %H:%M UTC")
            try:
                send_mail(user.email, f"Interview reminder: {a.company}",
                          f"Hi {user.name or 'there'},\n\nYour {a.role} interview with {a.company} is on {when}.\n\nGood luck!")
                a.reminder_sent = True
            except Exception as e:
                print("reminder failed", a.id, e)
        db.commit()
