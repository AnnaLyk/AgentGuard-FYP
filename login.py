# Streamlit: the NovaCore login page and dashboard.
# Start it with:  streamlit run login.py
#
# Streamlit runs this whole file from top to bottom every time something
# happens on the page (a click, typing, a refresh).

import requests
import streamlit as st

import database
from settings import API_URL, COOKIE_NAME, MODEL, OLLAMA_URL


# ---------------------------------------------------
# 1. HELPERS
# ---------------------------------------------------

def send_browser_to(url):
    """Move this browser tab to another address."""
    # Streamlit can't redirect by itself, so we add a tiny piece of JavaScript
    # to the page that tells the browser to go to `url`
    st.html(f'<script>window.location.replace("{url}");</script>', unsafe_allow_javascript=True)
    # Stop running the rest of the page: we are leaving it anyway
    st.stop()


def model_info():
    """The AI model's name and size, for the dashboard."""
    try:
        # Ollama's /api/show returns details about the model
        details = requests.post(f"{OLLAMA_URL}/api/show", json={"model": MODEL}, timeout=5).json()["details"]
        return f"{MODEL} ({details['parameter_size']} parameters, {details['quantization_level']})"
    except (requests.RequestException, KeyError):
        # Ollama isn't running, or the model isn't downloaded
        return f"{MODEL} (Ollama is not running)"


# ---------------------------------------------------
# 2. WHO IS LOGGED IN?
# ---------------------------------------------------
# Read the session cookie the browser sent, and look it up in the database.
# This happens every time the page runs, so a session that has ended
# (logout, expiry, or a login somewhere else) is noticed at once.

session_id = st.context.cookies.get(COOKIE_NAME)
user = database.get_user(session_id)

st.title("NovaCore Staff Portal")
st.write("Secure internal access for NovaCore staff")


# ---------------------------------------------------
# 3. LOGIN PAGE
# ---------------------------------------------------

if user is None:
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        user_id = database.check_login(username, password)
        if user_id is None:
            st.error("Invalid username or password")
        else:
            new_session = database.create_session(user_id)
            token = database.create_login_token(new_session)
            # Streamlit can't set cookies, so FastAPI does it: it swaps the
            # one-time token for the cookie, then sends the browser back here
            send_browser_to(f"{API_URL}/set-session?token={token}")


# ---------------------------------------------------
# 4. DASHBOARD
# ---------------------------------------------------

else:
    username, role = user
    st.success(f"Logged in as {username}")
    st.write(f"**Role:** {role}")
    st.write("**Permissions:**")
    # Turn the list of permissions into a bulleted list, one "- item" per line
    st.markdown("\n".join(f"- {p}" for p in database.get_permissions(role)))
    st.write(f"**AI model:** {model_info()}")

    st.subheader("Ask the AI")
    question = st.text_input("Your question")
    if st.button("Ask") and question:
        try:
            # Send the question to FastAPI with our session cookie,
            # so FastAPI can check who is asking and what their role is
            reply = requests.post(f"{API_URL}/ask", json={"prompt": question},
                                  cookies={COOKIE_NAME: session_id}, timeout=120)
            if reply.ok:
                st.write(reply.json()["response"])
            else:
                st.error(f"Error {reply.status_code}: {reply.text}")
        except requests.RequestException:
            st.error("Cannot reach FastAPI. Is uvicorn running?")

    if st.button("Logout"):
        # Deleting the session is enough: the old cookie no longer matches anything
        database.end_session(session_id)
        # Run the page again from the top, which now shows the login page
        st.rerun()
