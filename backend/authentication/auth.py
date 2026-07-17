"""
Authentication and Session Manager
"""
import streamlit as st
from backend.services.user_service import UserService
from config.constants import SESSION_AUTH_KEY, SESSION_USER_KEY, SESSION_ROLE_KEY

class AuthenticationManager:
    @staticmethod
    def initialize_session():
        """
        Guarantees that essential session keys exist when the app starts.
        """
        if SESSION_AUTH_KEY not in st.session_state:
            st.session_state[SESSION_AUTH_KEY] = False
        if SESSION_USER_KEY not in st.session_state:
            st.session_state[SESSION_USER_KEY] = None
        if SESSION_ROLE_KEY not in st.session_state:
            st.session_state[SESSION_ROLE_KEY] = None
        
        # Initialize active dataset from persistent storage if not already loaded
        from backend.services.dataset_service import DatasetService
        DatasetService.initialize_active_dataset_in_session()

    @staticmethod
    def is_authenticated() -> bool:
        """
        Returns True if a valid authenticated session exists.
        """
        return st.session_state.get(SESSION_AUTH_KEY, False)

    @staticmethod
    def login(email: str, password: str) -> bool:
        """
        Validates credentials and establishes session.
        """
        st.session_state.pop("login_error_message", None)
        try:
            user_info = UserService.verify_credentials(email, password)
        except Exception as e:
            st.session_state["login_error_message"] = str(e)
            return False

        if user_info:
            st.session_state[SESSION_AUTH_KEY] = True
            st.session_state[SESSION_USER_KEY] = {
                "username": user_info["username"],
                "name": user_info["name"],
                "email": user_info["email"],
                "last_login": user_info.get("last_login", "First Login")
            }
            st.session_state[SESSION_ROLE_KEY] = user_info["role"]
            return True
        return False

    @staticmethod
    def logout():
        """
        Clears the session records.
        """
        st.session_state[SESSION_AUTH_KEY] = False
        st.session_state[SESSION_USER_KEY] = None
        st.session_state[SESSION_ROLE_KEY] = None
        st.rerun()

    @staticmethod
    def get_current_user() -> dict:
        """
        Returns user data of current authenticated session.
        """
        return st.session_state.get(SESSION_USER_KEY, {})

    @staticmethod
    def get_current_role() -> str:
        """
        Returns authorization role of current session.
        """
        return st.session_state.get(SESSION_ROLE_KEY, "Operator")
