import os
from pathlib import Path

try:
    import streamlit as st
    def _get(key: str) -> str:
        return st.secrets.get(key) or os.getenv(key)
except Exception:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env", override=True)
    def _get(key: str) -> str:
        return os.getenv(key)

ENOT_API_KEY = _get("ENOT_API_KEY")
ENOT_API_URL = "https://enot.ai.mono.t3zt.com/api/3a"

GOOGLE_ADS_CONFIG = {
    "developer_token": _get("GOOGLE_ADS_DEVELOPER_TOKEN"),
    "client_id": _get("GOOGLE_ADS_CLIENT_ID"),
    "client_secret": _get("GOOGLE_ADS_CLIENT_SECRET"),
    "refresh_token": _get("GOOGLE_ADS_REFRESH_TOKEN"),
    "login_customer_id": _get("GOOGLE_ADS_LOGIN_CUSTOMER_ID"),
    "use_proto_plus": "True",
}

CUSTOMER_ID = _get("GOOGLE_ADS_CUSTOMER_ID")

# Діапазон дат для звіту
DATE_RANGE = "LAST_30_DAYS"

# Мінімум імпресій щоб включати в аналіз
MIN_IMPRESSIONS = 100
