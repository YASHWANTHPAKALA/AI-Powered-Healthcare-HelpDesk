from datetime import datetime, timedelta

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash

from werkzeug.utils import secure_filename

import sqlite3

import database

import joblib

import pandas as pd

import random

import markdown

import os

import pdfplumber
import smtplib
from email.message import EmailMessage
# =========================================================
# EMAIL CONFIGURATION
# =========================================================

EMAIL_ADDRESS = "aihealthcarehelpdesk@gmail.com"

EMAIL_APP_PASSWORD = os.getenv("EMAIL_APP_PASSWORD", "")# Set your Gmail App Password in the environment

SMTP_SERVER = "smtp.gmail.com"

SMTP_PORT = 587
from groq import Groq

from config import GROQ_API_KEY
from report_config import REPORT_GROQ_API_KEY

# ==============================
# Flask App
# ==============================

app = Flask(__name__)

# ==============================
# Secret Key
# ==============================
app.secret_key = os.getenv("FLASK_SECRET_KEY")

# ==============================
# Upload Folder
# ==============================

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ==============================
# Groq Clients
# ==============================

# AI Chatbot
client = Groq(
    api_key=GROQ_API_KEY
)

# AI Lab Report Analyzer
report_client = Groq(
    api_key=REPORT_GROQ_API_KEY
)

# ==============================
# Load AI Model
# ==============================

model = joblib.load("model/disease_model.pkl")
mlb = joblib.load("model/mlb.pkl")

# ==============================
# Load CSV Datasets
# ==============================

description_df = pd.read_csv("dataset/symptom_Description.csv")
precaution_df = pd.read_csv("dataset/symptom_precaution.csv")
medication_df = pd.read_csv("dataset/medications.csv")
diet_df = pd.read_csv("dataset/diets.csv")
workout_df = pd.read_csv("dataset/workout.csv")
health_tips_df = pd.read_csv("dataset/health_tips.csv")

# ==============================
# Home
# ==============================

@app.route("/")
def home():
    return render_template("index.html")


# ==============================
# Login
# ==============================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("healthcare.db")
        conn.row_factory = sqlite3.Row

        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT
                id,
                fullname,
                email,
                password,
                role
            FROM users
            WHERE email = ? AND password = ?
            """,
            (email, password)
        )

        user = cursor.fetchone()

        conn.close()

        if user:

            # Save login information
            session["user_id"] = user["id"]
            session["fullname"] = user["fullname"]
            session["email"] = user["email"]
            session["role"] = user["role"]

            # Doctor → Doctor Dashboard
            if user["role"] == "doctor":
                return redirect(url_for("doctor_dashboard"))

            # Patient → Patient Dashboard
            return redirect(url_for("dashboard"))

        else:

            return "Invalid Email or Password"

    return render_template("login.html")
# =========================================================
# SEND EMAIL
# =========================================================

def send_email(to_email, subject, body):

    try:

        # Create email message
        message = EmailMessage()

        message["Subject"] = subject
        message["From"] = EMAIL_ADDRESS
        message["To"] = to_email

        # -------------------------------------------------
        # Plain-text fallback
        # -------------------------------------------------

        plain_text = f"""
AI HealthCare HelpDesk

{subject}

Hello,

Your password reset OTP is included in this email.

Please use the OTP shown in the HTML version of this email.

This OTP is valid for 10 minutes.

If you did not request this password reset, please ignore this email.

Regards,
AI HealthCare HelpDesk
"""

        # Add plain text version
        message.set_content(plain_text)

        # -------------------------------------------------
        # Add HTML version
        # -------------------------------------------------

        message.add_alternative(
            body,
            subtype="html"
        )

        # -------------------------------------------------
        # Connect to Gmail SMTP
        # -------------------------------------------------

        with smtplib.SMTP(
            SMTP_SERVER,
            SMTP_PORT
        ) as server:

            server.starttls()

            server.login(
                EMAIL_ADDRESS,
                EMAIL_APP_PASSWORD
            )

            server.send_message(message)

        print("EMAIL SENT SUCCESSFULLY")

        return True

    except Exception as e:

        print("EMAIL ERROR:", e)

        return False


# =========================================================
# FORGOT PASSWORD - SEND OTP
# =========================================================

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip()

        # ---------------------------------------------
        # Check email
        # ---------------------------------------------

        if not email:

            flash(
                "Please enter your email address.",
                "danger"
            )

            return redirect(
                url_for("forgot_password")
            )

        # ---------------------------------------------
        # Check user in database
        # ---------------------------------------------

        conn = sqlite3.connect(
            "healthcare.db"
        )

        conn.row_factory = sqlite3.Row

        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT id, fullname, email
            FROM users
            WHERE email = ?
            """,
            (email,)
        )

        user = cursor.fetchone()

        conn.close()

        # ---------------------------------------------
        # User not found
        # ---------------------------------------------

        if not user:

            flash(
                "No account found with this email address.",
                "danger"
            )

            return redirect(
                url_for("forgot_password")
            )

        # ---------------------------------------------
        # Generate 6-digit OTP
        # ---------------------------------------------

        otp = str(
            random.randint(
                100000,
                999999
            )
        )

        # ---------------------------------------------
        # OTP expires after 10 minutes
        # ---------------------------------------------

        otp_expiry = (
            datetime.now()
            + timedelta(minutes=10)
        )

        # ---------------------------------------------
        # Store reset information in session
        # ---------------------------------------------

        session["reset_email"] = email

        session["reset_otp"] = otp

        session["reset_otp_expiry"] = (
            otp_expiry.isoformat()
        )

        session["otp_verified"] = False

        # ---------------------------------------------
        # Email subject
        # ---------------------------------------------

        subject = (
            "AI HealthCare HelpDesk - "
            "Password Reset OTP"
        )

        # ---------------------------------------------
        # Email body
        # ---------------------------------------------
        # ---------------------------------------------
        # Send OTP Email
        # ---------------------------------------------

        subject = "AI HealthCare HelpDesk - Password Reset OTP"

        body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>AI HealthCare HelpDesk</title>
</head>

<body style="
    margin:0;
    padding:0;
    background:#f1f5f9;
    font-family:Arial,Helvetica,sans-serif;
">

<table width="100%" cellpadding="0" cellspacing="0" border="0"
       style="background:#f1f5f9;padding:40px 15px;">

<tr>
<td align="center">

<table width="600" cellpadding="0" cellspacing="0" border="0"
       style="
       max-width:600px;
       width:100%;
       background:#ffffff;
       border-radius:18px;
       overflow:hidden;
       box-shadow:0 8px 30px rgba(0,0,0,0.10);
       ">

<!-- ================= HEADER ================= -->

