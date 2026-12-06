# AgentGuard-FYP

Final Year Cybersecurity Project – **AgentGuard: A Security Gateway for Enterprise AI Agents**

AgentGuard sits between an AI agent and a company's tools and data, and checks whether the
logged-in user is allowed to do what the agent is trying to do. This repo holds the test
environment for a fictional software company, **NovaCore**.

## Files

| File | What it does |
|---|---|
| `settings.py` | All settings in one place (database file, session length, model, addresses) |
| `database.py` | Everything that talks to the database: passwords, logins, sessions |
| `database_setup.py` | Creates the database: roles, permissions, sessions, labels, document categories, label mapping |
| `add_users.py` | Adds the test users `employee1`, `hr1` and `admin1` |
| `check_database.py` | Prints what is in the database |
| `main.py` | FastAPI: login cookie, and `/ask` (sends a logged-in user's question to Llama 3.2) |
| `login.py` | Streamlit: login page and dashboard (role, permissions, AI model, ask the AI) |

## Setup

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
ollama pull llama3.2
python database_setup.py
python add_users.py
```

## Run

Two terminals, both with the `.venv` switched on:

```
uvicorn main:app --reload
streamlit run login.py
```

Then open http://localhost:8501.

## Security features

- Passwords are salted and hashed (PBKDF2, 200,000 rounds).
- The session cookie is HttpOnly and SameSite=Lax.
- One session per user: logging in again ends the old session.
- Sessions expire on the server after 60 minutes.
- The session ID never appears in a web address; a one-time token (30 seconds) is used instead.
- Logout ends the session on the server, so the old cookie stops working.
- `/ask` only answers logged-in users, and the user's role comes from the session, not from what they type.
