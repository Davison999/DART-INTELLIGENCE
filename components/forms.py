"""
Enterprise Design System: Forms and Input Components

Usage Example:
--------------
from frontend.components import forms

user_name = forms.text_input("Profile Username", placeholder="Enter username...", key="username_field")
role = forms.dropdown_input("Role Select", ["Operator", "Analyst", "Admin"], key="role_field")
is_active = forms.checkbox("Active Status", value=True, key="status_field")
"""

import streamlit as st
from datetime import datetime
from typing import List, Any, Union

def text_input(label: str, value: str = "", placeholder: str = "", key: str = None) -> str:
    """
    Renders a styled single-line text input field.
    """
    return st.text_input(label, value=value, placeholder=placeholder, key=key)

def password_input(label: str, value: str = "", placeholder: str = "", key: str = None) -> str:
    """
    Renders a styled password input field.
    """
    return st.text_input(label, value=value, type="password", placeholder=placeholder, key=key)

def dropdown_input(label: str, options: List[Any], index: int = 0, key: str = None) -> Any:
    """
    Renders a styled select box dropdown.
    """
    return st.selectbox(label, options=options, index=index, key=key)

def search_input(placeholder: str = "Search records...", key: str = None) -> str:
    """
    Renders a search input field with standard clean configurations.
    """
    # Simply render a text input styled for search queries
    return st.text_input("Search", value="", placeholder=placeholder, key=key, label_visibility="collapsed")

def date_picker(label: str, value: Any = None, key: str = None) -> Any:
    """
    Renders a styled date selector widget.
    """
    if value is None:
        value = datetime.now().date()
    return st.date_input(label, value=value, key=key)

def file_uploader(label: str, type: List[str] = None, key: str = None) -> Any:
    """
    Renders a styled drag-and-drop file uploader area.
    """
    return st.file_uploader(label, type=type, key=key)

def checkbox(label: str, value: bool = False, key: str = None) -> bool:
    """
    Renders a styled checkbox widget.
    """
    return st.checkbox(label, value=value, key=key)

def radio_button(label: str, options: List[Any], index: int = 0, key: str = None) -> Any:
    """
    Renders a styled radio selection button list.
    """
    return st.radio(label, options=options, index=index, key=key)
