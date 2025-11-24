# send_email.py
from email.mime.text import MIMEText
import base64
from auth import get_gmail_service   # use persistent token

def send_email(to_email: str, subject: str, message_text: str):
    """Send an email using Gmail API."""
    service = get_gmail_service()

    message = MIMEText(message_text)
    message['to'] = to_email
    message['subject'] = subject

    raw_message = {
        'raw': base64.urlsafe_b64encode(message.as_bytes()).decode()
    }

    sent_message = service.users().messages().send(
        userId='me',
        body=raw_message
    ).execute()

    print(f"📤 Email sent to {to_email}")
    return sent_message
