# dashboard.py (stable, with upgraded filters, AI draft & Analytics)
import streamlit as st
import pandas as pd
import os
from main import process_emails
from send_email import send_email
from telegram_bot import send_telegram
from reply_generator import generate_reply
import sheet as sheet_helper
import plotly.express as px

EXCEL_FILE = sheet_helper.EXCEL_FILE

st.set_page_config(page_title="Automated Sales Assistant", layout="wide")
st.title("📬 AI Sales Assistant for Coaches (Review & Send)")

# session state
if "open_msg_id" not in st.session_state:
    st.session_state["open_msg_id"] = ""

# ------------------ TOP BAR ------------------
col1, col2 = st.columns([3, 1])
with col1:
    st.markdown("### Controls")
    if st.button("📥 Fetch & Process New Emails (Backend)"):
        st.info("Running backend processing. This may open an OAuth browser window for Gmail.")
        try:
            process_emails()
            st.success("Backend processing done. New emails logged to sheet.")
        except Exception as ex:
            st.error(f"Backend processing failed: {ex}")

with col2:
    auto_notify_hot = st.checkbox("Notify Hot Leads (Telegram)", value=True)

# ------------------ LOAD DATA ------------------
def load_data():
    if os.path.exists(EXCEL_FILE):
        try:
            df = pd.read_excel(EXCEL_FILE)
        except Exception as e:
            st.error(f"Failed to read sheet: {e}")
            return pd.DataFrame(columns=sheet_helper.HEADERS)
        for c in sheet_helper.HEADERS:
            if c not in df.columns:
                df[c] = ""
        if "Received At" in df.columns:
            df["Received At"] = pd.to_datetime(df["Received At"], errors="coerce")
        return df
    else:
        return pd.DataFrame(columns=sheet_helper.HEADERS)

df = load_data()

# ------------------ SIDEBAR FILTERS ------------------
st.sidebar.header("Filters")

status_options = sorted(df["Status"].dropna().unique().tolist()) if not df.empty else []
selected_status = st.sidebar.multiselect("Status", status_options, default=[])

intent_options = ["lead", "question", "refund", "partnership", "spam"]
selected_intent = st.sidebar.multiselect("Intent", intent_options, default=[])

temp_options = ["Hot", "Warm", "Cold"]
selected_temp = st.sidebar.multiselect("Lead Priority Level", temp_options, default=[])

min_score = int(st.sidebar.number_input("Min Lead Score", min_value=0, max_value=100, value=0))
start_date = st.sidebar.date_input("From Date", None)
end_date = st.sidebar.date_input("To Date", None)

if st.sidebar.button("❌ Clear All Filters"):
    selected_status = []
    selected_intent = []
    selected_temp = []
    min_score = 0
    start_date = None
    end_date = None
    st.rerun()

# ------------------ APPLY FILTERS ------------------
filtered = df.copy()
if not filtered.empty:
    filtered["Lead Score"] = pd.to_numeric(filtered["Lead Score"], errors="coerce").fillna(0).astype(int)

    def get_temp(score):
        if score >= 70:
            return "Hot"
        elif score >= 40:
            return "Warm"
        return "Cold"
    filtered["Priority Level"] = filtered["Lead Score"].apply(get_temp)

    if selected_status:
        filtered = filtered[filtered["Status"].isin(selected_status)]
    if selected_intent:
        filtered = filtered[filtered["Intent"].isin(selected_intent)]
    if selected_temp:
        filtered = filtered[filtered["Priority Level"].isin(selected_temp)]
    filtered = filtered[filtered["Lead Score"] >= min_score]
    if start_date:
        filtered = filtered[filtered["Received At"] >= pd.to_datetime(start_date)]
    if end_date:
        filtered = filtered[filtered["Received At"] <= pd.to_datetime(end_date)]

# ------------------ TABS ------------------
tab1, tab2, tab3 = st.tabs(["📥 Inbox", "🔥 Leads", "📊 Analytics"])

