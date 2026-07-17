"""
Enterprise Design System: Reusable Buttons

Usage Example:
--------------
from frontend.components import buttons

if buttons.primary_button("Save Changes", key="save_btn"):
    # handle click action
    pass

if buttons.danger_button("Delete User", key="delete_btn"):
    # handle danger action
    pass
"""

import streamlit as st

def primary_button(label: str, key: str, use_container_width: bool = False) -> bool:
    """
    Renders the primary gradient corporate action button.
    """
    st.markdown('<div class="ds-btn-primary">', unsafe_allow_html=True)
    clicked = st.button(label, key=key, use_container_width=use_container_width)
    st.markdown('</div>', unsafe_allow_html=True)
    return clicked

def secondary_button(label: str, key: str, use_container_width: bool = False) -> bool:
    """
    Renders the secondary glass-slate button.
    """
    st.markdown('<div class="ds-btn-secondary">', unsafe_allow_html=True)
    clicked = st.button(label, key=key, use_container_width=use_container_width)
    st.markdown('</div>', unsafe_allow_html=True)
    return clicked

def outline_button(label: str, key: str, use_container_width: bool = False) -> bool:
    """
    Renders the transparent button with a solid blue border.
    """
    st.markdown('<div class="ds-btn-outline">', unsafe_allow_html=True)
    clicked = st.button(label, key=key, use_container_width=use_container_width)
    st.markdown('</div>', unsafe_allow_html=True)
    return clicked

def danger_button(label: str, key: str, use_container_width: bool = False) -> bool:
    """
    Renders the warning/error action red gradient button.
    """
    st.markdown('<div class="ds-btn-danger">', unsafe_allow_html=True)
    clicked = st.button(label, key=key, use_container_width=use_container_width)
    st.markdown('</div>', unsafe_allow_html=True)
    return clicked

def ghost_button(label: str, key: str, use_container_width: bool = False) -> bool:
    """
    Renders the flat text button with hover highlight.
    """
    st.markdown('<div class="ds-btn-ghost">', unsafe_allow_html=True)
    clicked = st.button(label, key=key, use_container_width=use_container_width)
    st.markdown('</div>', unsafe_allow_html=True)
    return clicked
