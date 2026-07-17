import streamlit as st
from backend.authentication.auth import AuthenticationManager

# Perform logout session clear immediately and rerun
AuthenticationManager.logout()