<tr>
<td style="
    background:linear-gradient(135deg,#0d6efd,#22c1c3);
    padding:35px 30px;
    text-align:center;
">

<div style="
    font-size:42px;
    line-height:1;
    margin-bottom:12px;
">
❤️
</div>

<div style="
    color:#ffffff;
    font-size:26px;
    font-weight:bold;
">
AI HealthCare HelpDesk
</div>

<div style="
    color:#eafcff;
    font-size:14px;
    margin-top:8px;
">
AI-Powered Healthcare Platform
</div>

</td>
</tr>


<!-- ================= CONTENT ================= -->

<tr>
<td style="padding:40px 40px 30px 40px;">

<h1 style="
    margin:0 0 15px 0;
    color:#172033;
    font-size:25px;
    text-align:center;
">
Password Reset Request
</h1>

<p style="
    margin:0 0 20px 0;
    color:#475569;
    font-size:16px;
    line-height:1.7;
">
Hello <strong>{user["fullname"]}</strong>,
</p>

<p style="
    margin:0 0 25px 0;
    color:#475569;
    font-size:16px;
    line-height:1.7;
">
We received a request to reset the password
for your AI HealthCare HelpDesk account.
Use the verification code below to continue.
</p>


<!-- ================= OTP BOX ================= -->

<table width="100%" cellpadding="0" cellspacing="0" border="0">

<tr>

<td align="center"
    style="
    background:#eff6ff;
    border:2px dashed #0d6efd;
    border-radius:14px;
    padding:25px;
    ">

<div style="
    color:#64748b;
    font-size:13px;
    margin-bottom:10px;
    text-transform:uppercase;
    letter-spacing:1px;
">
Verification Code
</div>

<div style="
    color:#0d6efd;
    font-size:36px;
    font-weight:bold;
    letter-spacing:8px;
">
{otp}
</div>

</td>

</tr>

</table>


<p style="
    margin:25px 0 10px 0;
    color:#475569;
    font-size:15px;
    text-align:center;
">
This verification code is valid for
<strong>10 minutes</strong>.
</p>


<!-- ================= SECURITY NOTICE ================= -->

<p style="
    margin:25px 0 0 0;
    padding:15px;
    background:#fff7ed;
    border-radius:10px;
    color:#92400e;
    font-size:14px;
    line-height:1.6;
">
🔒 <strong>Security Notice:</strong><br>
If you did not request this password reset,
you can safely ignore this email.
Your account remains secure.
</p>

</td>
</tr>


<!-- ================= FOOTER ================= -->

<tr>

<td style="
    background:#f8fafc;
    padding:25px;
    text-align:center;
    border-top:1px solid #e2e8f0;
">

<div style="
    color:#0d6efd;
    font-size:17px;
    font-weight:bold;
">
AI HealthCare HelpDesk
</div>

<div style="
    color:#64748b;
    font-size:13px;
    margin-top:8px;
">
Secure • Smart • Healthcare
</div>

<div style="
    color:#94a3b8;
    font-size:12px;
    margin-top:15px;
">
This is an automated email. Please do not reply.
</div>

</td>

</tr>

</table>

</td>
</tr>

</table>

</body>
</html>
"""


        # ---------------------------------------------
        # Send OTP email
        # ---------------------------------------------

        email_sent = send_email(
            email,
            subject,
            body
        )


        # ---------------------------------------------
        # Email failed
        # ---------------------------------------------

        if not email_sent:

            session.pop(
                "reset_email",
                None
            )

            session.pop(
                "reset_otp",
                None
            )

            session.pop(
                "reset_otp_expiry",
                None
            )

            session.pop(
                "otp_verified",
                None
            )

            flash(
                "Unable to send OTP email. Please try again.",
                "danger"
            )

            return redirect(
                url_for("forgot_password")
            )


        # ---------------------------------------------
        # Email sent successfully
        # ---------------------------------------------

        flash(
            "OTP has been sent to your email.",
            "success"
        )

        return redirect(
            url_for("verify_otp")
        )
    # ---------------------------------------------
    # GET - show forgot password page
    # ---------------------------------------------

    return render_template(
        "forgot_password.html"
    )


# =========================================================
# VERIFY OTP
# =========================================================

@app.route("/verify-otp", methods=["GET", "POST"])
def verify_otp():

    # your complete verify OTP code here

    if "reset_email" not in session:
        flash(
            "Please request a password reset first.",
            "danger"
        )
        return redirect(
            url_for("forgot_password")
        )

    if request.method == "POST":

        entered_otp = request.form.get(
            "otp",
            ""
        ).strip()

        saved_otp = session.get("reset_otp")
        expiry_string = session.get("reset_otp_expiry")

        if not saved_otp or not expiry_string:

            flash(
                "OTP session expired. Please request a new OTP.",
                "danger"
            )

            return redirect(
                url_for("forgot_password")
            )

        try:

            expiry_time = datetime.fromisoformat(
                expiry_string
            )

        except ValueError:

            session.pop("reset_otp", None)
            session.pop("reset_otp_expiry", None)
            session.pop("reset_email", None)

            flash(
                "Invalid OTP session. Please request a new OTP.",
                "danger"
            )

            return redirect(
                url_for("forgot_password")
            )

        if datetime.now() > expiry_time:

            session.pop("reset_otp", None)
            session.pop("reset_otp_expiry", None)

            flash(
                "OTP has expired. Please request a new OTP.",
                "danger"
            )

            return redirect(
                url_for("forgot_password")
            )

        if entered_otp != saved_otp:

            flash(
                "Invalid OTP. Please try again.",
                "danger"
            )

            return redirect(
                url_for("verify_otp")
            )

        # OTP CORRECT

        session["otp_verified"] = True

        session.pop("reset_otp", None)
        session.pop("reset_otp_expiry", None)

        flash(
            "OTP verified successfully.",
            "success"
        )

        return redirect(
            url_for("reset_password")
        )

    return render_template(
        "verify_otp.html"
    )


# =========================================================
# RESET PASSWORD
# =========================================================

@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():

    if not session.get("otp_verified"):

        flash(
            "Please verify the OTP first.",
            "danger"
        )

        return redirect(
            url_for("forgot_password")
        )

    if request.method == "POST":

        new_password = request.form.get(
            "password",
            ""
        ).strip()

        confirm_password = request.form.get(
            "confirm_password",
            ""
        ).strip()

        if not new_password or not confirm_password:

            flash(
                "Please enter both password fields.",
                "danger"
            )

            return redirect(
                url_for("reset_password")
            )

        if new_password != confirm_password:

            flash(
                "Passwords do not match.",
                "danger"
            )

            return redirect(
                url_for("reset_password")
            )

        email = session.get("reset_email")

        if not email:

            flash(
                "Password reset session expired. Please try again.",
                "danger"
            )

            return redirect(
                url_for("forgot_password")
            )

        conn = sqlite3.connect("healthcare.db")

        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE users
            SET password = ?
            WHERE email = ?
            """,
            (
                new_password,
                email
            )
        )

        conn.commit()
        conn.close()

        session.pop("reset_email", None)
        session.pop("otp_verified", None)
        session.pop("reset_otp", None)
        session.pop("reset_otp_expiry", None)

        flash(
            "Password reset successfully. You can now login.",
            "success"
        )

        return redirect(
            url_for("login")
        )

    return render_template(
        "reset_password.html"
    )
# =========================================================
# DOCTOR DASHBOARD
# =========================================================
# =========================================================
# DOCTOR DASHBOARD
# =========================================================

@app.route("/doctor-dashboard")
def doctor_dashboard():

    # ---------------------------------------------
    # Login check
    # ---------------------------------------------
    if "user_id" not in session:
        return redirect(url_for("login"))

    # ---------------------------------------------
    # Only doctors can access this dashboard
    # ---------------------------------------------
    if session.get("role") != "doctor":
        return redirect(url_for("dashboard"))

    # ---------------------------------------------
    # Database connection
    # ---------------------------------------------
    conn = sqlite3.connect("healthcare.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # ---------------------------------------------
    # Get Pending appointments
    # ---------------------------------------------
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM appointments
        JOIN doctors
            ON appointments.doctor_id = doctors.id
        WHERE doctors.user_id = ?
        AND appointments.status = 'Pending'
    """, (session["user_id"],))

    pending_count = cursor.fetchone()["total"]

    # ---------------------------------------------
    # Get Confirmed appointments
    # ---------------------------------------------
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM appointments
        JOIN doctors
            ON appointments.doctor_id = doctors.id
        WHERE doctors.user_id = ?
        AND appointments.status = 'Confirmed'
    """, (session["user_id"],))

    confirmed_count = cursor.fetchone()["total"]

    # ---------------------------------------------
    # Get total unique patients
    # ---------------------------------------------
    cursor.execute("""
        SELECT COUNT(DISTINCT appointments.patient_id) AS total
        FROM appointments
        JOIN doctors
            ON appointments.doctor_id = doctors.id
        WHERE doctors.user_id = ?
    """, (session["user_id"],))

    patient_count = cursor.fetchone()["total"]

    # ---------------------------------------------
    # Close database
    # ---------------------------------------------
    conn.close()

    # ---------------------------------------------
    # Render dashboard
    # ---------------------------------------------
    return render_template(
        "doctor_dashboard.html",

        fullname=session["fullname"],

        pending_count=pending_count,

        confirmed_count=confirmed_count,

        patient_count=patient_count
    )
