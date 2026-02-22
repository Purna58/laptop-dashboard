import streamlit as st
import pandas as pd
import plotly.express as px
import re

# ================= 1. PAGE SETUP =================
st.set_page_config(page_title="StarTech Market Analytics", page_icon="💻", layout="wide")

# ================= 2. ROBUST DATA LOADING =================
@st.cache_data
def load_data():
    # Load the file
    try:
        df = pd.read_excel('StarTech_Final_Fixed.xlsx')
    except Exception as e:
        st.error(f"Error loading Excel file: {e}. Please ensure 'StarTech_Final_Fixed.xlsx' is in the same folder.")
        return None, None, None

    # Identify existing columns or use defaults
    p_col = next((c for c in ['Price_BDT', 'Clean_Price', 'Price'] if c in df.columns), None)
    r_col = next((c for c in ['RAM', 'Proper_RAM', 'RAM_Size'] if c in df.columns), None)
    
    if not p_col:
        st.error("Price column not found in Excel!")
        return None, None, None

    # --- CLEANING PRICE (The "Problem Solver" Section) ---
    # This removes commas, currency symbols, and converts to numbers
    df[p_col] = df[p_col].astype(str).str.replace(r'[^\d.]', '', regex=True)
    df[p_col] = pd.to_numeric(df[p_col], errors='coerce').fillna(0)

    # Stock Status Logic
    df['Stock_Status'] = df[p_col].apply(lambda x: "In Stock ✅" if x > 0 else "Out of Stock ❌")

    # Processor Categorization
    def clean_cpu(text):
        text = str(text).upper()
        if any(x in text for x in ['APPLE', 'M1', 'M2', 'M3']): return 'Apple'
        elif any(x in text for x in ['AMD', 'RYZEN']): return 'AMD'
        else: return 'Intel'
    
    # Display Categorization
    def clean_display(text):
        text = str(text).upper()
        if 'OLED' in text: return 'OLED (Premium)'
        elif 'IPS' in text: return 'IPS (Standard)'
        return 'Standard / Other'

    if 'Processor' in df.columns: df['CPU_Brand'] = df['Processor'].apply(clean_cpu)
    if 'Display' in df.columns: df['Display_Type'] = df['Display'].apply(clean_display)
        
    return df, p_col, r_col

df, price_col, ram_col = load_data()

if df is not None:
    # ================= 3. SIDEBAR =================
    st.sidebar.title("Search Filters")
    all_brands = ["All Brands"] + sorted(df['Brand'].dropna().unique().tolist())
    selected_brand = st.sidebar.selectbox("Brand Selection", all_brands)
    
    # Global Filter Logic
    filtered_df = df.copy()
    if selected_brand != "All Brands":
        filtered_df = filtered_df[filtered_df['Brand'] == selected_brand]

    # ================= 4. HEADER METRICS =================
    st.title("🚀 StarTech Laptop Intelligence Dashboard")
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Models", len(filtered_df))
    col2.metric("Available", len(filtered_df[filtered_df['Stock_Status'] == "In Stock ✅"]))
    col3.metric("Out of Stock", len(filtered_df[filtered_df['Stock_Status'] == "Out of Stock ❌"]))
    
    valid_prices = filtered_df[filtered_df[price_col] > 0][price_col]
    avg_p = int(valid_prices.mean()) if not valid_prices.empty else 0
    col4.metric("Avg Market Price", f"৳{avg_p:,}")

    st.markdown("---")

    # ================= 5. THE 5 KEY GRAPHS =================
    st.header("📊 Market Insights")
    
    # Row 1
    g1, g2 = st.columns(2)
    with g1:
        st.subheader("1. Brand Popularity (Market Volume)")
        fig1 = px.bar(filtered_df['Brand'].value_counts().reset_index(), x='Brand', y='count', color='Brand', text_auto=True)
        st.plotly_chart(fig1, use_container_width=True)
    with g2:
        st.subheader("2. Average Price by Brand")
        price_trend = filtered_df[filtered_df[price_col] > 0].groupby('Brand')[price_col].mean().round().reset_index()
        fig2 = px.line(price_trend, x='Brand', y=price_col, markers=True, text=price_col)
        st.plotly_chart(fig2, use_container_width=True)

    # Row 2
    g3, g4 = st.columns(2)
    with g3:
        st.subheader("3. Processor Market Share")
        fig3 = px.pie(filtered_df['CPU_Brand'].value_counts().reset_index(), values='count', names='CPU_Brand', hole=0.4)
        st.plotly_chart(fig3, use_container_width=True)
    with g4:
        st.subheader("4. Display Panel Quality (OLED vs IPS)")
        fig4 = px.bar(filtered_df['Display_Type'].value_counts().reset_index(), x='Display_Type', y='count', color='Display_Type')
        st.plotly_chart(fig4, use_container_width=True)

    # Row 3
    st.subheader("5. Laptop Demand Based on RAM Size")
    fig5 = px.bar(filtered_df[ram_col].value_counts().reset_index(), x=ram_col, y='count', color='count')
    st.plotly_chart(fig5, use_container_width=True)

    # ================= 6. SMART RECOMMENDATION SYSTEM =================
    st.markdown("---")
    st.header("🎯 Smart Recommendation (Find Your Best Laptop)")
    
    r1, r2 = st.columns(2)
    with r1:
        user_budget = st.number_input("What is your maximum budget? (BDT)", min_value=10000, value=75000, step=1000)
    with r2:
        user_brand = st.selectbox("Preferred Brand?", ["Any Brand"] + sorted(df['Brand'].dropna().unique().tolist()))

    # Recommendation Engine Logic
    rec_df = df[(df['Stock_Status'] == "In Stock ✅") & (df[price_col] <= user_budget)]
    if user_brand != "Any Brand":
        rec_df = rec_df[rec_df['Brand'] == user_brand]
    
    if not rec_df.empty:
        # Sort by highest specs (Price used as a proxy for better specs)
        suggestions = rec_df.sort_values(by=price_col, ascending=False).head(5)
        st.success(f"We found {len(rec_df)} laptops for you! Here are the top 5 matches:")
        
        display_cols = ['Title', 'Brand', ram_col, price_col, 'Processor']
        st.dataframe(suggestions[[c for c in display_cols if c in suggestions.columns]], use_container_width=True)
    else:
        st.warning("No laptops found in this budget. Try a slightly higher price or a different brand.")

    # ================= 7. FULL DATABASE TABS =================
    st.markdown("---")
    t1, t2 = st.tabs(["✅ Available Laptops", "❌ Out of Stock Models"])
    with t1:
        st.dataframe(df[df['Stock_Status'] == "In Stock ✅"], use_container_width=True)
    with t2:
        st.dataframe(df[df['Stock_Status'] == "Out of Stock ❌"], use_container_width=True)