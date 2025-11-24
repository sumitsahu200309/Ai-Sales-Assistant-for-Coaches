# sheet.py
import os
from openpyxl import Workbook, load_workbook
from datetime import datetime

EXCEL_FILE = "/home/is5099/Music/CoachingEmails000001.xlsx"  # TODO: update path if needed
SHEET_NAME = "Sheet1"

HEADERS = [
    "MsgID",         # message id to dedupe
    "Sender",
    "Subject",
    "Body",
    "Intent",
    "Lead Score",
    "AI Draft Reply",   # stored when generated (optional)
    "Approved Reply",   # final sent reply
    "Coach Action",     # Approved / Edited / Rejected / None
    "Received At",
    "Replied At",
    "Status"
]

def get_sheet():
    if os.path.exists(EXCEL_FILE):
        wb = load_workbook(EXCEL_FILE)
        if SHEET_NAME in wb.sheetnames:
            ws = wb[SHEET_NAME]
        else:
            ws = wb.create_sheet(SHEET_NAME)
            ws.append(HEADERS)
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = SHEET_NAME
        ws.append(HEADERS)
    return wb, ws


def is_duplicate(ws, msg_id):
    """Check by message id to avoid duplicates."""
    for row in ws.iter_rows(min_row=2, values_only=True):
        existing_msg_id = row[0]
        if existing_msg_id == msg_id:
            return True
    return False


def push_to_sheet(processed_emails):
    """
    processed_emails: list of dicts with keys:
      msg_id, sender, subject, body, intent, lead_score, received_at, status, ai_draft
    """
    wb, ws = get_sheet()
    added = 0
    for email in processed_emails:
        msg_id = email.get("msg_id")
        if is_duplicate(ws, msg_id):
            print(f" Skipped duplicate msg_id: {msg_id}")
            continue

        row = [
            msg_id,
            email.get("sender", ""),
            email.get("subject", ""),
            (email.get("body") or "")[:500],
            email.get("intent", ""),
            email.get("lead_score", ""),
            email.get("ai_draft", ""),    # <-- AUTO AI REPLY ADDED HERE
            "",  # Approved Reply
            "",  # Coach Action
            email.get("received_at", datetime.now()),
            "",  # Replied At
            email.get("status", "New")
        ]
        ws.append(row)
        added += 1

    wb.save(EXCEL_FILE)
    print(f" {added} new emails logged to {EXCEL_FILE}")


def find_row_by_msgid(msg_id):
    wb, ws = get_sheet()
    for idx, row in enumerate(ws.iter_rows(min_row=2, values_only=False), start=2):
        if row[0].value == msg_id:
            return wb, ws, idx
    return wb, ws, None


def update_row_after_draft(msg_id, ai_draft_text):
    wb, ws, row_idx = find_row_by_msgid(msg_id)
    if row_idx is None:
        return False
    col = HEADERS.index("AI Draft Reply") + 1
    ws.cell(row=row_idx, column=col).value = ai_draft_text[:500]
    wb.save(EXCEL_FILE)
    return True


def update_row_after_send(msg_id, approved_reply_text, coach_action="Approved"):
    wb, ws, row_idx = find_row_by_msgid(msg_id)
    if row_idx is None:
        return False

    approved_col = HEADERS.index("Approved Reply") + 1
    action_col = HEADERS.index("Coach Action") + 1
    replied_at_col = HEADERS.index("Replied At") + 1
    status_col = HEADERS.index("Status") + 1

    ws.cell(row=row_idx, column=approved_col).value = approved_reply_text[:500]
    ws.cell(row=row_idx, column=action_col).value = coach_action
    ws.cell(row=row_idx, column=replied_at_col).value = datetime.now()
    ws.cell(row=row_idx, column=status_col).value = "Done"

    wb.save(EXCEL_FILE)
    return True


def set_status(msg_id, status):
    wb, ws, row_idx = find_row_by_msgid(msg_id)
    if row_idx is None:
        return False
    status_col = HEADERS.index("Status") + 1
    ws.cell(row=row_idx, column=status_col).value = status
    wb.save(EXCEL_FILE)
    return True
