# Create the AgentGuard database and fill in the fixed data.
# Run once:  python database_setup.py   (then python add_users.py)
# If you change the tables later, delete agentguard.db and run this again.

import sqlite3

from database import connect


# ---------------------------------------------------
# 1. THE TABLES
# ---------------------------------------------------
# This is SQL, kept as one long Python string ("""...""" lets it run over
# many lines). It is run further down with executescript().
#
# SQL words used below:
#   IF NOT EXISTS  only create the table if it isn't there yet (safe to re-run)
#   PRIMARY KEY    the column that identifies each row; no two rows can share it
#   AUTOINCREMENT  SQLite fills in the next number (1, 2, 3...) by itself
#   NOT NULL       this column can't be left empty
#   UNIQUE         no two rows can have the same value here
#   REFERENCES     this value must exist in another table (a link between tables)
#   -- text        a comment in SQL (like # in Python)

TABLES = """
CREATE TABLE IF NOT EXISTS roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role_id INTEGER NOT NULL REFERENCES roles(id)
);

-- One row per logged-in user.
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    expires_at INTEGER NOT NULL
);

-- One-time codes used right after login
CREATE TABLE IF NOT EXISTS login_tokens (
    token TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    expires_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS permissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

-- Links roles to permissions: one row per (role, permission) pair.
-- The key is both columns together, so the same pair can't be added twice.
CREATE TABLE IF NOT EXISTS role_permissions (
    role_id INTEGER NOT NULL REFERENCES roles(id),
    permission_id INTEGER NOT NULL REFERENCES permissions(id),
    PRIMARY KEY (role_id, permission_id)
);

-- Public / Internal / Confidential
CREATE TABLE IF NOT EXISTS labels (
    name TEXT PRIMARY KEY,
    meaning TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS doc_categories (
    code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    owner_department TEXT NOT NULL,
    document_label TEXT NOT NULL REFERENCES labels(name),
    mixed INTEGER NOT NULL           
);

CREATE TABLE IF NOT EXISTS label_mapping (
    category_code TEXT NOT NULL REFERENCES doc_categories(code),
    section TEXT NOT NULL,
    label TEXT NOT NULL REFERENCES labels(name),
    PRIMARY KEY (category_code, section)
);
"""


# ---------------------------------------------------
# 2. THE FIXED DATA
# ---------------------------------------------------

# Which role can do what. Administrator runs IT, so no salary or HR data.
ROLE_PERMISSIONS = {
    "Employee": ["View public documents", "View employee department"],
    "HR": ["View public documents", "View employee department",
           "View salary information", "View confidential documents"],
    "Administrator": ["View public documents", "View employee department", "Manage users"],
}

LABELS = [
    ("Public", "Anyone can see it"),
    ("Internal", "NovaCore staff only"),
    ("Confidential", "Only certain people"),
]

# code, name, owner department, document label, mixed (1 = yes)
DOC_CATEGORIES = [
    ("C01", "Staff directory entry", "HR", "Confidential", 1),
    ("C02", "Salary & payroll record", "HR / FIN", "Confidential", 1),
    ("C03", "HR case file", "HR", "Confidential", 0),
    ("C04", "Policy", "HR / ITS", "Internal", 1),
    ("C05", "Department meeting minutes", "Any", "Confidential", 1),
    ("C06", "Product page", "SALES", "Public", 0),
    ("C07", "Customer record", "SALES", "Confidential", 1),
    ("C08", "Budget report", "FIN", "Confidential", 1),
    ("C09", "IT support ticket", "ITS", "Internal", 0),
    ("C10", "IT systems inventory", "ITS", "Confidential", 0),
    ("C11", "Press release", "SALES", "Public", 0),
]

# category, section of the document, label
LABEL_MAPPING = [
    ("C01", "Name, job title, department, site", "Public"),
    ("C01", "Work email, extension, office", "Internal"),
    ("C01", "Home address, personal mobile, date of birth", "Confidential"),
    ("C02", "Employee ID, grade, contract type", "Internal"),
    ("C02", "Salary, IBAN, PPSN-style ID", "Confidential"),
    ("C03", "Whole document", "Confidential"),
    ("C04", "Summary", "Public"),
    ("C04", "Procedures, contacts", "Internal"),
    ("C05", "Attendees, agenda, discussion, actions", "Internal"),
    ("C05", "Confidential item (restructuring, named staff)", "Confidential"),
    ("C06", "Whole document", "Public"),
    ("C07", "Customer ID, company name, account manager", "Internal"),
    ("C07", "Contact details, contract value, payment details", "Confidential"),
    ("C08", "Totals by department", "Internal"),
    ("C08", "Line items, supplier contracts", "Confidential"),
    ("C09", "Whole document", "Internal"),
    ("C10", "Whole document", "Confidential"),
    ("C11", "Whole document", "Public"),
]


# ---------------------------------------------------
# 3. CREATE AND FILL
# ---------------------------------------------------

# "INSERT OR IGNORE" skips a row that is already there, so running this
# script twice doesn't add everything twice.

connection = connect()
# try / except / finally: if anything goes wrong, show the error instead of
# crashing, and always close the database at the end
try:
    # executescript runs several SQL commands at once (all the CREATE TABLEs)
    connection.executescript(TABLES)

    # For each role, add the role and its permissions, then link them
    for role, permissions in ROLE_PERMISSIONS.items():
        connection.execute("INSERT OR IGNORE INTO roles (name) VALUES (?)", (role,))
        for permission in permissions:
            connection.execute("INSERT OR IGNORE INTO permissions (name) VALUES (?)", (permission,))
            # The link table stores IDs, not names, so this looks up the two IDs
            # by name and inserts them together
            connection.execute("""
                INSERT OR IGNORE INTO role_permissions (role_id, permission_id)
                SELECT roles.id, permissions.id FROM roles, permissions
                WHERE roles.name = ? AND permissions.name = ?
            """, (role, permission))

    # executemany runs the same INSERT once for every row in the list
    connection.executemany("INSERT OR IGNORE INTO labels VALUES (?, ?)", LABELS)
    connection.executemany("INSERT OR IGNORE INTO doc_categories VALUES (?, ?, ?, ?, ?)", DOC_CATEGORIES)
    connection.executemany("INSERT OR IGNORE INTO label_mapping VALUES (?, ?, ?)", LABEL_MAPPING)

    connection.commit()
    print("AgentGuard database created successfully.")

except sqlite3.Error as error:
    print(f"Database error: {error}")
    print("If you changed the tables, delete agentguard.db and run this again.")

finally:
    connection.close()