# DOCTOR PROFILE - LOGGED-IN DOCTOR
# =========================================================
@app.route("/doctor-profile")
def logged_in_doctor_profile():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "doctor":
        return redirect(url_for("dashboard"))

    conn = sqlite3.connect("healthcare.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            doctors.id,
            users.fullname,
            users.email,
            doctors.specialization,
            doctors.qualification,
            doctors.experience,
            doctors.hospital,
            doctors.phone,
            doctors.bio
        FROM doctors
        JOIN users
            ON doctors.user_id = users.id
        WHERE doctors.user_id = ?
    """, (session["user_id"],))

    doctor = cursor.fetchone()

    conn.close()

    if doctor is None:
        return "Doctor profile not found.", 404

    return render_template(
        "doctor_profile.html",
        doctor=doctor,
        fullname=session["fullname"]
    )


# =========================================================
# DOCTOR APPOINTMENTS
# =========================================================

@app.route("/doctor-appointments")
def doctor_appointments():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "doctor":
        return redirect(url_for("dashboard"))

    conn = sqlite3.connect("healthcare.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            appointments.id,
            appointments.appointment_date,
            appointments.appointment_time,
            appointments.reason,
            appointments.status,
            appointments.created_at,
            users.fullname AS patient_name,
            users.email AS patient_email
        FROM appointments
        JOIN doctors
            ON appointments.doctor_id = doctors.id
        JOIN users
            ON appointments.patient_id = users.id
        WHERE doctors.user_id = ?
        ORDER BY
            appointments.appointment_date ASC,
            appointments.appointment_time ASC
    """, (session["user_id"],))

    appointments = cursor.fetchall()

    conn.close()

    return render_template(
        "doctor_appointments.html",
        appointments=appointments,
        fullname=session["fullname"]
    )


# =========================================================
# ACCEPT APPOINTMENT
# =========================================================

@app.route("/accept-appointment/<int:appointment_id>", methods=["POST"])
def accept_appointment(appointment_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "doctor":
        return redirect(url_for("dashboard"))

    conn = sqlite3.connect("healthcare.db")
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE appointments
        SET status = 'Confirmed'
        WHERE id = ?
        AND doctor_id = (
            SELECT id
            FROM doctors
            WHERE user_id = ?
        )
        AND status = 'Pending'
    """, (
        appointment_id,
        session["user_id"]
    ))

    conn.commit()
    conn.close()

    return redirect(url_for("doctor_appointments"))


# =========================================================
# REJECT APPOINTMENT
# =========================================================

@app.route("/reject-appointment/<int:appointment_id>", methods=["POST"])
def reject_appointment(appointment_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "doctor":
        return redirect(url_for("dashboard"))

    conn = sqlite3.connect("healthcare.db")
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE appointments
        SET status = 'Cancelled'
        WHERE id = ?
        AND doctor_id = (
            SELECT id
            FROM doctors
            WHERE user_id = ?
        )
        AND status = 'Pending'
    """, (
        appointment_id,
        session["user_id"]
    ))

    conn.commit()
    conn.close()

    return redirect(url_for("doctor_appointments"))


# =========================================================
# DOCTOR MY PATIENTS
# =========================================================
# =========================================================
# DOCTOR MY PATIENTS
# =========================================================
# =========================================================
# DOCTOR MY PATIENTS
# PROFESSIONAL PATIENT DIRECTORY
# =========================================================

@app.route("/doctor-patients")
def doctor_patients():

    # -----------------------------------------------------
    # Login check
    # -----------------------------------------------------
    if "user_id" not in session:
        return redirect(url_for("login"))

    # -----------------------------------------------------
    # Doctor-only access
    # -----------------------------------------------------
    if session.get("role") != "doctor":
        return redirect(url_for("dashboard"))

    # -----------------------------------------------------
    # Database connection
    # -----------------------------------------------------
    conn = sqlite3.connect("healthcare.db")
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    # -----------------------------------------------------
    # Today's and tomorrow's dates
    # -----------------------------------------------------
    today = datetime.now().date()
    tomorrow = today + timedelta(days=1)

    today_str = today.strftime("%Y-%m-%d")
    tomorrow_str = tomorrow.strftime("%Y-%m-%d")

    # -----------------------------------------------------
    # Get all patients who have appointments
    # with the logged-in doctor
    # -----------------------------------------------------
    cursor.execute("""
        SELECT DISTINCT
            users.id AS patient_id,
            users.fullname AS patient_name,
            users.email AS patient_email
        FROM appointments

        JOIN doctors
            ON appointments.doctor_id = doctors.id

        JOIN users
            ON appointments.patient_id = users.id

        WHERE doctors.user_id = ?

        ORDER BY users.fullname ASC
    """, (
        session["user_id"],
    ))

    patients = cursor.fetchall()

    # -----------------------------------------------------
    # Get today's and tomorrow's appointments
    # -----------------------------------------------------
    cursor.execute("""
        SELECT
            appointments.id,
            appointments.patient_id,
            appointments.appointment_date,
            appointments.appointment_time,
            appointments.reason,
            appointments.status,
            appointments.created_at,

            users.fullname AS patient_name,
            users.email AS patient_email

        FROM appointments

        JOIN doctors
            ON appointments.doctor_id = doctors.id

        JOIN users
            ON appointments.patient_id = users.id

        WHERE doctors.user_id = ?

        AND appointments.appointment_date IN (?, ?)

        ORDER BY
            appointments.appointment_date ASC,
            appointments.appointment_time ASC
    """, (
        session["user_id"],
        today_str,
        tomorrow_str
    ))

    appointment_rows = cursor.fetchall()

    conn.close()

    # -----------------------------------------------------
    # Prepare appointment data for each patient
    # -----------------------------------------------------

    patient_appointments = {}

    for appointment in appointment_rows:

        patient_id = appointment["patient_id"]

        if patient_id not in patient_appointments:
            patient_appointments[patient_id] = {
                "today": [],
                "tomorrow": []
            }

        if appointment["appointment_date"] == today_str:

            patient_appointments[patient_id]["today"].append(
                appointment
            )

        elif appointment["appointment_date"] == tomorrow_str:

            patient_appointments[patient_id]["tomorrow"].append(
                appointment
            )

    # -----------------------------------------------------
    # Statistics
    # -----------------------------------------------------

    today_appointments = 0
    tomorrow_appointments = 0
    pending_appointments = 0

    for appointment in appointment_rows:

        if appointment["appointment_date"] == today_str:
            today_appointments += 1

        elif appointment["appointment_date"] == tomorrow_str:
            tomorrow_appointments += 1

        if appointment["status"] == "Pending":
            pending_appointments += 1

    # -----------------------------------------------------
    # Render professional patient directory
    # -----------------------------------------------------

    return render_template(
        "doctor_patients.html",
        patients=patients,
        patient_appointments=patient_appointments,
        today=today_str,
        tomorrow=tomorrow_str,
        today_display=today.strftime("%d %b %Y"),
        tomorrow_display=tomorrow.strftime("%d %b %Y"),
        today_appointments=today_appointments,
        tomorrow_appointments=tomorrow_appointments,
        pending_appointments=pending_appointments,
        fullname=session["fullname"]
    )
# =========================================================
# DOCTOR VIEW PATIENT DETAILS
# =========================================================

