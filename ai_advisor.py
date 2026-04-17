import requests
import pandas as pd
from config import ENOT_API_KEY, ENOT_API_URL
from classify_texts import CATEGORY_LABELS


def _build_ads_table(df: pd.DataFrame) -> str:
    """Формує текстову таблицю топ-оголошень для промпту."""
    top = (
        df[df["impressions"] >= 200]
        .sort_values("ctr", ascending=False)
        .head(20)
    )
    lines = ["Заголовки | Описи | Категорія | Імпресій | CTR% | CR% | Ad Strength"]
    for _, row in top.iterrows():
        cat = CATEGORY_LABELS.get(row["category"], row["category"])
        lines.append(
            f"{row['headlines'][:60]} | {row['descriptions'][:60]} | "
            f"{cat} | {row['impressions']} | {row['ctr']} | {row['cr']} | {row['ad_strength']}"
        )
    return "\n".join(lines)


def _build_summary_table(summary: pd.DataFrame) -> str:
    lines = ["Підхід | Оголошень | Сер.CTR% | Сер.CR% | Конверсій"]
    for _, row in summary.iterrows():
        lines.append(
            f"{row['category_label']} | {row['ads_count']} | "
            f"{row['avg_ctr']} | {row['avg_cr']} | {row['total_conversions']}"
        )
    return "\n".join(lines)


def generate_recommendations(df: pd.DataFrame, summary: pd.DataFrame) -> str:
    ads_table = _build_ads_table(df)
    summary_table = _build_summary_table(summary)

    system_prompt = (
        "Ти експерт з Google Ads та performance-маркетингу. "
        "Аналізуєш оголошення monobank Business (B2B банківські продукти: еквайринг, ЗП-проект, е-ком). "
        "Відповідай українською, стисло і конкретно."
    )

    user_input = f"""Дані по рекламним оголошенням Google Ads (Responsive Search Ads):

=== РЕЙТИНГ ПІДХОДІВ ===
{summary_table}

=== ТОП ОГОЛОШЕННЯ (за CTR) ===
{ads_table}

На основі цих даних:
1. Які конкретні формулювання (заголовки/описи) показують найкращі результати і чому
2. Які підходи слід масштабувати — назви конкретні тексти
3. Які формулювання треба замінити або вимкнути
4. 3 конкретних нових заголовки які варто протестувати, з урахуванням найкращих патернів"""

    schema = '{"type":"object","properties":{"recommendations":{"type":"string"}},"required":["recommendations"]}'

    response = requests.post(
        ENOT_API_URL,
        headers={"X-API-Key": ENOT_API_KEY},
        data={
            "prompt": system_prompt,
            "user_input": user_input,
            "schema": schema,
            "temperature": "0.3",
        },
        timeout=60,
    )
    response.raise_for_status()
    return response.json()["result"]["recommendations"]
