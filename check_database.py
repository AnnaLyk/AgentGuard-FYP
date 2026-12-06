# Print what is in the database, to check it:  python check_database.py
# Session IDs are NOT printed: anyone who sees one could log in as that user.

from database import connect

connection = connect()


def show(title, sql):
    """Run a SELECT and print each row, with ' | ' between the columns."""
    print(f"\n{title}:")
    rows = connection.execute(sql).fetchall()
    for row in rows:
        print("  " + " | ".join(str(value) for value in row))
    if not rows:
        print("  (none)")


show("Roles and permissions", """
    SELECT roles.name, permissions.name FROM role_permissions
    JOIN roles ON role_permissions.role_id = roles.id
    JOIN permissions ON role_permissions.permission_id = permissions.id
    ORDER BY roles.id, permissions.id""")

show("Users", """
    SELECT users.username, roles.name FROM users
    JOIN roles ON users.role_id = roles.id ORDER BY users.id""")

# datetime(..., 'unixepoch', 'localtime') turns the stored seconds into a readable date and time
show("Active sessions (user | expires)", """
    SELECT users.username, datetime(sessions.expires_at, 'unixepoch', 'localtime')
    FROM sessions JOIN users ON sessions.user_id = users.id""")

show("Labels", "SELECT name, meaning FROM labels")

show("Document categories (code | name | owner | label | mixed)", "SELECT * FROM doc_categories")

show("Label mapping (category | section | label)", "SELECT * FROM label_mapping")

connection.close()