@app.route("/doctor-patient/<int:patient_id>")
def doctor_patient_details(patient_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "doctor":
        return redirect(url_for("dashboard"))

    conn = sqlite3.connect("healthcare.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Patient information
    cursor.execute("""
        SELECT DISTINCT
            users.id AS patient_id,
            users.fullname AS patient_name,
            users.email AS patient_email
        FROM appointments
        JOIN doctors
            ON appointments.doctor_id = doctors.id
        JOIN users
            ON appointments.patient_id = users.id
        WHERE doctors.user_id = ?
        AND users.id = ?
    """, (
        session["user_id"],
        patient_id
    ))

    patient = cursor.fetchone()

    if patient is None:
        conn.close()
        return "Patient not found.", 404

    # Patient appointments with this doctor
    cursor.execute("""
        SELECT
            appointments.id,
            appointments.appointment_date,
            appointments.appointment_time,
            appointments.reason,
            appointments.status,
            appointments.created_at
        FROM appointments
        JOIN doctors
            ON appointments.doctor_id = doctors.id
        WHERE doctors.user_id = ?
        AND appointments.patient_id = ?
        ORDER BY
            appointments.appointment_date DESC,
            appointments.appointment_time DESC
    """, (
        session["user_id"],
        patient_id
    ))

    appointments = cursor.fetchall()

    conn.close()

    return render_template(
        "doctor_patient_details.html",
        patient=patient,
        appointments=appointments,
        fullname=session["fullname"]
    )
# ==============================
# Register
# ==============================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        fullname = request.form.get("fullname", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        role = request.form.get("role", "patient")

        # ------------------------------
        # Basic validation
        # ------------------------------

        if not fullname or not email or not password:
            return "Please fill in all required fields."

        if password != confirm_password:
            return "Passwords do not match."

        if role not in ["patient", "doctor"]:
            role = "patient"

        # ------------------------------
        # Doctor information
        # ------------------------------

        specialization = request.form.get("specialization", "").strip()
        qualification = request.form.get("qualification", "").strip()
        experience = request.form.get("experience", "").strip()
        hospital = request.form.get("hospital", "").strip()
        phone = request.form.get("phone", "").strip()
        bio = request.form.get("bio", "").strip()

        # ------------------------------
        # Connect to database
        # ------------------------------

        conn = sqlite3.connect("healthcare.db")
        cursor = conn.cursor()

        try:

            # Check whether email already exists
            cursor.execute(
                "SELECT id FROM users WHERE email = ?",
                (email,)
            )

            existing_user = cursor.fetchone()

            if existing_user:
                conn.close()
                return "An account with this email already exists."

            # ------------------------------
            # Create user account
            # ------------------------------

            cursor.execute(
                """
                INSERT INTO users (
                    fullname,
                    email,
                    password,
                    role
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    fullname,
                    email,
                    password,
                    role
                )
            )

            user_id = cursor.lastrowid

            # ------------------------------
            # If doctor, create doctor profile
            # ------------------------------

            if role == "doctor":

                if not specialization:
                    conn.rollback()
                    conn.close()
                    return "Doctor specialization is required."

                if not qualification:
                    conn.rollback()
                    conn.close()
                    return "Doctor qualification is required."

                if not experience:
                    conn.rollback()
                    conn.close()
                    return "Doctor experience is required."

                if not hospital:
                    conn.rollback()
                    conn.close()
                    return "Hospital or clinic name is required."

                # Convert experience to integer
                try:
                    experience_years = int(experience)
                except ValueError:
                    conn.rollback()
                    conn.close()
                    return "Experience must be a number."

                cursor.execute(
                    """
                    INSERT INTO doctors (
                        user_id,
                        specialization,
                        qualification,
                        experience,
                        hospital,
                        phone,
                        bio
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        specialization,
                        qualification,
                        experience_years,
                        hospital,
                        phone,
                        bio
                    )
                )

            # ------------------------------
            # Save everything
            # ------------------------------

            conn.commit()

        except sqlite3.IntegrityError:

            conn.rollback()
            conn.close()

            return "An account with this email already exists."

        finally:

            try:
                conn.close()
            except:
                pass

        # ------------------------------
        # Registration successful
        # ------------------------------

        return redirect(url_for("login"))

    return render_template("register.html")
# ==============================
# Dashboard
# ==============================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    random_tip = health_tips_df.sample(1).iloc[0]

    return render_template(
        "dashboard.html",
        fullname=session["fullname"],
        tip=random_tip["Tip"],
        category=random_tip["Category"]
    )
# ==========================================
# FIND A DOCTOR - PATIENT SIDE
# ==========================================

@app.route("/doctors")
def doctors():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("healthcare.db")
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            doctors.id,
            users.fullname,
            doctors.specialization,
            doctors.qualification,
            doctors.experience,
            doctors.hospital,
            doctors.phone,
            doctors.bio
        FROM doctors
        JOIN users
            ON doctors.user_id = users.id
        ORDER BY users.fullname
    """)

    doctors_list = cursor.fetchall()

    conn.close()

    return render_template(
        "doctors.html",
        doctors=doctors_list,
        fullname=session["fullname"]
    )
# ==========================================
# DOCTOR PROFILE - PATIENT SIDE
# ==========================================

@app.route("/doctor/<int:doctor_id>")
def doctor_profile(doctor_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("healthcare.db")
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            doctors.id,
            users.fullname,
            doctors.specialization,
            doctors.qualification,
            doctors.experience,
            doctors.hospital,
            doctors.phone,
            doctors.bio
        FROM doctors
        JOIN users
            ON doctors.user_id = users.id
        WHERE doctors.id = ?
    """, (doctor_id,))

    doctor = cursor.fetchone()

    conn.close()

    if doctor is None:
        return "Doctor not found.", 404

    return render_template(
        "doctor_profile.html",
        doctor=doctor,
        fullname=session["fullname"]
    )
# ==========================================
# BOOK APPOINTMENT - PATIENT SIDE
# ==========================================


@app.route("/book-appointment/<int:doctor_id>", methods=["GET", "POST"])
def book_appointment(doctor_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "patient":
        abort(403)

    conn = sqlite3.connect("healthcare.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            doctors.id,
            users.fullname,
            doctors.specialization,
            doctors.qualification,
            doctors.experience,
            doctors.hospital
        FROM doctors
        JOIN users ON doctors.user_id = users.id
        WHERE doctors.id = ?
    """, (doctor_id,))

    doctor = cursor.fetchone()

    if doctor is None:
        conn.close()
        return "Doctor not found.", 404

    if request.method == "POST":

        appointment_date = request.form.get(
            "appointment_date", ""
        ).strip()
        appointment_time = request.form.get(
            "appointment_time", ""
        ).strip()
        reason = request.form.get("reason", "").strip()

        try:
            parsed_date = datetime.strptime(
                appointment_date, "%Y-%m-%d"
            ).date()
        except ValueError:
            conn.close()
            return "Invalid appointment date.", 400

        if parsed_date < datetime.now().date():
            conn.close()
            return "Select today or a future date.", 400

        allowed_times = {
            "09:00 AM", "10:00 AM", "11:00 AM",
            "12:00 PM", "02:00 PM", "03:00 PM",
            "04:00 PM", "05:00 PM"
        }

        if appointment_time not in allowed_times:
            conn.close()
            return "Invalid appointment time.", 400

        if not reason or len(reason) > 1000:
            conn.close()
            return "Enter a reason of up to 1000 characters.", 400

        # Check for an occupied appointment slot.
        cursor.execute("""
            SELECT id FROM appointments
            WHERE doctor_id = ?
              AND appointment_date = ?
              AND appointment_time = ?
              AND status IN ('Pending', 'Confirmed')
        """, (doctor_id, appointment_date, appointment_time))

        if cursor.fetchone():
            conn.close()
            return "This time slot is already booked. Select another.", 409

        # Create an appointment request.
        cursor.execute("""
            INSERT INTO appointments (
                patient_id, doctor_id, appointment_date,
                appointment_time, reason, status
            )
            VALUES (?, ?, ?, ?, ?, 'Pending')
        """, (
            session["user_id"], doctor_id, appointment_date,
            appointment_time, reason
        ))
        conn.commit()
        conn.close()
        flash(
            "Appointment request submitted. Your appointment is awaiting doctor approval.",
            "success"
        )
        return redirect(url_for("my_appointments"))

    return render_template(
        "book_appointment.html",
        doctor=doctor,
        fullname=session["fullname"]
    )

# ==========================================
# MY APPOINTMENTS - PATIENT SIDE
# ==========================================

@app.route("/my-appointments")
def my_appointments():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("healthcare.db")
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            appointments.id,
            appointments.appointment_date,
            appointments.appointment_time,
            appointments.reason,
            appointments.status,
            appointments.created_at,

            doctors.specialization,
            doctors.hospital,

            users.fullname AS doctor_name

        FROM appointments

        JOIN doctors
            ON appointments.doctor_id = doctors.id

        JOIN users
            ON doctors.user_id = users.id

        WHERE appointments.patient_id = ?
        AND appointments.status != 'Cancelled'

        ORDER BY
            appointments.appointment_date DESC,
            appointments.appointment_time DESC
    """, (session["user_id"],))

    appointments = cursor.fetchall()

    conn.close()

    return render_template(
        "my_appointments.html",
        appointments=appointments,
        fullname=session["fullname"]
    )
# ==========================================
# CANCEL APPOINTMENT - PATIENT SIDE
# ==========================================

@app.route("/cancel-appointment/<int:appointment_id>", methods=["POST"])
def cancel_appointment(appointment_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("healthcare.db")
    cursor = conn.cursor()

    # Only allow the logged-in patient to cancel
    # their own pending/confirmed appointment
    cursor.execute("""
        UPDATE appointments
        SET status = 'Cancelled'
        WHERE id = ?
        AND patient_id = ?
        AND status IN ('Pending', 'Confirmed')
    """, (
        appointment_id,
        session["user_id"]
    ))

    conn.commit()
    conn.close()

    return redirect(url_for("my_appointments"))
# ==============================
# BMI CALCULATOR
# ==============================
@app.route("/bmi", methods=["GET", "POST"])
def bmi():

    # Check login
    if "user_id" not in session:
        return redirect(url_for("login"))

    bmi_value = None
    category = None
    message = None
    ai_advice = None

    if request.method == "POST":

        try:
            # Get values from form
            weight = float(request.form.get("weight", 0))
            height_cm = float(request.form.get("height", 0))

            # Validate input
            if weight <= 0 or height_cm <= 0:
                message = "Please enter valid weight and height values."

            else:
                # Convert height from cm to meters
                height_m = height_cm / 100

                # Calculate BMI
                bmi_value = round(
                    weight / (height_m * height_m),
                    2
                )

                # Determine BMI category
                if bmi_value < 18.5:
                    category = "Underweight"
                    message = "Your BMI is below the normal range."

                elif bmi_value < 25:
                    category = "Normal Weight"
                    message = "Your BMI is within the normal range."

                elif bmi_value < 30:
                    category = "Overweight"
                    message = "Your BMI is above the normal range."

                else:
                    category = "Obesity"
                    message = "Your BMI is in the obesity range."

                # ==========================================
                # AI BMI RECOMMENDATIONS
                # ==========================================

                prompt = f"""
The user's BMI has ALREADY been calculated.

IMPORTANT USER DATA:
BMI VALUE: {bmi_value}
BMI CATEGORY: {category}
WEIGHT: {weight} kg
HEIGHT: {height_cm} cm

Do NOT ask the user to provide their BMI, height, or weight.
Use the BMI value and category above to generate the recommendations.

Analyze the user's BMI and provide personalized recommendations based on their BMI category.

IMPORTANT RULES:
- Do not give identical recommendations for every BMI category.
- Give advice specifically aimed at helping the user move toward or maintain the normal BMI range of 18.5–24.9.
- Do not diagnose diseases with certainty.
- Do not prescribe medicines.
- Use simple, clear English.
- Give practical and realistic advice.
- Do not mention information that was not provided.
- Do not ask follow-up questions.

CATEGORY-SPECIFIC INSTRUCTIONS:

If the category is UNDERWEIGHT:
Focus on healthy and gradual weight gain.
Include nutritious calorie-dense foods, adequate protein, regular meals, healthy snacks, and strength training.
Explain how the user can gradually move toward the normal BMI range.

If the category is NORMAL WEIGHT:
Focus on maintaining the current healthy weight.
Include a balanced diet, regular exercise, strength training, good sleep, and healthy lifestyle habits.

If the category is OVERWEIGHT:
Focus on gradual and sustainable weight reduction.
Include portion control, healthier food choices, reducing sugary drinks and processed foods, aerobic exercise, and strength training.
Explain how the user can gradually move toward the normal BMI range.

If the category is OBESITY:
Focus on gradual weight management and sustainable lifestyle changes.
Include portion awareness, nutritious foods, reducing highly processed foods and sugary drinks, and starting with suitable low-impact physical activity.
Recommend professional medical guidance when appropriate.

Use EXACTLY this output structure:

# Your BMI

**{bmi_value}**

**{category.upper()}**

Briefly explain what this BMI category means.

## 🥗 Diet

Give specific foods to eat and foods to limit based on this BMI category.

## 🏋️ Exercise and Workouts

Give suitable exercises and workout advice based on this BMI category.

## 😴 Lifestyle

Give practical lifestyle recommendations.

## 🎯 Your Goal

Clearly explain the appropriate goal:
- Underweight: Gradually gain weight toward the normal BMI range.
- Normal Weight: Maintain the current healthy weight.
- Overweight: Gradually lose weight toward the normal BMI range.
- Obesity: Work toward gradual and sustainable weight reduction.

## 👨‍⚕️ When to Get Medical Advice

Explain when professional medical advice may be useful.
"""

                # Call AI
                response = client.chat.completions.create(
                    model="openai/gpt-oss-20b",
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are a helpful healthcare AI assistant. "
                                "Follow the user's requested output structure exactly. "
                                "Use the BMI value and category provided in the prompt. "
                                "Never ask the user to provide BMI, weight, or height again."
                            )
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ]
                )

                # Convert AI Markdown to HTML
                ai_advice = markdown.markdown(
                    response.choices[0].message.content,
                    extensions=["extra"]
                )

        except Exception as e:
            print("BMI AI ERROR:", e)

            ai_advice = """
            <p>
                AI recommendations are currently unavailable.
                Please try again later.
            </p>
            """

    return render_template(
        "bmi.html",
        fullname=session.get("fullname", ""),
        bmi=bmi_value,
        category=category,
        message=message,
        ai_advice=ai_advice
    )
# ==============================
# Analysis
# ==============================

@app.route("/analysis")
def analysis():

    if "user_id" not in session:
        return redirect(url_for("login"))

    symptoms = sorted(mlb.classes_.tolist())

    return render_template(
        "analysis.html",
        symptoms=symptoms,
        fullname=session["fullname"]
    )
@app.route("/predict", methods=["POST"])
def predict():

    if "user_id" not in session:
        return redirect(url_for("login"))

    selected_symptoms = request.form.getlist("symptoms")

    if len(selected_symptoms) == 0:
        return "Please select at least one symptom."

    # ==============================
    # Convert Symptoms
    # ==============================

    input_vector = mlb.transform([selected_symptoms])

    prediction = model.predict(input_vector)[0]

    probabilities = model.predict_proba(input_vector)[0]
    diseases = model.classes_

    results = list(zip(diseases, probabilities))
    results.sort(key=lambda x: x[1], reverse=True)

    top3 = results[:3]

    warning = None

    if len(selected_symptoms) < 3:
        warning = "Prediction is based on a small number of symptoms. It may be less accurate."

    # ==============================
    # Description
    # ==============================

    description = "Description not available."

    row = description_df[
        description_df["Disease"].astype(str).str.strip().str.lower()
        ==
        prediction.strip().lower()
    ]

    if not row.empty:
        description = row.iloc[0]["Description"]

    # ==============================
    # Precautions
    # ==============================

    precautions = []

    row = precaution_df[
        precaution_df["Disease"].astype(str).str.strip().str.lower()
        ==
        prediction.strip().lower()
    ]

    if not row.empty:

        for col in [
            "Precaution_1",
            "Precaution_2",
            "Precaution_3",
            "Precaution_4"
        ]:

            value = row.iloc[0][col]

            if pd.notna(value):
                precautions.append(value)

    # ==============================
    # Medication
    # ==============================

    medication = "No medication available."

    row = medication_df[
        medication_df["Disease"].astype(str).str.strip().str.lower()
        ==
        prediction.strip().lower()
    ]

    if not row.empty:
        medication = row.iloc[0]["Medication"]

    # ==============================
    # Diet
    # ==============================

    diet = "No diet recommendation available."

    row = diet_df[
        diet_df["Disease"].astype(str).str.strip().str.lower()
        ==
        prediction.strip().lower()
    ]

    if not row.empty:
        diet = row.iloc[0]["Diet"]

    # ==============================
    # Workout
    # ==============================

    workout = "No workout recommendation available."

    row = workout_df[
        workout_df["Disease"].astype(str).str.strip().str.lower()
        ==
        prediction.strip().lower()
    ]

    if not row.empty:
        workout = row.iloc[0]["Workout"]

    # ==============================
    # Save Prediction History
    # ==============================

    conn = sqlite3.connect("healthcare.db")
    cursor = conn.cursor()

    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
        INSERT INTO history
        (user_id, disease, symptoms, confidence, prediction_date)
        VALUES (?, ?, ?, ?, ?)
    """, (
        session["user_id"],
        prediction,
        ", ".join(selected_symptoms),
        round(top3[0][1] * 100, 2),
        current_time
    ))

    conn.commit()
    conn.close()

    # ==============================
    # Show Result
    # ==============================

    return render_template(
        "result.html",
        disease=prediction,
        description=description,
        precautions=precautions,
        medication=medication,
        diet=diet,
        workout=workout,
        top3=top3,
        warning=warning,
        symptom_count=len(selected_symptoms)
    )
# ==============================
# History
# ==============================

@app.route("/history")
def history():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("healthcare.db")
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            disease,
            symptoms,
            confidence,
            prediction_date
        FROM history
        WHERE user_id = ?
        ORDER BY prediction_date DESC
    """, (session["user_id"],))

    history_data = cursor.fetchall()

    conn.close()

    return render_template(
        "history.html",
        history=history_data,
        fullname=session["fullname"]
    )


