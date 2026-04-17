import pandas as pd

HEADLINE_COLS = [f"H{i}" for i in range(1, 16)]
DESC_COLS = [f"D{i}" for i in range(1, 5)]

MIN_IMPRESSIONS = 100


def _weighted_metric(group: pd.DataFrame, metric: str) -> float:
    """Зважене середнє метрики по показах."""
    total_imp = group["impressions"].sum()
    if total_imp == 0:
        return 0.0
    return (group[metric] * group["impressions"]).sum() / total_imp


def analyze_messages(df: pd.DataFrame, min_impressions: int = MIN_IMPRESSIONS) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Повертає два DataFrame:
      - headlines_df: аналіз по унікальних заголовках
      - descs_df:     аналіз по унікальних описах

    Для кожного унікального тексту:
      - скільки оголошень його використовує
      - сумарна кількість показів
      - зважений CTR (за показами)
      - зважений CR  (за показами)
    """
    filtered = df[df["impressions"] >= min_impressions].copy()

    headlines_df = _analyze_column_group(filtered, HEADLINE_COLS, "Заголовок")
    descs_df = _analyze_column_group(filtered, DESC_COLS, "Опис")

    return headlines_df, descs_df


def _analyze_column_group(df: pd.DataFrame, cols: list, label: str) -> pd.DataFrame:
    records = []

    for col in cols:
        if col not in df.columns:
            continue
        col_df = df[df[col].notna() & (df[col].astype(str).str.strip() != "")][
            ["impressions", "clicks", "ctr", "cr", "conversions", col]
        ].copy()
        col_df = col_df.rename(columns={col: "text"})
        col_df["text"] = col_df["text"].astype(str).str.strip()
        records.append(col_df)

    if not records:
        return pd.DataFrame()

    all_rows = pd.concat(records, ignore_index=True)
    all_rows = all_rows[all_rows["text"] != ""]

    grouped = all_rows.groupby("text")

    result = pd.DataFrame({
        label: grouped["impressions"].sum().index,
        "Оголошень": grouped["impressions"].count().values,
        "Показів": grouped["impressions"].sum().values,
        "Кліків": grouped["clicks"].sum().values,
        "Конверсій": grouped["conversions"].sum().values,
        "CTR % (зважений)": [
            round(_weighted_metric(g, "ctr"), 2)
            for _, g in grouped
        ],
        "CR % (зважений)": [
            round(_weighted_metric(g, "cr"), 2)
            for _, g in grouped
        ],
    })

    result = result.sort_values("CTR % (зважений)", ascending=False).reset_index(drop=True)
    return result
