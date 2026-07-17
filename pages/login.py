import base64
import time
from pathlib import Path
from textwrap import dedent

import streamlit as st

from frontend.components import layout
from frontend.components.notifications import render_notification
from frontend.design_system.icons import get_icon


LOGIN_STYLES = """
<style>
[data-testid="stSidebar"],
[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stDecoration"] {
    display: none !important;
}
html,
body,
[data-testid="stAppViewContainer"],
.stApp {
    min-height: 100vh !important;
    background: #050914 !important;
}
div.block-container {
    max-width: 100% !important;
    padding: 0 !important;
}
[data-testid="stMainBlockContainer"] {
    padding: 0 !important;
}
[data-testid="column"] {
    padding: 0 !important;
}
[data-testid="stHorizontalBlock"]:has(.login-hero) > [data-testid="column"]:first-child {
    min-height: 100vh;
}
[data-testid="stHorizontalBlock"]:has(.login-hero) > [data-testid="column"]:nth-child(2) {
    min-height: 100vh;
    padding: clamp(88px, 12vh, 132px) clamp(30px, 6vw, 72px) !important;
    background:
        linear-gradient(135deg, rgba(6, 11, 25, 0.98), rgba(9, 16, 32, 0.94) 52%, rgba(4, 8, 19, 0.99)),
        radial-gradient(circle at 86% 14%, rgba(59, 130, 246, 0.18), transparent 32%);
}
.login-hero {
    min-height: 100vh;
    padding: clamp(30px, 4vw, 52px);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    position: relative;
    overflow: hidden;
    color: #ffffff;
    background-color: #07111f;
    background-repeat: no-repeat;
    background-size: cover;
    background-position: center center;
}
.login-hero::before {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(145deg, rgba(2, 6, 23, 0.88), rgba(5, 12, 28, 0.70), rgba(2, 6, 23, 0.94));
    z-index: 0;
}
.login-hero::after {
    content: "";
    position: absolute;
    inset: 0;
    background: radial-gradient(circle at 18% 18%, rgba(96, 165, 250, 0.24), transparent 30%);
    z-index: 0;
}
.login-hero > * {
    position: relative;
    z-index: 1;
}
.hero-logo-mark {
    width: 48px;
    height: 48px;
    display: grid;
    place-items: center;
    border-radius: 14px;
    color: #93c5fd;
    background: rgba(255, 255, 255, 0.10);
    border: 1px solid rgba(255, 255, 255, 0.18);
    box-shadow: 0 18px 48px rgba(0, 0, 0, 0.34);
    backdrop-filter: blur(12px);
}
.hero-logo-mark svg {
    width: 29px !important;
    height: 29px !important;
    color: currentColor !important;
}
.hero-copy {
    margin-top: auto;
    margin-bottom: clamp(36px, 9vh, 90px);
}
.hero-copy h1 {
    margin: 0;
    max-width: 420px;
    color: #ffffff;
    font-size: clamp(2rem, 3.4vw, 3.1rem);
    font-weight: 800;
    line-height: 1.02;
    letter-spacing: 0;
}
.hero-subtitle {
    margin: 14px 0 0;
    color: rgba(239, 246, 255, 0.88);
    font-size: clamp(1rem, 1.2vw, 1.12rem);
    font-weight: 600;
    line-height: 1.5;
}
.hero-slogan {
    margin: 22px 0 0;
    max-width: 390px;
    color: rgba(219, 234, 254, 0.80);
    font-size: 0.94rem;
    line-height: 1.7;
}
.hero-footer {
    color: rgba(226, 232, 240, 0.64);
    font-size: 0.78rem;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
    width: 100% !important;
    max-width: 430px !important;
    margin: 0 auto !important;
    border-radius: 20px !important;
    border: 1px solid rgba(255, 255, 255, 0.12) !important;
    background: linear-gradient(145deg, rgba(15, 23, 42, 0.78), rgba(8, 14, 29, 0.68)) !important;
    box-shadow: 0 28px 90px rgba(0, 0, 0, 0.46), inset 0 1px 0 rgba(255, 255, 255, 0.08);
    backdrop-filter: blur(24px);
    -webkit-backdrop-filter: blur(24px);
    animation: loginFadeUp 0.48s ease-out both;
}
div[data-testid="stVerticalBlockBorderWrapper"] > div {
    padding: clamp(26px, 3.2vw, 38px) !important;
}
.login-kicker {
    margin: 0 0 10px;
    color: #60a5fa;
    font-size: 0.74rem;
    font-weight: 800;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}
.login-heading {
    margin: 0;
    color: #ffffff;
    font-size: clamp(1.72rem, 2.2vw, 2.08rem);
    font-weight: 800;
    line-height: 1.12;
    letter-spacing: 0;
}
.login-subtitle {
    margin: 10px 0 28px;
    color: rgba(203, 213, 225, 0.82);
    font-size: 0.95rem;
    line-height: 1.6;
}
.forgot-link {
    display: flex;
    justify-content: flex-end;
    margin-top: -4px;
    margin-bottom: 18px;
}
.forgot-link div.stButton > button {
    width: auto !important;
    min-height: auto !important;
    padding: 0 !important;
    color: #93c5fd !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    font-size: 0.88rem !important;
    font-weight: 700 !important;
}
.forgot-link div.stButton > button:hover {
    color: #ffffff !important;
    background: transparent !important;
    border: none !important;
    transform: none !important;
    box-shadow: none !important;
}
div[data-testid="stTextInput"] {
    margin-bottom: 14px;
}
div[data-testid="stTextInput"] label p,
label[data-testid="stWidgetLabel"] p {
    color: rgba(226, 232, 240, 0.90) !important;
    font-size: 0.86rem !important;
    font-weight: 700 !important;
}
div[data-baseweb="input"] {
    min-height: 46px !important;
    background: rgba(3, 7, 18, 0.34) !important;
    border: 1px solid rgba(148, 163, 184, 0.18) !important;
    border-radius: 12px !important;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.04) !important;
    transition: border-color 0.18s ease, box-shadow 0.18s ease, background 0.18s ease !important;
}
div[data-baseweb="input"]:focus-within {
    border-color: rgba(96, 165, 250, 0.78) !important;
    background: rgba(15, 23, 42, 0.58) !important;
    box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.12) !important;
}
input {
    color: #f8fafc !important;
    font-size: 0.95rem !important;
}
input::placeholder {
    color: rgba(148, 163, 184, 0.64) !important;
}
label[data-testid="stCheckbox"] {
    color: rgba(226, 232, 240, 0.88) !important;
}
label[data-testid="stCheckbox"] p {
    font-size: 0.86rem !important;
}
div[data-testid="stFormSubmitButton"] > button {
    min-height: 48px !important;
    width: 100% !important;
    color: #ffffff !important;
    background: linear-gradient(135deg, #0b6ffb 0%, #24a8ff 100%) !important;
    border: 1px solid rgba(191, 219, 254, 0.22) !important;
    border-radius: 12px !important;
    font-size: 0.96rem !important;
    font-weight: 800 !important;
    box-shadow: 0 18px 34px rgba(11, 111, 251, 0.28) !important;
    transition: transform 0.18s ease, box-shadow 0.18s ease, filter 0.18s ease !important;
}
div[data-testid="stFormSubmitButton"] > button:hover {
    transform: translateY(-1px) !important;
    filter: brightness(1.06) !important;
    box-shadow: 0 22px 42px rgba(11, 111, 251, 0.38) !important;
}
div.stButton > button[kind="primary"] {
    min-height: 48px !important;
    width: 100% !important;
    color: #ffffff !important;
    background: linear-gradient(135deg, #0b6ffb 0%, #24a8ff 100%) !important;
    border: 1px solid rgba(191, 219, 254, 0.22) !important;
    border-radius: 12px !important;
    font-size: 0.96rem !important;
    font-weight: 800 !important;
    box-shadow: 0 18px 34px rgba(11, 111, 251, 0.28) !important;
}
div.stButton > button[kind="secondary"] {
    min-height: 44px !important;
    width: 100% !important;
    color: #dbeafe !important;
    background: rgba(59, 130, 246, 0.10) !important;
    border: 1px solid rgba(96, 165, 250, 0.28) !important;
    border-radius: 12px !important;
    font-weight: 750 !important;
}
[data-testid="stDialog"] section {
    background: rgba(8, 15, 32, 0.96) !important;
    border: 1px solid rgba(255, 255, 255, 0.12) !important;
    border-radius: 20px !important;
    box-shadow: 0 30px 100px rgba(0, 0, 0, 0.55) !important;
}
.ds-notification-container {
    margin: 0 0 16px !important;
}
@keyframes loginFadeUp {
    from {
        opacity: 0;
        transform: translateY(12px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}
@media (max-width: 960px) {
    [data-testid="stHorizontalBlock"]:has(.login-hero) {
        flex-direction: column !important;
    }
    [data-testid="stHorizontalBlock"]:has(.login-hero) > [data-testid="column"]:first-child {
        min-height: 36vh;
    }
    [data-testid="stHorizontalBlock"]:has(.login-hero) > [data-testid="column"]:nth-child(2) {
        min-height: 64vh;
        padding: 26px 18px 34px !important;
    }
    .login-hero {
        min-height: 36vh;
        padding: 28px 22px;
    }
    .hero-copy {
        margin: 34px 0 28px;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 18px !important;
    }
}
</style>
"""

