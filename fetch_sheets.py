import requests
import pandas as pd
from pathlib import Path
import os

try:
    import streamlit as st
    def _get(key: str) -> str:
        return st.secrets.get(key) or os.getenv(key)
except Exception:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env", override=True)
    def _get(key: str) -> str:
        return os.getenv(key)

SPREADSHEET_ID = "1sv5w0wZCVOR04ll-qfB3bijMkcZMokGDmgGQps7phb8"
SHEET_GID = "780886863"
CLIENT_ID = _get("GOOGLE_ADS_CLIENT_ID")
CLIENT_SECRET = _get("GOOGLE_ADS_CLIENT_SECRET")
REFRESH_TOKEN = _get("SHEETS_REFRESH_TOKEN") or _get("GOOGLE_ADS_REFRESH_TOKEN")
OUTPUT_PATH = Path("data/sheets_data.csv")


def _get_access_token() -> str:
    resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "refresh_token": REFRESH_TOKEN,
            "grant_type": "refresh_token",
        },
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def fetch_sheets() -> pd.DataFrame:
    access_token = _get_access_token()

    url = (
        f"https://sheets.googleapis.com/v4/spreadsheets/{SPREADSHEET_ID}"
        f"/values/RSA%20Export!A1:ZZ10000"
    )
    resp = requests.get(
        url,
        headers={"Authorization": f"Bearer {access_token}"},
        params={"majorDimension": "ROWS"},
    )
    resp.raise_for_status()

    data = resp.json()
    rows = data.get("values", [])

    if not rows:
        raise ValueError("Таблиця порожня або недоступна")

    headers = rows[0]
    records = rows[1:]

    # вирівнюємо рядки якщо кількість колонок різна
    max_cols = len(headers)
    normalized = [r + [""] * (max_cols - len(r)) for r in records]

    df = pd.DataFrame(normalized, columns=headers)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"Збережено {len(df)} рядків у {OUTPUT_PATH}")
    return df


if __name__ == "__main__":
    fetch_sheets()