# ==============================
# Health Tips
# ==============================

@app.route("/healthtips")
def healthtips():

    if "user_id" not in session:
        return redirect(url_for("login"))

    tips = health_tips_df.to_dict(orient="records")

    return render_template(
        "health_tips.html",
        tips=tips,
        fullname=session["fullname"]
    )


# ==============================
# Profile
# ==============================

@app.route("/profile")
def profile():

    # Check login
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("healthcare.db")

    # Return database rows like dictionaries
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    # ==========================================
    # GET USER INFORMATION
    # ==========================================

    cursor.execute("""
        SELECT
            id,
            fullname,
            email,
            role
        FROM users
        WHERE id = ?
    """, (session["user_id"],))

    user = cursor.fetchone()

    # ==========================================
    # GET PATIENT PROFILE
    # ==========================================

    cursor.execute("""
        SELECT
            phone,
            date_of_birth,
            gender,
            address,
            blood_group,
            allergies,
            emergency_contact
        FROM patient_profiles
        WHERE user_id = ?
    """, (session["user_id"],))

    patient_profile = cursor.fetchone()

    # ==========================================
    # CREATE EMPTY PROFILE IF NOT EXISTS
    # ==========================================

    if patient_profile is None:

        cursor.execute("""
            INSERT INTO patient_profiles (user_id)
            VALUES (?)
        """, (session["user_id"],))

        conn.commit()

        cursor.execute("""
            SELECT
                phone,
                date_of_birth,
                gender,
                address,
                blood_group,
                allergies,
                emergency_contact
            FROM patient_profiles
            WHERE user_id = ?
        """, (session["user_id"],))

        patient_profile = cursor.fetchone()

    # ==========================================
    # COUNT PREDICTIONS
    # ==========================================

    cursor.execute("""
        SELECT COUNT(*)
        FROM history
        WHERE user_id = ?
    """, (session["user_id"],))

    prediction_count = cursor.fetchone()[0]

    # ==========================================
    # COUNT LAB REPORTS
    # ==========================================

    cursor.execute("""
        SELECT COUNT(*)
        FROM lab_report_history
        WHERE user_id = ?
    """, (session["user_id"],))

    lab_report_count = cursor.fetchone()[0]

    # ==========================================
    # COUNT APPOINTMENTS
    # ==========================================

    cursor.execute("""
        SELECT COUNT(*)
        FROM appointments
        WHERE patient_id = ?
    """, (session["user_id"],))

    appointment_count = cursor.fetchone()[0]

    # ==========================================
    # CLOSE DATABASE
    # ==========================================

    conn.close()

    # ==========================================
    # SEND DATA TO PROFILE PAGE
    # ==========================================

    return render_template(
        "profile.html",

        user=user,

        patient_profile=patient_profile,

        prediction_count=prediction_count,

        lab_report_count=lab_report_count,

        appointment_count=appointment_count
    )

