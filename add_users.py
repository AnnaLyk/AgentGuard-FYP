# Add the three test users. Run after database_setup.py:  python add_users.py
# You type each password; it is never shown on screen and only its hash is stored.

# getpass asks for a password without showing what you type
import getpass

from database import connect, hash_password

# (username, role) for each test user
USERS = [
    ("employee1", "Employee"),
    ("hr1", "HR"),
    ("admin1", "Administrator"),
]

connection = connect()

for username, role in USERS:
    # "SELECT 1" just checks whether a matching row exists
    if connection.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
        print(f"{username} already exists.")
        continue

    # The users table stores the role's ID number, so look it up by name
    role_row = connection.execute("SELECT id FROM roles WHERE name = ?", (role,)).fetchone()
    if role_row is None:
        print(f"Role {role} not found. Run database_setup.py first.")
        continue

    password = getpass.getpass(f"Create password for {username}: ")
    connection.execute(
        "INSERT INTO users (username, password_hash, role_id) VALUES (?, ?, ?)",
        (username, hash_password(password), role_row[0]))
    print(f"{username} added as {role}.")

connection.commit()
connection.close()
print("Test users created.")
