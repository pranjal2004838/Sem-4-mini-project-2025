import streamlit as st
import cv2
import os
import pyodbc
import csv
from fpdf import FPDF

from attendance_core import (
    clear_encoding_cache,
    get_active_subject,
    load_reference_encodings,
    process_frame,
)
from azure_database import DatabaseClient

# === Admin Credentials ===
admin_username = "teacher"
admin_password = "Jnadmin123"

# === Streamlit Config ===
st.set_page_config(page_title="Face Recognition Attendance", layout="centered", page_icon="📸")

# === Login Flow Control ===
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

if not st.session_state.logged_in:
    st.markdown("""
        <style>
        .main {
            background-color: #f0f2f6;
        }
        .stForm>form {
            background: #ffffff;
            padding: 2rem;
            border-radius: 12px;
            box-shadow: 0 2px 12px rgba(0,0,0,0.05);
        }
        </style>
    """, unsafe_allow_html=True)

    st.markdown("""
    # 🛡️ Teacher Login
    Please login below to access the admin dashboard.
    """)

    with st.form("login_form"):
        username_input = st.text_input("👤 Username")
        password_input = st.text_input("🔒 Password", type="password")
        login_btn = st.form_submit_button("🔓 Login")

    if login_btn:
        if username_input == admin_username and password_input == admin_password:
            st.session_state["logged_in"] = True
            st.success("✅ Login successful")
            st.rerun()
        else:
            st.error("❌ Invalid credentials")