# ==============================
# AI HEALTH ASSISTANT PAGE
# ==============================

@app.route("/chatbot")
def chatbot():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "chatbot.html",
        fullname=session["fullname"]
    )


# ==============================
# TEST AVAILABLE AI MODELS
# Optional - keep for testing
# ==============================

@app.route("/test_models")
def test_models():

    if "user_id" not in session:
        return redirect(url_for("login"))

    try:

        models = client.models.list()

        output = ""

        for model in models:
            output += model.name + "<br>"

        return output

    except Exception as e:
        return str(e)


# ==============================
# ASK AI
# ==============================

@app.route("/ask_ai", methods=["POST"])
def ask_ai():

    # ==============================
    # CHECK LOGIN
    # ==============================

    if "user_id" not in session:

        return jsonify({
            "error": "Please login first"
        }), 401


    user_id = session["user_id"]


    # ==============================
    # GET QUESTION
    # ==============================

    question = request.form.get(
        "question",
        ""
    ).strip()


    if not question:

        return jsonify({
            "error": "Please enter a question"
        }), 400


    # ==============================
    # GET CONVERSATION ID
    # ==============================

    conversation_id = request.form.get(
        "conversation_id",
        ""
    ).strip()


    # ==============================
    # DATABASE CONNECTION
    # ==============================

    conn = sqlite3.connect(
        "healthcare.db"
    )

    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()


    try:

        # =====================================
        # CREATE NEW CONVERSATION
        # =====================================

        if not conversation_id:

            # Use first question as title
            title = question[:40]

            if len(question) > 40:
                title += "..."


            cursor.execute("""
                INSERT INTO conversations
                (
                    user_id,
                    title
                )
                VALUES (?, ?)
            """, (
                user_id,
                title
            ))


            conversation_id = cursor.lastrowid


        # =====================================
        # USE EXISTING CONVERSATION
        # =====================================

        else:

            try:

                conversation_id = int(
                    conversation_id
                )

            except ValueError:

                return jsonify({
                    "error": "Invalid conversation"
                }), 400


            # Security check
            # Make sure conversation belongs
            # to the currently logged-in user

            cursor.execute("""
                SELECT id
                FROM conversations
                WHERE id = ?
                AND user_id = ?
            """, (
                conversation_id,
                user_id
            ))


            conversation = cursor.fetchone()


            if not conversation:

                return jsonify({
                    "error": "Conversation not found"
                }), 404


        # =====================================
        # SAVE USER MESSAGE
        # =====================================

        cursor.execute("""
            INSERT INTO messages
            (
                conversation_id,
                role,
                content
            )
            VALUES (?, ?, ?)
        """, (
            conversation_id,
            "user",
            question
        ))


        conn.commit()


        # =====================================
        # GET CONVERSATION HISTORY
        # =====================================

        cursor.execute("""
            SELECT
                role,
                content
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
        """, (
            conversation_id,
        ))


        previous_messages = cursor.fetchall()


        # =====================================
        # AI SYSTEM PROMPT
        # =====================================

        system_prompt = """
You are an AI Healthcare Assistant for a professional healthcare platform.

Follow these rules carefully:

- Answer ONLY healthcare and health-related questions.
- Use simple, clear, easy-to-understand English.
- Do not diagnose diseases with certainty.
- Do not claim to replace a doctor or medical professional.
- Do not prescribe prescription medication.
- For simple questions, give 3 to 5 useful points.
- For detailed questions, give a well-structured answer with approximately 6 to 10 useful points.
- Never write one large, difficult paragraph.
- Use short headings and bullet points when appropriate.
- Use Markdown formatting.
- Use **bold text** only for important information.
- Give practical and safe general guidance.
- If symptoms may be serious, severe, sudden, or life-threatening, clearly advise the user to seek urgent medical attention.
- If the question is not healthcare-related, politely explain that you can only help with healthcare-related questions.
- Keep responses professional, clean, concise, and easy to read.
"""


        # =====================================
        # PREPARE MESSAGES FOR AI
        # =====================================

        messages_for_ai = [

            {
                "role": "system",
                "content": system_prompt
            }

        ]


        # Add complete conversation history

        for message in previous_messages:

            role = message["role"]


            # Convert database role if needed

            if role == "ai":
                role = "assistant"


            # Only allow valid API roles

            if role not in [
                "user",
                "assistant"
            ]:
                continue


            messages_for_ai.append({

                "role": role,

                "content": message["content"]

            })


        # =====================================
        # CALL AI MODEL
        # =====================================

        response = client.chat.completions.create(

            model="openai/gpt-oss-20b",

            messages=messages_for_ai

        )


        # =====================================
        # GET AI RESPONSE
        # =====================================

        ai_response = (
            response
            .choices[0]
            .message
            .content
        )


        if not ai_response:

            raise Exception(
                "AI returned an empty response"
            )


        # =====================================
        # SAVE AI RESPONSE
        # =====================================

        cursor.execute("""
            INSERT INTO messages
            (
                conversation_id,
                role,
                content
            )
            VALUES (?, ?, ?)
        """, (
            conversation_id,
            "assistant",
            ai_response
        ))


        conn.commit()


        # =====================================
        # CONVERT MARKDOWN TO HTML
        # =====================================

        answer = markdown.markdown(

            ai_response,

            extensions=[
                "extra",
                "nl2br"
            ]

        )


        # =====================================
        # RETURN RESPONSE
        # =====================================

        return jsonify({

            "conversation_id": conversation_id,

            "answer": answer

        })


    except Exception as e:

        conn.rollback()

        print(
            "AI Error:",
            str(e)
        )


        return jsonify({

            "error":
            "Unable to get an AI response. Please try again."

        }), 500


    finally:

        conn.close()