# ------------------ TAB 1: INBOX ------------------
with tab1:
    st.subheader("Inbox (All emails)")
    if filtered.empty:
        st.info("No emails match filters.")
    else:
        for idx, row in filtered.sort_values("Received At", ascending=False).iterrows():
            sender = row.get("Sender", "")
            subject = row.get("Subject", "")
            intent = row.get("Intent", "")
            score = row.get("Lead Score", "")
            status = row.get("Status", "")

            st.markdown(
                f"---\n**From:** {sender}\n\n"
                f"**Subject:** {subject}\n\n"
                f"**Intent:** {intent}  |  **Lead Score:** {score}\n\n"
                f"**Status:** {status}"
            )
            snippet = str(row.get("Body") or "")[:400]

            with st.expander("View message & actions"):
                st.write(snippet)
                cols = st.columns([1,1,1])
                if cols[0].button("Open detail view", key=f"open_{idx}"):
                    st.session_state["open_msg_id"] = str(row.get("MsgID"))
                    st.rerun()
                if cols[1].button("Mark Done", key=f"done_{idx}"):
                    sheet_helper.set_status(row.get("MsgID"), "Done")
                    st.success("Marked Done")
                    st.rerun()
                if cols[2].button("Follow-Up", key=f"follow_{idx}"):
                    sheet_helper.set_status(row.get("MsgID"), "Follow-up")
                    st.success("Marked Follow-Up")
                    st.rerun()

# ------------------ TAB 2: LEADS ------------------
with tab2:
    st.subheader("Leads (review & send)")
    leads = filtered[filtered["Intent"]=="lead"].copy() if not filtered.empty else pd.DataFrame()

    if not leads.empty:
        table_cols = ["MsgID","Sender","Subject","Lead Score","Priority Level","Status","Received At"]
        st.dataframe(leads[table_cols].sort_values("Lead Score", ascending=False), use_container_width=True)
    else:
        st.info("No leads found using current filters.")

    # Lead Detail
    st.markdown("### Open Lead Detail")
    open_msg_id = st.text_input("Enter MsgID to open", value=st.session_state.get("open_msg_id",""))
    if open_msg_id:
        wb, ws, row_idx = sheet_helper.find_row_by_msgid(open_msg_id)
        if row_idx is None:
            st.error("MsgID not found.")
        else:
            header_map = {h:i for i,h in enumerate(sheet_helper.HEADERS)}
            sender = ws.cell(row=row_idx, column=header_map["Sender"]+1).value or ""
            subject = ws.cell(row=row_idx, column=header_map["Subject"]+1).value or ""
            body = ws.cell(row=row_idx, column=header_map["Body"]+1).value or ""
            lead_score = ws.cell(row=row_idx, column=header_map["Lead Score"]+1).value or 0
            ai_draft_existing = ws.cell(row=row_idx, column=header_map["AI Draft Reply"]+1).value or ""
            received_val = ws.cell(row=row_idx, column=header_map["Received At"]+1).value
            
            # --------------------------------------------------
            # AUTO POPULATE AI REPLY FOR LEADS (Only if empty)
            # --------------------------------------------------
            intent = ws.cell(row=row_idx, column=header_map["Intent"]+1).value
            if intent == "lead" and not ai_draft_existing:
                auto_reply = generate_reply(sender_name=sender, email_text=body, intent="lead")
                sheet_helper.update_row_after_draft(open_msg_id, auto_reply)
                ai_draft_existing = auto_reply      
                     
            st.markdown(f"**From:** {sender}\n\n**Subject:** {subject}\n\n**Received At:** {received_val}")
            st.write("### Email Body")
            st.write(body)

            st.write("### AI Draft Reply (editable)")
            draft_default = ai_draft_existing or ""

            if st.button("Generate AI Draft Reply", key=f"gen_{open_msg_id}"):
                ai_draft = generate_reply(sender_name=sender, email_text=body, intent="lead")
                sheet_helper.update_row_after_draft(open_msg_id, ai_draft)
                st.success("Draft generated & saved.")
                st.rerun()

            wb, ws, row_idx = sheet_helper.find_row_by_msgid(open_msg_id)
            draft_default = ws.cell(row=row_idx, column=header_map["AI Draft Reply"]+1).value or draft_default
            edit_area = st.text_area("Edit reply before sending", value=draft_default, height=200)

            colA,colB,colC = st.columns(3)
            with colA:
                if st.button("Approve & Send"):
                    recipient_email = sender.split("<")[-1].replace(">","").strip() if "@" in sender else sender
                    try:
                        send_email(recipient_email,"Re: "+subject,edit_area)
                        sheet_helper.update_row_after_send(open_msg_id,edit_area,coach_action="Approved")
                        if auto_notify_hot and int(lead_score)>=80:
                            send_telegram(f"🔥 HOT Lead Email Sent To: {recipient_email}")
                        st.success("Email sent & sheet updated.")
                        st.rerun()
                    except Exception as ex:
                        st.error(f"Send failed: {ex}")
            with colB:
                if st.button("Save Draft (no send)"):
                    sheet_helper.update_row_after_draft(open_msg_id, edit_area)
                    st.success("Draft saved.")
                    st.rerun()
            with colC:
                if st.button("Reject / Mark Done"):
                    sheet_helper.set_status(open_msg_id,"Rejected")
                    sheet_helper.update_row_after_send(open_msg_id,"",coach_action="Rejected")
                    st.success("Marked as Rejected.")
                    st.rerun()

