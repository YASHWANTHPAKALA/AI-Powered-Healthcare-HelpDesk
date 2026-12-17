import sqlite3

# Connect to database
conn = sqlite3.connect("healthcare.db")
cursor = conn.cursor()


# ==========================================
# DOCTOR 1
# ==========================================

cursor.execute("""
INSERT INTO users (fullname, email, password, role)
VALUES (?, ?, ?, ?)
""", (
    "Dr. Anjali Sharma",
    "anjali.doctor@gmail.com",
    "doctor123",
    "doctor"
))

doctor1_id = cursor.lastrowid

cursor.execute("""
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
""", (
    doctor1_id,
    "General Physician",
    "MBBS, MD",
    8,
    "City Care Hospital",
    "9876543210",
    "Experienced general physician providing comprehensive consultations and preventive healthcare."
))


# ==========================================
# DOCTOR 2
# ==========================================

cursor.execute("""
INSERT INTO users (fullname, email, password, role)
VALUES (?, ?, ?, ?)
""", (
    "Dr. Rahul Patel",
    "rahul.doctor@gmail.com",
    "doctor123",
    "doctor"
))

doctor2_id = cursor.lastrowid

cursor.execute("""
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
""", (
    doctor2_id,
    "Cardiologist",
    "MBBS, MD, DM",
    12,
    "Heart Care Hospital",
    "9876543211",
    "Cardiologist specializing in heart health, preventive care, and cardiovascular consultations."
))


# ==========================================
# DOCTOR 3
# ==========================================

cursor.execute("""
INSERT INTO users (fullname, email, password, role)
VALUES (?, ?, ?, ?)
""", (
    "Dr. Meera Shah",
    "meera.doctor@gmail.com",
    "doctor123",
    "doctor"
))

doctor3_id = cursor.lastrowid

cursor.execute("""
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
""", (
    doctor3_id,
    "Dermatologist",
    "MBBS, MD",
    7,
    "Skin Care Clinic",
    "9876543212",
    "Dermatologist providing consultations for common skin and hair-related concerns."
))


# ==========================================
# DOCTOR 4
# ==========================================

cursor.execute("""
INSERT INTO users (fullname, email, password, role)
VALUES (?, ?, ?, ?)
""", (
    "Dr. Vikram Joshi",
    "vikram.doctor@gmail.com",
    "doctor123",
    "doctor"
))

doctor4_id = cursor.lastrowid

cursor.execute("""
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
""", (
    doctor4_id,
    "Neurologist",
    "MBBS, MD, DM",
    10,
    "Neuro Health Center",
    "9876543213",
    "Neurologist focused on neurological consultations and patient care."
))


# ==========================================
# SAVE
# ==========================================

conn.commit()
conn.close()


print("===================================")
print("Doctors created successfully!")
print("===================================")
print("4 sample doctors added.")