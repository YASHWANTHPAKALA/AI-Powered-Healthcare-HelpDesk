
import sqlite3


# ==========================================
# CONNECT TO DATABASE
# ==========================================

conn = sqlite3.connect("healthcare.db")
cursor = conn.cursor()


# ==========================================
# USERS TABLE
# ==========================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fullname TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL
)
""")


# ==========================================
# ADD ROLE COLUMN IF IT DOES NOT EXIST
# ==========================================

cursor.execute("PRAGMA table_info(users)")
user_columns = [column[1] for column in cursor.fetchall()]

if "role" not in user_columns:
    cursor.execute("""
        ALTER TABLE users
        ADD COLUMN role TEXT DEFAULT 'patient'
    """)


# ==========================================
# PATIENT PROFILES TABLE
# ==========================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS patient_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    phone TEXT,
    date_of_birth TEXT,
    gender TEXT,
    address TEXT,
    blood_group TEXT,
    allergies TEXT,
    emergency_contact TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")


# ==========================================
# CREATE PROFILE FOR EXISTING USERS
# ==========================================

cursor.execute("SELECT id FROM users")
existing_users = cursor.fetchall()

for user in existing_users:
    cursor.execute("""
        INSERT OR IGNORE INTO patient_profiles (user_id)
        VALUES (?)
    """, (user[0],))


# ==========================================
# DISEASE PREDICTION HISTORY
# ==========================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    disease TEXT NOT NULL,
    symptoms TEXT NOT NULL,
    confidence REAL NOT NULL,
    prediction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")


# ==========================================
# CHAT HISTORY
# ==========================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS chat_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    chat_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")


# ==========================================
# CONVERSATIONS
# ==========================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT DEFAULT 'New Chat',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")


# ==========================================
# MESSAGES
# ==========================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
)
""")


# ==========================================
# LAB REPORT HISTORY
# ==========================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS lab_report_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    filename TEXT NOT NULL,
    analysis TEXT NOT NULL,
    analyzed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")


# ==========================================
# DOCTORS TABLE
# ==========================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    specialization TEXT NOT NULL,
    qualification TEXT,
    experience INTEGER,
    hospital TEXT,
    phone TEXT,
    bio TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")


# ==========================================
# APPOINTMENTS TABLE
# ==========================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    doctor_id INTEGER NOT NULL,
    appointment_date TEXT NOT NULL,
    appointment_time TEXT NOT NULL,
    reason TEXT,
    status TEXT DEFAULT 'Pending',
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES users(id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(id)
)
""")


# ==========================================
# HELPER: ADD COLUMN IF MISSING
# ==========================================

def add_column_if_missing(cursor, table, column, definition):
    cursor.execute(f"PRAGMA table_info({table})")
    existing_columns = {
        row[1] for row in cursor.fetchall()
    }

    if column not in existing_columns:
        cursor.execute(
            f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
        )


# ==========================================
# SAVE ALL CHANGES
# ==========================================

conn.commit()


# ==========================================
# CLOSE DATABASE
# ==========================================

conn.close()


# ==========================================
# SUCCESS MESSAGE
# ==========================================

print("==========================================")
print("Database setup completed successfully!")
print("==========================================")
print("Users table ready")
print("User roles ready")
print("Patient profiles ready")
print("Existing user profiles checked")
print("Prediction history ready")
print("Chat history ready")
print("Conversations ready")
print("Messages ready")
print("Lab report history ready")
print("Doctors table ready")
print("Appointments ready")
print("==========================================")