# ==============================
# GET RECENT CONVERSATIONS
# ==============================

@app.route("/get_conversations")
def get_conversations():

    # ==============================
    # CHECK LOGIN
    # ==============================

    if "user_id" not in session:

        return jsonify({
            "error": "Please login first"
        }), 401


    user_id = session["user_id"]


    # ==============================
    # DATABASE CONNECTION
    # ==============================

    conn = sqlite3.connect(
        "healthcare.db"
    )

    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()


    try:

        # Get all conversations
        # belonging to current user

        cursor.execute("""
            SELECT
                id,
                title,
                created_at
            FROM conversations
            WHERE user_id = ?
            ORDER BY id DESC
        """, (
            user_id,
        ))


        conversations = cursor.fetchall()


        conversation_list = []


        for conversation in conversations:

            conversation_list.append({

                "id":
                conversation["id"],

                "title":
                conversation["title"],

                "created_at":
                conversation["created_at"]

            })


        return jsonify({

            "conversations":
            conversation_list

        })


    except Exception as e:

        print(
            "Conversation List Error:",
            str(e)
        )


        return jsonify({

            "error":
            "Unable to load conversations."

        }), 500


    finally:

        conn.close()



# ==============================
# GET ONE CONVERSATION
# ==============================

@app.route(
    "/get_conversation/<int:conversation_id>"
)
def get_conversation(conversation_id):


    # ==============================
    # CHECK LOGIN
    # ==============================

    if "user_id" not in session:

        return jsonify({
            "error": "Please login first"
        }), 401


    user_id = session["user_id"]


    # ==============================
    # DATABASE CONNECTION
    # ==============================

    conn = sqlite3.connect(
        "healthcare.db"
    )

    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()


    try:

        # =====================================
        # VERIFY CONVERSATION OWNERSHIP
        # =====================================

        cursor.execute("""
            SELECT
                id,
                title
            FROM conversations
            WHERE id = ?
            AND user_id = ?
        """, (
            conversation_id,
            user_id
        ))


        conversation = cursor.fetchone()


        if not conversation:

            return jsonify({

                "error":
                "Conversation not found"

            }), 404


        # =====================================
        # GET ALL MESSAGES
        # =====================================

        cursor.execute("""
            SELECT
                id,
                role,
                content,
                created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
        """, (
            conversation_id,
        ))


        messages = cursor.fetchall()


        message_list = []


        for message in messages:

            message_list.append({

                "id":
                message["id"],

                "role":
                message["role"],

                "content":
                message["content"],

                "created_at":
                message["created_at"]

            })


        # =====================================
        # RETURN CONVERSATION
        # =====================================

        return jsonify({

            "conversation_id":
            conversation["id"],

            "title":
            conversation["title"],

            "messages":
            message_list

        })


    except Exception as e:

        print(
            "Conversation Error:",
            str(e)
        )


        return jsonify({

            "error":
            "Unable to load conversation."

        }), 500


    finally:

        conn.close()
    # ==============================
# Chat History
# ==============================

@app.route("/chat_history")
def chat_history():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("healthcare.db")
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT question, answer, chat_date
        FROM chat_history
        WHERE user_id = ?
        ORDER BY chat_date DESC
    """, (session["user_id"],))

    chats = cursor.fetchall()

    conn.close()

    return render_template(
        "chat_history.html",
        chats=chats,
        fullname=session["fullname"]
    )
# ==============================
# Lab Report Analyzer Page
# ==============================

@app.route("/report_analyzer")
def report_analyzer():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "report_analyzer.html",
        fullname=session["fullname"]
    )


# ==============================
# REPORT HISTORY
# ==============================

@app.route("/report-history")
def report_history():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    conn = sqlite3.connect("healthcare.db")
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            report_name,
            analysis,
            report_date
        FROM lab_reports
        WHERE user_id = ?
        ORDER BY id DESC
    """, (user_id,))

    reports = cursor.fetchall()

    conn.close()

    print("REPORT HISTORY COUNT:", len(reports))

    return render_template(
        "report_history.html",
        fullname=session["fullname"],
        reports=reports
    )
# ==============================
# Analyze Report
# ==============================

