# fetch_emails.py
import base64
from bs4 import BeautifulSoup
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow

# Scopes (read + send kept but we only read here)
SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.send'
]

def clean_body(raw_body):
    """Decode base64 and remove HTML tags if present"""
    if not raw_body:
        return ""
    try:
        decoded_bytes = base64.urlsafe_b64decode(raw_body)
        decoded_str = decoded_bytes.decode('utf-8', errors='ignore')
    except Exception:
        decoded_str = raw_body or ""
    soup = BeautifulSoup(decoded_str, "html.parser")
    text = soup.get_text(separator="\n")
    return text.strip()

def _get_mime_text(payload):
    """
    Traverse payload parts to find text/plain or fallback to first available body.
    """
    if not payload:
        return ""
    if payload.get("mimeType") == "text/plain":
        return payload.get("body", {}).get("data", "")
    parts = payload.get("parts", [])
    if not parts:
        return payload.get("body", {}).get("data", "")
    # Search parts for text/plain first
    for part in parts:
        if part.get("mimeType") == "text/plain":
            return part.get("body", {}).get("data", "")
    # fallback first part
    return parts[0].get("body", {}).get("data", "")

def fetch_emails(max_emails=10):
    """
    Authenticate with Gmail and fetch latest messages from INBOX.
    Returns list of dicts: {sender, subject, body, msg_id}
    """
    #flow = InstalledAppFlow.from_client_secrets_file("/home/is5099/Downloads/credentials.json", SCOPES)  
    #creds = flow.run_local_server(port=0)
    #service = build('gmail', 'v1', credentials=creds)

    from auth import get_gmail_service
    service = get_gmail_service()


    profile = service.users().getProfile(userId='me').execute()
    print("Fetching emails from Gmail account:", profile.get('emailAddress', 'unknown'), "\n")

    results = service.users().messages().list(userId='me', labelIds=['INBOX'], maxResults=max_emails).execute()
    messages = results.get('messages', []) or []

    email_data = []
    for msg in messages:
        try:
            msg_detail = service.users().messages().get(userId='me', id=msg['id'], format='full').execute()
        except Exception as e:
            print("Failed to fetch message", msg.get('id'), e)
            continue

        payload = msg_detail.get('payload', {}) or {}
        headers = payload.get('headers', []) or []

        subject = next((h['value'] for h in headers if h['name'].lower() == 'subject'), "No Subject")
        sender = next((h['value'] for h in headers if h['name'].lower() == 'from'), "Unknown Sender")

        raw_body = _get_mime_text(payload)
        clean_text = clean_body(raw_body)

        email_data.append({
            "msg_id": msg.get('id'),
            "sender": sender,
            "subject": subject,
            "body": clean_text
        })

    return email_data

if __name__ == "__main__":
    emails = fetch_emails(max_emails=5)
    for e in emails:
        print(f"From: {e['sender']}")
        print(f"Subject: {e['subject']}")
        print(f"Body: {e['body'][:300]}...\n")
        print("-" * 50)
