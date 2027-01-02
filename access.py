"""Protect the online app: an optional password, and a limit on Claude calls per session."""

import hmac

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

MAX_QUESTIONS_ASKED = 20
MAX_QUIZZES = 3


def require_password() -> None:
    """Stop the page here until the visitor enters APP_PASSWORD. Do nothing if it isn't set."""
    try:
        password = st.secrets.get("APP_PASSWORD")
    except StreamlitSecretNotFoundError as error:
        if error.error_id == "no-secrets-found":
            return  # No secrets file, like on your own computer.
        # A typo in the secrets must not open the app to everyone.
        st.error("The app is locked because its secrets can't be read.")
        st.stop()

    if password is None or st.session_state.get("unlocked"):
        return
    password = str(password)  # Without quotes in the secrets, 1234 is a number.
    if not password.strip():
        st.error("The app is locked because APP_PASSWORD is blank.")
        st.stop()

    with st.form("password_form"):
        entered = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Enter")
    if submitted:
        # Takes the same time for any wrong guess. Bytes, because it rejects text like "é".
        if hmac.compare_digest(entered.encode(), password.encode()):
            st.session_state["unlocked"] = True
            st.rerun()
        st.error("Wrong password.")
    st.stop()


def limit_reached(counter: str, limit: int) -> bool:
    return st.session_state.get(counter, 0) >= limit


def count_call(counter: str) -> None:
    """Count a Claude call. Do it before the call, because failed calls can cost money too."""
    st.session_state[counter] = st.session_state.get(counter, 0) + 1
