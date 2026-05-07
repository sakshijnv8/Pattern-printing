import streamlit as st
import pandas as pd
from datetime import datetime
import os
import pywhatkit
import plotly.express as px

USERS = {
    "admin": {"password": "admin123", "role": "Admin"},
    "teacher1": {"password": "teacher123", "role": "Teacher"}
}

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.role = ""

def login(username, password):
    if username in USERS and USERS[username]["password"] == password:
        st.session_state.logged_in = True
        st.session_state.username = username
        st.session_state.role = USERS[username]["role"]
        st.success(f"Logged in as {st.session_state.role}")
    else:
        st.error("Invalid username or password")

def student_login(student_name):
    st.session_state.logged_in = True
    st.session_state.username = student_name
    st.session_state.role = "Student"

def logout():
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.role = ""

def send_whatsapp_auto(contact, student, subject):
    try:
        message = f"⚠ Alert: {student} was absent in {subject} class today."

        pywhatkit.sendwhatmsg_instantly(
            phone_no=contact,
            message=message,
            wait_time=10,
            tab_close=True
        )

        st.success(f"📲 WhatsApp sent to {contact}")

    except Exception as e:
        st.error(f"WhatsApp failed: {e}")

st.set_page_config(page_title="Attendance System", page_icon="📘", layout="wide")

file_path = "attendance_records.csv"

if not os.path.exists(file_path):
    pd.DataFrame(
        columns=["time", "date", "student", "contact", "subject", "status"]
    ).to_csv(file_path, index=False)

records = pd.read_csv(file_path)

if not st.session_state.logged_in:
    st.title("🔐 Login System")

    role = st.radio("Login as:", ["Admin/Teacher", "Student"])

    if role == "Admin/Teacher":
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        if st.button("Login"):
            login(username, password)

    else:
        student_name = st.text_input("Enter Your Name")

        if st.button("Login as Student"):
            student_login(student_name)

    st.stop()

st.sidebar.write(f"👤 {st.session_state.username}")
st.sidebar.write(f"Role: {st.session_state.role}")
st.sidebar.button("Logout", on_click=logout)

menu = st.sidebar.radio(
    "Menu",
    ["Mark Attendance", "View Records", "Analytics", "Low Attendance"]
)

if st.session_state.role == "Student":
    st.title("📊 Your Attendance")

    df = records[records["student"] == st.session_state.username]

    if df.empty:
        st.info("No records found.")
    else:
        st.dataframe(df)

    st.stop()

if menu == "Mark Attendance":
    st.title("📝 Mark Attendance")

    subject = st.text_input("Subject")
    num_students = st.number_input("Number of Students", min_value=1, step=1)

    student_data = []

    for i in range(int(num_students)):
        name = st.text_input(f"Student {i+1} Name", key=f"name{i}")
        contact = st.text_input(f"Contact (+91...)", key=f"contact{i}")
        status = st.radio(f"Status {i+1}", ["Present", "Absent"], key=f"status{i}")

        if name and contact:
            student_data.append({
                "time": datetime.now().strftime("%H:%M:%S"),
                "date": datetime.now().strftime("%d-%m-%Y"),
                "student": name,
                "contact": contact,
                "subject": subject,
                "status": status
            })

    if st.button("Save Attendance") and student_data:
        df = pd.DataFrame(student_data)

        # WhatsApp alerts
        for row in student_data:
            if row["status"] == "Absent":
                send_whatsapp_auto(row["contact"], row["student"], row["subject"])

        df.to_csv(file_path, mode="a", index=False, header=False)
        st.success("✅ Attendance Saved")

if menu == "View Records":
    st.title("📄 Attendance Records")
    st.dataframe(records)

if menu == "Analytics":
    st.title("📊 Attendance Analytics")

    if not records.empty:
        fig = px.pie(records, names="status", title="Attendance Distribution")
        st.plotly_chart(fig)
    else:
        st.info("No data available")

if menu == "Low Attendance":
    st.title("⚠ Low Attendance Students")

    if not records.empty:
        records["score"] = records["status"].apply(lambda x: 1 if x == "Present" else 0)
        summary = records.groupby("student")["score"].mean().reset_index()
        summary["Attendance %"] = round(summary["score"] * 100, 2)

        low = summary[summary["Attendance %"] < 75]

        if low.empty:
            st.success("🎉 No low attendance students")
        else:
            st.dataframe(low)
    else:
        st.info("No data available")