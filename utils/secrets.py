# src/utils/secrets.py
import os
from dotenv import load_dotenv

def get_secret(key: str, default: str | None = None):
    load_dotenv()  # 本機 dev 可用 .env
    val = os.getenv(key)
    if val:
        return val
    try:
        import streamlit as st
        return st.secrets.get(key, default)
    except Exception:
        return default
