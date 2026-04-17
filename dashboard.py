import streamlit as st
import pandas as pd
from pathlib import Path
from analyze import load, group_summary, top_ads, recommendations
from classify_texts import CATEGORY_LABELS
from fetch_sheets import fetch_sheets
from ai_advisor import generate_recommendations
from message_analysis import analyze_messages

st.set_page_config(page_title="Аналіз текстів оголошень", layout="wide")
st.title("Аналіз ефективності текстів оголошень")

# --- Оновлення даних ---
col_btn, col_info = st.columns([1, 5])
with col_btn:
    if st.button("Оновити дані"):
        with st.spinner("Завантажую з таблиці..."):
            try:
                fetch_sheets()
                st.success("Дані оновлено")
                st.rerun()
            except Exception as e:
                st.error(f"Помилка: {e}")

sheets_path = Path("data/sheets_data.csv")
if not sheets_path.exists():
    st.warning("Дані відсутні. Натисни 'Оновити дані'.")
    st.stop()

try:
    df = load()
except Exception as e:
    st.error(f"Помилка читання даних: {e}")
    st.stop()

# --- Фільтри ---
st.sidebar.header("Фільтри")

campaigns = ["Всі"] + sorted(df["campaign"].unique().tolist())
selected_campaign = st.sidebar.selectbox("Кампанія", campaigns)

categories = ["Всі"] + [CATEGORY_LABELS[c] for c in ["benefit", "speed", "simple", "other"]]
selected_category = st.sidebar.selectbox("Підхід", categories)

min_impressions = st.sidebar.slider("Мін. показів", 0, 5000, 100, step=100)

strengths = ["Всі"] + sorted(df["ad_strength"].replace("", pd.NA).dropna().unique().tolist())
selected_strength = st.sidebar.selectbox("Ad Strength", strengths)

# --- Застосування фільтрів ---
filtered = df.copy()
if selected_campaign != "Всі":
    filtered = filtered[filtered["campaign"] == selected_campaign]
if selected_category != "Всі":
    inv_labels = {v: k for k, v in CATEGORY_LABELS.items()}
    filtered = filtered[filtered["category"] == inv_labels[selected_category]]
filtered = filtered[filtered["impressions"] >= min_impressions]
if selected_strength != "Всі":
    filtered = filtered[filtered["ad_strength"] == selected_strength]

# --- Вкладки ---
tab_overview, tab_messages = st.tabs(["Огляд", "Аналіз меседжів"])