# === Main App Interface ===
if st.session_state.logged_in:
    st.markdown("""
    <h2 style='text-align: center;'>📸 Face Recognition Attendance System</h2>
    <hr style='margin-bottom: 30px;'>
    """, unsafe_allow_html=True)

    if st.button("🔒 Logout"):
        st.session_state.logged_in = False
        st.rerun()

    driver = '{ODBC Driver 18 for SQL Server}'
    server = 'rtp.database.windows.net'
    database = 'rtp'
    username = 'user22'
    password = 'Azuresql22*'

    conn_str = (
        f"DRIVER={driver};"
        f"SERVER={server};"
        f"DATABASE={database};"
        f"UID={username};"
        f"PWD={password};"
        "Encrypt=yes;"
        "TrustServerCertificate=no;"
        "Connection Timeout=300;"
    )

    try:
        db = DatabaseClient.connect_with_retry(lambda: pyodbc.connect(conn_str))
        db.migrate()
        conn = db.conn
        cursor = db.cursor
        st.success("✅ Connected to Database")
    except Exception as e:
        st.error(f"❌ Failed to connect to Database: {e}")
        st.stop()

    # === Student Management ===
    st.subheader("👨‍🎓 Add / Remove / Modify Students")
    with st.form("student_form"):
        student_id = st.text_input("Student ID (e.g. 401)")
        action = st.selectbox("Action", ["Add", "Remove", "Modify"])
        name = st.text_input("Full Name (only for Add/Modify)")
        photo = st.file_uploader("Upload Student Image (JPG/PNG)", type=["jpg", "jpeg", "png"])
        submitted = st.form_submit_button("Submit")
        if submitted:
            image_folder = 'student_images'
            os.makedirs(image_folder, exist_ok=True)
            image_path = os.path.join(image_folder, f"{student_id}.jpg")

            if action == "Add":
                if os.path.exists(image_path):
                    st.error("❌ Student already present. Kindly modify or delete.")
                else:
                    cursor.execute("INSERT INTO students (student_id, name) VALUES (?, ?)", (student_id, name))
                    conn.commit()
                    if photo is not None:
                        with open(image_path, "wb") as f:
                            f.write(photo.read())
                        st.success("✅ Student and image added successfully.")
                    else:
                        st.warning("Student added, but no image uploaded.")
            elif action == "Remove":
                cursor.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
                conn.commit()
                # Remove image if exists
                if os.path.exists(image_path):
                    os.remove(image_path)
                st.success("🗑️ Student and image removed successfully.")
            elif action == "Modify":
                cursor.execute("UPDATE students SET name = ? WHERE student_id = ?", (name, student_id))
                conn.commit()
                # Update image if new photo uploaded
                if photo is not None:
                    with open(image_path, "wb") as f:
                        f.write(photo.read())
                    st.success("✏️ Student and image updated successfully.")
                else:
                    st.success("✏️ Student info updated (no image change).")

    # === Face Recognition Attendance ===
    st.subheader("📷 Start Webcam Attendance")
    if st.button("Start Attendance Session"):
        subject = get_active_subject()
        if subject is None:
            st.warning("Attendance window closed or no class at this time.")
            st.stop()

        known_encodings, known_ids = load_reference_encodings("student_images")
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        seen = set()
        stframe = st.empty()
        if "stop_camera" not in st.session_state:
            st.session_state["stop_camera"] = False
        if st.button("⏹️ Stop Camera", key="stop_camera_btn"):
            st.session_state["stop_camera"] = True

        while not st.session_state["stop_camera"]:
            ret, frame = cap.read()
            if not ret:
                break

            for res in process_frame(frame, known_encodings, known_ids, scale=0.5):
                top, right, bottom, left = res["box"]
                status = res["status"]
                student_id = res["student_id"]

                if status == "match" and student_id not in seen:
                    db.log_attendance(student_id, subject)
                    seen.add(student_id)
                elif status == "review" and res["distance"] is not None:
                    db.log_review(student_id, subject, res["distance"])

                color = (0, 255, 0) if status == "match" else (0, 165, 255) if status == "review" else (0, 0, 255)
                label = f"{student_id} (review)" if status == "review" else student_id
                cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                cv2.putText(frame, label, (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.75, color, 2)

            stframe.image(frame, channels="BGR")

        cap.release()
        cv2.destroyAllWindows()
        st.success("✅ Attendance marked successfully.")

    # === Full CSV and PDF Summary Export ===
    st.subheader("📄 Download Attendance Summary")
    if st.button("📤 Generate CSV & PDF Report", key="generate_report"):
        subjects = ['PTSP', 'EMTL', 'ADC', 'LDICA', 'ECA', 'ECA LAB', 'LDICA LAB', 'ADC LAB', 'GS LAB']
        students = [str(i) for i in range(401, 465)]
        summary_data = []
        subject_totals = {}

        # Calculate total number of classes conducted for each subject
        for subj in subjects:
            cursor.execute("SELECT COUNT(DISTINCT CAST(timestamp AS DATE)) FROM attendance_logs WHERE subject = ?", (subj,))
            subject_totals[subj] = cursor.fetchone()[0]

        total_classes = sum(subject_totals.values())

        for idx, student_id in enumerate(students, start=1):
            row = {'S.NO': idx, 'Student ID': student_id}
            attended_total = 0
            for subj in subjects:
                cursor.execute("SELECT COUNT(DISTINCT CAST(timestamp AS DATE)) FROM attendance_logs WHERE student_id = ? AND subject = ?", (student_id, subj))
                attended = cursor.fetchone()[0]
                row[subj] = attended
                attended_total += attended
            row['TOTAL'] = attended_total
            row['PERCENTAGE'] = round((attended_total / total_classes) * 100, 2) if total_classes else 0
            summary_data.append(row)

        # Add last row for class totals
        total_row = {'S.NO': '', 'Student ID': 'CLASSES HELD'}
        total_sum = 0
        for subj in subjects:
            total_row[subj] = subject_totals[subj]
            total_sum += subject_totals[subj]
        total_row['TOTAL'] = total_sum
        total_row['PERCENTAGE'] = ''

        csv_file = 'attendance_summary.csv'
        with open(csv_file, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['S.NO', 'Student ID'] + subjects + ['TOTAL', 'PERCENTAGE'])
            writer.writeheader()
            for row in summary_data:
                writer.writerow(row)
            writer.writerow(total_row)

        # Generate PDF
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=8)
        pdf.cell(200, 10, txt="Semester Attendance Report", ln=True, align='C')
        with open(csv_file, newline='') as f:
            reader = csv.reader(f)
            for row in reader:
                line = " | ".join(row)
                pdf.cell(0, 6, txt=line, ln=True)
        pdf_file = 'attendance_summary.pdf'
        pdf.output(pdf_file)

        st.success("✅ Attendance report generated!")
        with open(csv_file, "rb") as f:
            st.download_button("⬇️ Download CSV", key="download_csv", data=f, file_name=csv_file, mime="text/csv")
        with open(pdf_file, "rb") as f:
            st.download_button("⬇️ Download PDF", key="download_pdf", data=f, file_name=pdf_file, mime="application/pdf")