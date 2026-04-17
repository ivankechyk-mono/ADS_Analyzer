import pandas as pd
from classify_texts import classify, CATEGORY_LABELS

HEADLINE_COLS = [f"H{i}" for i in range(1, 16)]
DESC_COLS = [f"D{i}" for i in range(1, 5)]


def load(path: str = "data/sheets_data.csv") -> pd.DataFrame:
    df = pd.read_csv(path)

    # об'єднуємо всі заголовки та описи в один рядок
    df["headlines"] = df[HEADLINE_COLS].fillna("").apply(
        lambda r: " | ".join(v for v in r if v), axis=1
    )
    df["descriptions"] = df[DESC_COLS].fillna("").apply(
        lambda r: " | ".join(v for v in r if v), axis=1
    )
    df["all_text"] = df["headlines"] + " " + df["descriptions"]

    # числові колонки
    df["impressions"] = pd.to_numeric(df["Покази"], errors="coerce").fillna(0)
    df["clicks"] = pd.to_numeric(df["Кліки"], errors="coerce").fillna(0)
    df["ctr"] = pd.to_numeric(df["CTR (%)"], errors="coerce").fillna(0)
    df["cost"] = pd.to_numeric(df["Витрати (UAH)"], errors="coerce").fillna(0)
    # конверсії — беремо першу частину якщо є кома (напр. "10143,99549")
    df["conversions"] = (
        df["Конверсії"].astype(str).str.split(",").str[0]
    )
    df["conversions"] = pd.to_numeric(df["conversions"], errors="coerce").fillna(0)
    df["cpa"] = pd.to_numeric(df["Вартість конверсії"], errors="coerce").fillna(0)
    df["cr"] = df.apply(
        lambda r: round(r["conversions"] / r["clicks"] * 100, 2) if r["clicks"] > 0 else 0,
        axis=1,
    )
    df["ad_strength"] = df["Ad Strength"].fillna("")
    df["campaign"] = df["Кампанія"].fillna("")

    # класифікація
    df["category"] = df["all_text"].apply(classify)

    return df


def group_summary(df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        df.groupby("category")
        .agg(
            ads_count=("campaign", "count"),
            total_impressions=("impressions", "sum"),
            total_clicks=("clicks", "sum"),
            avg_ctr=("ctr", "mean"),
            avg_cr=("cr", "mean"),
            total_conversions=("conversions", "sum"),
            avg_cpa=("cpa", "mean"),
        )
        .reset_index()
    )
    summary["category_label"] = summary["category"].map(CATEGORY_LABELS)
    summary["avg_ctr"] = summary["avg_ctr"].round(2)
    summary["avg_cr"] = summary["avg_cr"].round(2)
    summary["avg_cpa"] = summary["avg_cpa"].round(2)
    summary = summary.sort_values("avg_ctr", ascending=False)
    return summary


def top_ads(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    return (
        df[df["impressions"] >= 500]
        .sort_values("ctr", ascending=False)
        .head(n)[["campaign", "headlines", "descriptions", "category",
                   "impressions", "ctr", "cr", "conversions", "ad_strength"]]
    )


def recommendations(summary: pd.DataFrame) -> list:
    recs = []
    ranked = summary.sort_values("avg_ctr", ascending=False)

    if len(ranked) >= 2:
        best = ranked.iloc[0]
        worst = ranked.iloc[-1]
        recs.append(
            f"Найкращий підхід за CTR: **{CATEGORY_LABELS[best['category']]}** "
            f"({best['avg_ctr']}%) — масштабувати."
        )
        recs.append(
            f"Найгірший підхід: **{CATEGORY_LABELS[worst['category']]}** "
            f"({worst['avg_ctr']}%) — переглянути або замінити тексти."
        )
    elif len(ranked) == 1:
        best = ranked.iloc[0]
        recs.append(
            f"Підхід у вибірці: **{CATEGORY_LABELS[best['category']]}** "
            f"({best['avg_ctr']}% CTR) — недостатньо даних для порівняння."
        )

    if len(ranked) >= 1:
        best_cr = summary.sort_values("avg_cr", ascending=False).iloc[0]
        recs.append(
            f"Найкращий CR: **{CATEGORY_LABELS[best_cr['category']]}** "
            f"({best_cr['avg_cr']}%) — використовувати в кампаніях з ціллю конверсій."
        )

    return recs
