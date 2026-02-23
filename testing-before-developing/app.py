import streamlit as st
import pandas as pd
import numpy as np
import pickle
import matplotlib.pyplot as plt
import seaborn as sns

# ─── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="🌾 Crop Suitability Predictor",
    page_icon="🌾",
    layout="wide"
)

# ─── Hardcoded Model Logic (same rules as notebook) ────────────────────────────
crop_cols = ['Groundnut','Cowpea','FingerMillet','Blackgram',
             'Greengram','Onion','Maize','Chili','Guava','Grapes']

crop_emojis = {
    'Groundnut':    '🥜',
    'Cowpea':       '🫘',
    'FingerMillet': '🌾',
    'Blackgram':    '⚫',
    'Greengram':    '🟢',
    'Onion':        '🧅',
    'Maize':        '🌽',
    'Chili':        '🌶️',
    'Guava':        '🍈',
    'Grapes':       '🍇'
}

northern_districts = [
    'Jaffna', 'Kilinochchi', 'Mannar', 'Vavuniya', 'Mulativu'
]

month_names = {
    1:'January', 2:'February', 3:'March', 4:'April',
    5:'May', 6:'June', 7:'July', 8:'August',
    9:'September', 10:'October', 11:'November', 12:'December'
}

month_short = ['Jan','Feb','Mar','Apr','May','Jun',
               'Jul','Aug','Sep','Oct','Nov','Dec']

# ─── Load Predictions CSV ──────────────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_csv('crop_suitability_summary.csv')
    return df

try:
    summary_df = load_data()
    data_loaded = True
except:
    data_loaded = False

# ─── Header ────────────────────────────────────────────────────────────────────
st.title("🌾 Crop Suitability Prediction System")
st.markdown("### Northern Province, Sri Lanka")
st.markdown(
    "This system predicts which crops are suitable to plant in each district "
    "based on seasonal rainfall patterns using **XGBoost Machine Learning**."
)
st.markdown("---")

# ─── Sidebar ───────────────────────────────────────────────────────────────────
st.sidebar.image(
    "https://upload.wikimedia.org/wikipedia/commons/thumb/1/11/Flag_of_Sri_Lanka.svg/320px-Flag_of_Sri_Lanka.svg.png",
    width=150
)
st.sidebar.title("🔍 Select Parameters")

district  = st.sidebar.selectbox("📍 District", northern_districts)
year      = st.sidebar.selectbox("📅 Year", [2026, 2027, 2028])
month_num = st.sidebar.selectbox("🗓️ Month", 
                                  list(month_names.keys()),
                                  format_func=lambda x: month_names[x])

st.sidebar.markdown("---")
st.sidebar.markdown("**📊 Data Source**")
st.sidebar.markdown("HDX Rainfall Dataset (WFP)")
st.sidebar.markdown("RARDC Kilinochchi Crop Guide")
st.sidebar.markdown("**🤖 Model:** XGBoost Classifier")

# ─── Main Panel ────────────────────────────────────────────────────────────────
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader(f"📍 {district} — {month_names[month_num]} {year}")
    
    if data_loaded:
        result = summary_df[
            (summary_df['district'] == district) &
            (summary_df['year']     == year) &
            (summary_df['month']    == month_num)
        ]
        
        if not result.empty:
            row            = result.iloc[0]
            suitable_crops = [c.strip() for c in str(row['suitable_crops']).split(',') if c.strip() != 'nan' and c.strip() != '']
            not_suitable   = [c for c in crop_cols if c not in suitable_crops]
            count          = len(suitable_crops)

            # Metric
            st.metric("✅ Suitable Crops", f"{count} / {len(crop_cols)}")
            st.markdown("---")

            # Suitable
            st.markdown("### ✅ Suitable to Plant")
            if suitable_crops:
                cols = st.columns(2)
                for i, crop in enumerate(suitable_crops):
                    emoji = crop_emojis.get(crop, '🌱')
                    cols[i % 2].success(f"{emoji} {crop}")
            else:
                st.warning("No crops suitable this period.")

            st.markdown("---")

            # Not suitable
            st.markdown("### ❌ Not Recommended")
            if not_suitable:
                cols = st.columns(2)
                for i, crop in enumerate(not_suitable):
                    emoji = crop_emojis.get(crop, '🌱')
                    cols[i % 2].error(f"{emoji} {crop}")
        else:
            st.warning("No prediction data found for this selection.")
    else:
        st.error("❌ Could not load crop_suitability_summary.csv. Make sure it's in the same folder.")

# ─── Heatmap ───────────────────────────────────────────────────────────────────
with col2:
    st.subheader(f"📊 Full Year Heatmap — {district} ({year})")

    if data_loaded:
        year_data = summary_df[
            (summary_df['district'] == district) &
            (summary_df['year']     == year)
        ].copy()

        # Build matrix
        matrix = pd.DataFrame(0, index=crop_cols, columns=range(1, 13))
        for _, row in year_data.iterrows():
            crops = [c.strip() for c in str(row['suitable_crops']).split(',') if c.strip()]
            for crop in crops:
                if crop in crop_cols:
                    matrix.loc[crop, row['month']] = 1

        fig, ax = plt.subplots(figsize=(10, 5))
        sns.heatmap(matrix,
                    annot=True, fmt='d',
                    cmap='YlGn',
                    xticklabels=month_short,
                    yticklabels=crop_cols,
                    linewidths=0.5,
                    ax=ax,
                    cbar_kws={'label': '1=Suitable  0=Not Suitable'})
        ax.set_title(f'Crop Suitability — {district} ({year})', fontweight='bold')
        ax.set_xlabel('Month')
        ax.set_ylabel('Crop')
        plt.tight_layout()
        st.pyplot(fig)

# ─── Compare All Districts ─────────────────────────────────────────────────────
st.markdown("---")
st.subheader(f"🗺️ All Districts Comparison — {month_names[month_num]} {year}")

if data_loaded:
    comp_data = summary_df[
        (summary_df['year']  == year) &
        (summary_df['month'] == month_num)
    ]

    comp_matrix = pd.DataFrame(0, index=crop_cols, columns=northern_districts)
    for _, row in comp_data.iterrows():
        crops = [c.strip() for c in str(row['suitable_crops']).split(',') if c.strip()]
        for crop in crops:
            if crop in crop_cols:
                comp_matrix.loc[crop, row['district']] = 1

    fig2, ax2 = plt.subplots(figsize=(10, 5))
    sns.heatmap(comp_matrix,
                annot=True, fmt='d',
                cmap='YlGn',
                linewidths=0.5,
                ax=ax2,
                cbar_kws={'label': '1=Suitable  0=Not Suitable'})
    ax2.set_title(f'All Districts — {month_names[month_num]} {year}', fontweight='bold')
    plt.tight_layout()
    st.pyplot(fig2)

# ─── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "**📌 Data Sources:** HDX (WFP) Rainfall Dataset | "
    "RARDC Kilinochchi Agricultural Guide | "
    "Department of Agriculture Sri Lanka"
)
st.markdown("**🤖 Model:** XGBoost Multi-output Classifier | **👨‍💻 ML Assignment 2026**")