st.html(dedent(LOGIN_STYLES))


@st.cache_data
def get_base64_background():
    img_path = Path(__file__).resolve().parent.parent / "assets" / "images" / "dart_bus_background.png"
    if img_path.exists():
        with open(img_path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return ""


def authenticate_pending_login():
    if not st.session_state.get("auth_in_progress", False):
        return "", "info"

    email = st.session_state.get("temp_email", "")
    password = st.session_state.get("temp_password", "")

    from backend.database.connection import db_manager
    from backend.authentication.auth import AuthenticationManager

    db_manager.check_connection()
    success = AuthenticationManager.login(email, password)

    st.session_state["auth_in_progress"] = False
    st.session_state.pop("temp_email", None)
    st.session_state.pop("temp_password", None)

    if success:
        return "Welcome back. Loading your workspace...", "success"
    
    login_err = st.session_state.pop("login_error_message", None)
    if login_err:
        return login_err, "error"
    return "Invalid email or password. Please try again.", "error"


@st.dialog("Forgot Password")
def render_password_reset_dialog():
    st.markdown(
        """
        <div style="color: rgba(203, 213, 225, 0.86); font-size: 0.94rem; line-height: 1.6; margin-bottom: 16px;">
            Enter your corporate email to request password reset instructions.
        </div>
        """,
        unsafe_allow_html=True,
    )
    reset_email = st.text_input(
        "Corporate Email",
        placeholder="name@dart.co.tz",
        key="password_reset_email",
    )

    col_send, col_cancel = st.columns([1, 1], gap="small")
    with col_send:
        if st.button("Send Reset Link", type="primary", use_container_width=True, key="send_password_reset"):
            if not reset_email.strip():
                st.warning("Corporate Email cannot be empty.")
            elif "@" not in reset_email.strip():
                st.warning("Enter a valid corporate email address.")
            else:
                st.session_state["password_reset_notice"] = (
                    "If the email exists in our records, password reset instructions have been sent."
                )
                st.session_state["password_reset_modal_open"] = False
                st.rerun()

    with col_cancel:
        if st.button("Cancel", use_container_width=True, key="cancel_password_reset"):
            st.session_state["password_reset_modal_open"] = False
            st.rerun()


bg_base64 = get_base64_background()
bg_style = (
    f"background-image: url('data:image/png;base64,{bg_base64}');"
    if bg_base64
    else "background-image: linear-gradient(135deg, #07111f, #0b1d3a);"
)
auth_message, auth_type = authenticate_pending_login()
auth_in_progress = st.session_state.get("auth_in_progress", False)
password_reset_notice = st.session_state.get("password_reset_notice", "")

left_col, right_col = st.columns([0.35, 0.65], gap="small")

with left_col:
    st.markdown(
        dedent(
            f"""
            <section class="login-hero" style="{bg_style}">
                <div class="hero-logo-mark" aria-label="DART logo">{get_icon("logo")}</div>
                <div class="hero-copy">
                    <h1>DART Intelligence</h1>
                    <div class="hero-subtitle">Passenger Analysis and Operational Insights</div>
                    <p class="hero-slogan">Turning Passenger Data into Smarter Transport Decisions</p>
                </div>
                <div class="hero-footer">&copy; 2026 DART Intelligence</div>
            </section>
            """
        ),
        unsafe_allow_html=True,
    )

with right_col:
    spacer_l, card_col, spacer_r = st.columns([1, 2, 1], gap="small")
    with card_col:
        with st.container(border=True):
            st.markdown(
                dedent(
                    """
                    <div class="login-kicker">Secure Access</div>
                    <h2 class="login-heading">Welcome Back</h2>
                    <p class="login-subtitle">Sign in to access DART Intelligence</p>
                    """
                ),
                unsafe_allow_html=True,
            )

            if auth_message:
                render_notification(auth_message, type=auth_type)
                if auth_type == "success":
                    time.sleep(0.8)
                    st.rerun()

            if password_reset_notice:
                render_notification(password_reset_notice, type="info")

            email_input = st.text_input("Corporate Email", placeholder="name@dart.co.tz", key="login_email")
            password_input = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password",
                key="login_password",
            )

            st.checkbox("Remember Me", value=True, key="login_remember")
            st.markdown('<div class="forgot-link">', unsafe_allow_html=True)
            if st.button("Forgot Password", key="open_password_reset"):
                st.session_state["password_reset_notice"] = ""
                st.session_state["password_reset_modal_open"] = True
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

            submit_clicked = st.button("Sign In", type="primary", use_container_width=True, key="login_submit")

            if auth_in_progress:
                layout.loading_screen("Authenticating credentials...")

if st.session_state.get("password_reset_modal_open", False):
    render_password_reset_dialog()

st.html(
    """
    <script>
    setTimeout(function() {
        var inputs = window.parent.document.querySelectorAll('input[type="text"]');
        if (inputs.length > 0) {
            inputs[0].focus();
        }
    }, 200);
    </script>
    """
)

if submit_clicked:
    if not email_input.strip():
        render_notification("Corporate Email cannot be empty.", type="warning")
    elif not password_input.strip():
        render_notification("Password cannot be empty.", type="warning")
    else:
        st.session_state["temp_email"] = email_input.strip()
        st.session_state["temp_password"] = password_input
        st.session_state["auth_in_progress"] = True
        st.rerun()
