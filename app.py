# app.py

import streamlit as st
import imaplib
import email
import os
import zipfile
import shutil
from email.header import decode_header

# 📁 Prepare temp folder
TEMP_FOLDER = "backup_data"
if not os.path.exists(TEMP_FOLDER):
    os.makedirs(TEMP_FOLDER)

# 📦 Clean previous run
def clear_folder(folder):
    if os.path.exists(folder):
        shutil.rmtree(folder)
    os.makedirs(folder)

# 🧹 Safe filenames
def clean(text):
    return "".join(c if c.isalnum() else "_" for c in text)

# 💬 Title
st.title("📥 Email Backup: EML + Attachments")
st.markdown("Backup your emails in `.eml` format along with attachments as a downloadable ZIP file.")

# 🧾 Form input
with st.form("login_form"):
    email_user = st.text_input("Email Address")
    email_pass = st.text_input("Password / App Password", type="password")
    imap_server = st.text_input("IMAP Server", value="imap.gmail.com")
    submitted = st.form_submit_button("📤 Start Backup")

if submitted:
    try:
        st.info("Connecting to server...")
        mail = imaplib.IMAP4_SSL(imap_server)
        mail.login(email_user, email_pass)
        mail.select("inbox")
        status, messages = mail.search(None, "ALL")
        email_ids = messages[0].split()

        clear_folder(TEMP_FOLDER)

        st.success(f"✅ Connected. Found {len(email_ids)} emails. Starting download...")

        for i, eid in enumerate(email_ids[:50], 1):  # Limit to first 50 mails for demo
            _, msg_data = mail.fetch(eid, "(RFC822)")
            raw_email = msg_data[0][1]
            msg = email.message_from_bytes(raw_email)

            # Subject
            subject, encoding = decode_header(msg.get("Subject"))[0]
            if isinstance(subject, bytes):
                subject = subject.decode(encoding or "utf-8", errors="ignore")
            subject = clean(subject or "no_subject")

            filename_base = f"{i:04d}_{subject}"
            eml_path = os.path.join(TEMP_FOLDER, f"{filename_base}.eml")

            with open(eml_path, "wb") as f:
                f.write(raw_email)

            # Attachments
            for part in msg.walk():
                if part.get_content_maintype() == 'multipart':
                    continue
                if part.get("Content-Disposition") is None:
                    continue
                filename = part.get_filename()
                if filename:
                    filename = clean(filename)
                    att_path = os.path.join(TEMP_FOLDER, f"{filename_base}_{filename}")
                    with open(att_path, "wb") as af:
                        af.write(part.get_payload(decode=True))

            st.write(f"📩 Downloaded: {filename_base}")
        mail.logout()

        # ZIP
        zip_path = "email_backup.zip"
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, _, files in os.walk(TEMP_FOLDER):
                for file in files:
                    zipf.write(os.path.join(root, file), arcname=file)

        # 📎 Download button
        with open(zip_path, "rb") as f:
            st.download_button("⬇️ Download ZIP", f, file_name="email_backup.zip")

        st.success("🎉 Backup complete!")

    except Exception as e:
        st.error(f"❌ Error: {e}")