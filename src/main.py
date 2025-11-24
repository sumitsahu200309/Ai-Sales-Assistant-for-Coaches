# main.py
from fetch_emails import fetch_emails
from email_classifier import classify_intent
from lead_scoring import score_lead
from reply_generator import generate_reply      
from sheet import push_to_sheet
from telegram_bot import send_telegram
from datetime import datetime

HOT_LEAD_THRESHOLD = 80


# --------------------------
# Helper Functions
# --------------------------
def extract_name(from_header: str) -> str:
    if not from_header:
        return "there"
    if "<" in from_header:
        name_part = from_header.split("<")[0].strip().strip('"').strip()
        if name_part and "@" not in name_part:
            return name_part.split()[0]
    if "@" in from_header:
        return from_header.split("@")[0].split(".")[0]
    return from_header.split()[0]


def extract_email(from_header: str) -> str:
    if "<" in from_header:
        return from_header.split("<")[-1].replace(">", "").strip()
    return from_header.strip()


# --------------------------
# MAIN EMAIL PROCESSOR
# --------------------------
def process_emails(max_emails=8):

    emails = fetch_emails(max_emails=max_emails)  #  I use the Gmail API to fetch the latest emails
    processed = []

    print(f"\n🔍 Fetched {len(emails)} emails to process...\n")

    for e in emails:
        timestamp = datetime.now()
        sender = e.get("sender")
        subject = e.get("subject", "")
        body = e.get("body", "")
        msg_id = e.get("msg_id")

        intent = classify_intent(body)
        lead_score = score_lead(body) if intent == "lead" else 0

        # Flag for UI highlighting
        is_hot = intent == "lead" and lead_score >= HOT_LEAD_THRESHOLD

        # ----------------------------------------------------
        # AUTO GENERATE AI DRAFT REPLY FOR LEADS  
        # ----------------------------------------------------
        ai_draft = ""
        if intent == "lead":
            try:
                ai_draft = generate_reply(body)
                print("Auto-generated AI reply for lead.")
            except Exception as ex:
                print(f"AI draft generation failed: {ex}")

        row = {
            "msg_id": msg_id,
            "sender": sender,
            "subject": subject,
            "body": body,
            "intent": intent,
            "lead_score": lead_score,
            "ai_draft": ai_draft,    
            "received_at": timestamp,
            "status": "New",
            "is_hot": is_hot
        }

        processed.append(row)

        # --------------------------
        # HOT LEAD TELEGRAM ALERT
        # --------------------------
        if is_hot:
            try:
                message = (
                    "*HOT LEAD ALERT*\n"
                    f"From: {sender}\n"
                    f"Subject: {subject}\n"
                    f"Score: {lead_score}\n"
                    f"Received: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
                )

                print(f"Sending HOT lead alert to Telegram...")

                send_telegram(message)

                print("Telegram HOT-lead notification sent.")

            except Exception as ex:
                print(f"Failed to send telegram: {ex}")

        print(
            f"[{timestamp}] Processed ID={msg_id} | Intent={intent} | Score={lead_score} | HOT={is_hot}"
        )

    # --------------------------
    # SAVE TO SHEET
    # --------------------------
    try:
        push_to_sheet(processed)
        print("\n Saved to sheet successfully.\n")
    except Exception as ex:
        print(f" Failed to push to sheet: {ex}")

    return processed


# --------------------------
# MAIN EXEC
# --------------------------
if __name__ == "__main__":
    print("\n Starting backend processing...\n")
    process_emails(max_emails=8)
    print("\n Done.\n")