# ================================================================
# ВКЛАДКА 1: Огляд
# ================================================================
with tab_overview:
    if filtered.empty:
        st.warning("Немає даних з поточними фільтрами. Зменш поріг показів або обери іншу кампанію.")
    else:
        # --- KPI ---
        st.subheader("Загальні показники")
        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("Оголошень", len(filtered))
        k2.metric("Показів", f"{filtered['impressions'].sum():,.0f}")
        k3.metric("Кліків", f"{filtered['clicks'].sum():,.0f}")
        k4.metric("Середній CTR", f"{filtered['ctr'].mean():.2f}%")
        k5.metric("Конверсій", f"{filtered['conversions'].sum():,.0f}")

        st.divider()

        # --- Рейтинг підходів ---
        st.subheader("Рейтинг підходів")
        summary = group_summary(filtered)
        summary_display = summary[["category_label", "ads_count", "total_impressions", "avg_ctr", "avg_cr", "total_conversions", "avg_cpa"]].copy()
        summary_display.columns = ["Підхід", "Оголошень", "Показів", "Сер. CTR %",
                                    "Сер. CR %", "Конверсій", "Сер. CPA"]
        st.dataframe(summary_display, use_container_width=True, hide_index=True)

        st.divider()

        # --- Топ оголошень ---
        st.subheader("Топ оголошень за CTR")
        top = top_ads(filtered)
        top["category"] = top["category"].map(CATEGORY_LABELS)
        top.columns = ["Кампанія", "Заголовки", "Описи", "Підхід",
                       "Показів", "CTR %", "CR %", "Конверсій", "Ad Strength"]
        st.dataframe(top, use_container_width=True, hide_index=True)

        st.divider()

        # --- Всі оголошення ---
        with st.expander("Всі оголошення (детально)"):
            show_df = filtered[["campaign", "headlines", "descriptions", "category",
                                 "impressions", "clicks", "ctr", "cr", "conversions", "cpa", "ad_strength"]].copy()
            show_df["category"] = show_df["category"].map(CATEGORY_LABELS)
            show_df.columns = ["Кампанія", "Заголовки", "Описи", "Підхід",
                               "Показів", "Кліків", "CTR %", "CR %", "Конверсій", "CPA", "Ad Strength"]
            st.dataframe(show_df, use_container_width=True, hide_index=True)

        st.divider()

        # --- Рекомендації ---
        st.subheader("Рекомендації")
        summary_full = group_summary(filtered)
        for rec in recommendations(summary_full):
            st.markdown(f"- {rec}")

        st.divider()

        # --- AI аналіз ---
        st.subheader("AI-аналіз формулювань")
        st.caption("Аналізує конкретні тексти і рекомендує що масштабувати")

        if st.button("Запустити AI-аналіз"):
            with st.spinner("Аналізую тексти..."):
                try:
                    summary_full = group_summary(filtered)
                    ai_result = generate_recommendations(filtered, summary_full)
                    st.session_state["ai_result"] = ai_result
                except Exception as e:
                    st.error(f"Помилка: {e}")

        if "ai_result" in st.session_state:
            st.markdown(st.session_state["ai_result"])

#
# ВКЛАДКА 2: Аналіз меседжів
#
with tab_messages:
    st.subheader("Які конкретні тексти дають кращий результат?")
    st.caption(
        "Кожен унікальний заголовок і опис зважується за кількістю показів "
        "по всіх оголошеннях де він використовується."
    )

    msg_min_imp = st.slider(
        "Мін. показів для включення тексту", 0, 5000, 100, step=100,
        key="msg_min_imp"
    )

    headlines_df, descs_df = analyze_messages(filtered, min_impressions=msg_min_imp)

    sort_by = st.radio(
        "Сортувати за",
        ["CTR % (зважений)", "CR % (зважений)", "Показів"],
        horizontal=True
    )

    if headlines_df.empty and descs_df.empty:
        st.info("Немає даних для відображення. Перевір фільтри або зменш поріг показів.")
    else:
        col_h, col_d = st.columns(2)

        with col_h:
            st.markdown("#### Заголовки")
            if not headlines_df.empty:
                top_n_h = st.number_input("Топ N заголовків", min_value=5, max_value=200, value=20, key="top_n_h")
                sorted_h = headlines_df.sort_values(sort_by, ascending=False).head(top_n_h)
                st.dataframe(sorted_h, use_container_width=True, hide_index=True)

                st.markdown("##### Найгірші заголовки")
                worst_h = headlines_df.sort_values(sort_by, ascending=True).head(10)
                st.dataframe(worst_h, use_container_width=True, hide_index=True)
            else:
                st.info("Немає даних по заголовках.")

        with col_d:
            st.markdown("#### Описи")
            if not descs_df.empty:
                top_n_d = st.number_input("Топ N описів", min_value=5, max_value=200, value=20, key="top_n_d")
                sorted_d = descs_df.sort_values(sort_by, ascending=False).head(top_n_d)
                st.dataframe(sorted_d, use_container_width=True, hide_index=True)

                st.markdown("##### Найгірші описи")
                worst_d = descs_df.sort_values(sort_by, ascending=True).head(10)
                st.dataframe(worst_d, use_container_width=True, hide_index=True)
            else:
                st.info("Немає даних по описах.")