# ------------------ TAB 3: ANALYTICS ------------------
with tab3:
    st.subheader("📊 Analytics Dashboard")
    if df.empty:
        st.info("No data to display.")
    else:
        # --- Date range filter for analytics ---
        st.markdown("### Filter by Date Range")
        min_date = df["Received At"].min().date() if not df.empty else None
        max_date = df["Received At"].max().date() if not df.empty else None
        start_analytics = st.date_input("Start Date", min_date)
        end_analytics = st.date_input("End Date", max_date)

        df_filtered = df.copy()
        df_filtered["Date"] = df_filtered["Received At"].dt.date

        if start_analytics:
            df_filtered = df_filtered[df_filtered["Date"] >= start_analytics]
        if end_analytics:
            df_filtered = df_filtered[df_filtered["Date"] <= end_analytics]

        if df_filtered.empty:
            st.info("No data in selected date range.")
        else:
            # KPIs
            total_emails = len(df_filtered)
            total_leads = len(df_filtered[df_filtered["Intent"]=="lead"])
            avg_score = round(df_filtered["Lead Score"].mean(),2) if not df_filtered["Lead Score"].empty else 0

            col1,col2,col3 = st.columns(3)
            col1.metric("📥 Total Emails", total_emails)
            col2.metric("🔥 Total Leads", total_leads)
            col3.metric("⭐ Avg Lead Score", avg_score)
            st.markdown("---")

            # --- Leads by Priority (Donut Chart) ---
            df_filtered["Priority Level"] = df_filtered["Lead Score"].apply(
                lambda x: "Hot" if x>=70 else ("Warm" if x>=40 else "Cold")
            )
            fig_priority = px.pie(df_filtered.groupby("Priority Level").size().reset_index(name="Count"),
                                  names="Priority Level", values="Count",
                                  title="Leads by Priority Level", hole=0.4)
            st.plotly_chart(fig_priority, use_container_width=True)

            # --- Leads by Status (Bar Chart) ---
            fig_status = px.bar(df_filtered.groupby("Status").size().reset_index(name="Count"),
                                x="Status", y="Count", color="Status",
                                title="Leads by Status")
            st.plotly_chart(fig_status, use_container_width=True)

            # --- Emails over time ---
            df_time = df_filtered.groupby("Date").size().reset_index(name="Count")
            fig_time = px.line(df_time, x="Date", y="Count", title="Emails Received Over Time")
            st.plotly_chart(fig_time, use_container_width=True)
