import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
import logging
from dotenv import load_dotenv

load_dotenv()

class EmailSender:
    def __init__(self, user=None, password=None):
        self.user = user or os.getenv("GMAIL_USER")
        self.password = password or os.getenv("GMAIL_APP_PASSWORD")

    def send_email(self, to_email, subject, body):
        """
        Sends an email via Gmail SMTP.
        """
        if not self.user or not self.password:
            logging.error("Gmail credentials not configured.")
            return False, "Credentials missing"

        msg = MIMEMultipart()
        msg['From'] = self.user
        msg['To'] = to_email
        msg['Subject'] = subject

        msg.attach(MIMEText(body, 'plain')) # or 'html' if body is html

        try:
            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.starttls()
            server.login(self.user, self.password)
            text = msg.as_string()
            server.sendmail(self.user, to_email, text)
            server.quit()
            return True, "Sent"
        except Exception as e:
            logging.error(f"Failed to send email to {to_email}: {e}")
            return False, str(e)