@app.route("/analyze_report", methods=["POST"])
def analyze_report():

    # Check if user is logged in
    if "user_id" not in session:
        return redirect(url_for("login"))

    # Get logged-in user ID
    user_id = session["user_id"]

    # Check if a file was uploaded
    if "report" not in request.files:
        return "No file uploaded."

    file = request.files["report"]

    # Check if user selected a file
    if file.filename == "":
        return "Please select a PDF file."

    # Store original report filename
    report_name = file.filename

    # Save uploaded PDF
    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        report_name
    )

    file.save(filepath)

    # ==============================
    # READ PDF
    # ==============================

    extracted_text = ""

    with pdfplumber.open(filepath) as pdf:

        for page in pdf.pages:

            text = page.extract_text()

            if text:
                extracted_text += text + "\n"


    # ==============================
    # AI PROMPT
    # ==============================

    prompt = f"""
Analyze ONLY the currently uploaded medical laboratory report provided below.

CRITICAL ACCURACY RULES:
- Use ONLY the test names, values, reference ranges, flags, and findings present in the REPORT below.
- Do NOT use information, values, or findings from any previous report.
- Do NOT invent, guess, estimate, or assume missing results.
- Do NOT change any reported value.
- Do NOT say a result is HIGH, LOW, NORMAL, or ABNORMAL unless the REPORT itself provides a flag or reference range that supports that conclusion.
- If a result is unclear or incomplete, say: "This result cannot be confirmed clearly from the uploaded report."
- Analyze the currently uploaded report only.

GENERAL RULES:
- Do NOT use Markdown tables or pipe characters.
- Focus mainly on HIGH, LOW, ABNORMAL, POSITIVE, BORDERLINE, or important imaging findings.
- Do not explain every normal result individually.
- Do not diagnose with certainty.
- Do not prescribe medicines.
- Keep the explanation concise and easy to understand.
- Do not repeat the same advice for multiple related results.

GROUP RELATED FINDINGS WHEN APPROPRIATE:
- Group blood sugar findings together.
- Group cholesterol and lipid findings together.
- Group kidney-related findings together.
- Group related blood count findings together.
- Group related liver findings together.
- Group related imaging findings together when appropriate.

For each important health area, use this format:

## [HEALTH AREA] — NEEDS ATTENTION

**Your Results:**
List ONLY the exact abnormal results from the REPORT, including their exact values and status.

**What does it mean?**
Give a short and simple explanation based on those reported results.

**Possible reasons:**
Give 2 to 4 possible reasons. Make clear that these are possible causes, not a confirmed diagnosis.

**What to do:**
Give 3 to 5 practical and generally safe actions, including relevant diet or lifestyle advice when appropriate.

**Doctor follow-up:**
Briefly explain whether repeat testing, routine medical review, or earlier medical attention may be appropriate.

Do not create a section for a normal result unless it is important for understanding an abnormal finding.

After all important findings, include exactly:

# Main Health Priorities
List the 3 to 5 most important findings from the uploaded report only.

# Reassuring Results
Briefly mention 2 to 4 important results that are clearly marked NORMAL or within the stated reference range in the uploaded report.

REPORT:
{extracted_text}
"""


    try:

        # ==============================
        # GET AI ANALYSIS
        # ==============================

        response = report_client.chat.completions.create(

            model="openai/gpt-oss-20b",

            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful medical AI."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )


        # Get AI response as Markdown text
        analysis_text = response.choices[0].message.content


        # ==============================
        # SAVE REPORT TO DATABASE
        # ==============================

        conn = sqlite3.connect("healthcare.db")

        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO lab_reports (
                user_id,
                report_name,
                analysis
            )
            VALUES (?, ?, ?)
        """, (
            user_id,
            report_name,
            analysis_text
        ))

        conn.commit()

        conn.close()


        # ==============================
        # CONVERT MARKDOWN TO HTML
        # ==============================

        analysis = markdown.markdown(
            analysis_text,
            extensions=["extra"]
        )


        # ==============================
        # SHOW ANALYSIS PAGE
        # ==============================

        return render_template(
            "report_analyzer.html",
            analysis=analysis,
            fullname=session["fullname"]
        )


    except Exception as e:

        return f"Error: {e}"
    # ==============================
# Edit Profile
# ==============================
@app.route("/edit-profile", methods=["GET", "POST"])
def edit_profile():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("healthcare.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    user_id = session["user_id"]

    # ==========================================
    # GET USER INFORMATION
    # ==========================================

    cursor.execute("""
        SELECT
            id,
            fullname,
            email,
            role
        FROM users
        WHERE id = ?
    """, (user_id,))

    user = cursor.fetchone()

    if not user:
        conn.close()
        session.clear()
        return redirect(url_for("login"))

    # ==========================================
    # GET PATIENT PROFILE
    # ==========================================

    cursor.execute("""
        SELECT
            phone,
            date_of_birth,
            gender,
            address,
            blood_group,
            emergency_contact
        FROM patient_profiles
        WHERE user_id = ?
    """, (user_id,))

    patient_profile = cursor.fetchone()

    # ==========================================
    # CREATE PROFILE IF IT DOES NOT EXIST
    # ==========================================

    if patient_profile is None:

        cursor.execute("""
            INSERT INTO patient_profiles (
                user_id,
                phone,
                date_of_birth,
                gender,
                address,
                blood_group,
                emergency_contact
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            "",
            "",
            "",
            "",
            "",
            ""
        ))

        conn.commit()

        cursor.execute("""
            SELECT
                phone,
                date_of_birth,
                gender,
                address,
                blood_group,
                emergency_contact
            FROM patient_profiles
            WHERE user_id = ?
        """, (user_id,))

        patient_profile = cursor.fetchone()

    # ==========================================
    # SAVE PROFILE
    # ==========================================

    if request.method == "POST":

        phone = request.form.get("phone", "").strip()

        date_of_birth = request.form.get(
            "date_of_birth", ""
        ).strip()

        gender = request.form.get(
            "gender", ""
        ).strip()

        address = request.form.get(
            "address", ""
        ).strip()

        blood_group = request.form.get(
            "blood_group", ""
        ).strip()

        emergency_contact = request.form.get(
            "emergency_contact", ""
        ).strip()

        # ======================================
        # UPDATE PATIENT PROFILE
        # ======================================

        cursor.execute("""
            UPDATE patient_profiles
            SET
                phone = ?,
                date_of_birth = ?,
                gender = ?,
                address = ?,
                blood_group = ?,
                emergency_contact = ?
            WHERE user_id = ?
        """, (
            phone,
            date_of_birth,
            gender,
            address,
            blood_group,
            emergency_contact,
            user_id
        ))

        conn.commit()

        conn.close()

        return redirect(url_for("profile"))

    # ==========================================
    # CLOSE DATABASE
    # ==========================================

    conn.close()

    # ==========================================
    # SHOW EDIT PROFILE PAGE
    # ==========================================

    return render_template(
        "edit_profile.html",
        user=user,
        patient_profile=patient_profile
    )
# ==============================
# Logout
# ==============================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))

# ==============================
# DELETE CHAT CONVERSATION
# ==============================

@app.route("/delete_conversation/<int:conversation_id>", methods=["DELETE"])
def delete_conversation(conversation_id):

    # Check login
    if "user_id" not in session:
        return jsonify({
            "error": "Please login first"
        }), 401


    user_id = session["user_id"]

    conn = sqlite3.connect("healthcare.db")

    cursor = conn.cursor()


    try:

        # =====================================
        # SECURITY CHECK
        # Make sure the conversation belongs
        # to the currently logged-in user
        # =====================================

        cursor.execute("""
            SELECT id
            FROM conversations
            WHERE id = ?
            AND user_id = ?
        """, (
            conversation_id,
            user_id
        ))

        conversation = cursor.fetchone()


        if not conversation:

            return jsonify({
                "error": "Conversation not found"
            }), 404


        # =====================================
        # DELETE ALL MESSAGES FIRST
        # =====================================

        cursor.execute("""
            DELETE FROM messages
            WHERE conversation_id = ?
        """, (
            conversation_id,
        ))


        # =====================================
        # DELETE CONVERSATION
        # =====================================

        cursor.execute("""
            DELETE FROM conversations
            WHERE id = ?
            AND user_id = ?
        """, (
            conversation_id,
            user_id
        ))


        conn.commit()


        return jsonify({
            "success": True,
            "message": "Chat deleted successfully"
        })


    except Exception as e:

        conn.rollback()

        print("Delete Chat Error:", str(e))

        return jsonify({
            "error": str(e)
        }), 500


    finally:

        conn.close()
# ==============================
# Run Application
# ==============================

if __name__ == "__main__":
    app.run(debug=True)