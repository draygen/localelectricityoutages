import streamlit as st
import pandas as pd
import time
from datetime import datetime

# --- Configuration ---
DATA_URL = "http://mema.mapsonline.net/power_outage_public.csv"
TARGET_UTILITY = "National Grid"
REFRESH_SECONDS = 60  # Auto-refresh interval

st.set_page_config(page_title="MA National Grid Outage Tracker", page_icon="⚡", layout="wide")

def load_data():
    """Fetches and cleans the live outage data."""
    try:
        # Add a random query param to prevent caching if the URL is static
        df = pd.read_csv(f"{DATA_URL}?t={int(time.time())}")
        df_ng = df[df['Utility'] == TARGET_UTILITY].copy()
        
        # Ensure numbers are integers
        df_ng['Without Power'] = pd.to_numeric(df_ng['Without Power'], errors='coerce').fillna(0).astype(int)
        df_ng['Total Customers'] = pd.to_numeric(df_ng['Total Customers'], errors='coerce').fillna(0).astype(int)
        
        return df_ng
    except Exception as e:
        st.error(f"Error fetching data: {e}")
        return pd.DataFrame()

# --- Sidebar / Controls ---
with st.sidebar:
    st.header("Control Panel")
    auto_refresh = st.toggle("Enable Live Auto-Refresh", value=True)
    if st.button("Force Refresh Now"):
        st.rerun()
    st.divider()
    st.write(f"**Status:** {'Live 🟢' if auto_refresh else 'Paused ⏸️'}")
    st.caption(f"Refreshes every {REFRESH_SECONDS}s when active.")

# --- Main App ---
st.title("⚡ National Grid MA Real-Time Status")

# Load Data
df = load_data()

if not df.empty:
    # --- Top Level Metrics ---
    total_out = df['Without Power'].sum()
    total_customers = df['Total Customers'].sum()
    pct_out = (total_out / total_customers) * 100 if total_customers > 0 else 0
    
    # Timestamp handling
    last_updated_source = df['Last Updated'].iloc[0] if 'Last Updated' in df.columns else "Unknown"
    current_time = datetime.now().strftime("%I:%M:%S %p")

    # Metrics Row
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Customers Out", f"{total_out:,}", delta_color="inverse")
    col2.metric("Percent Out", f"{pct_out:.2f}%")
    col3.metric("Data Source Time", last_updated_source)
    col4.metric("Last Fetch", current_time)

    # --- Layout: Charts & Search ---
    col_left, col_right = st.columns([2, 1])

    with col_left:
        st.subheader("⚠️ Hardest Hit Towns")
        top_towns = df[df['Without Power'] > 0].sort_values(by='Without Power', ascending=False).head(15)
        
        if not top_towns.empty:
            st.dataframe(
                top_towns[['Town', 'County', 'Without Power', 'Percent Without Power']],
                hide_index=True,
                use_container_width=True # Newer streamlit versions support this, if it fails, remove this line
            )
        else:
            st.success("All clear! No major outages reported.")

    with col_right:
        st.subheader("🔎 Town Lookup")
        if 'Town' in df.columns:
            town_list = sorted(df['Town'].unique())
            town_input = st.selectbox("Select Town", town_list)
            
            town_data = df[df['Town'] == town_input].iloc[0]
            out_count = town_data['Without Power']
            
            if out_count > 0:
                st.error(f"**{town_input}**")
                st.metric("Outages", f"{out_count}")
                st.write(f"**{town_data['Percent Without Power']}** of town offline.")
            else:
                st.success(f"**{town_input}**")
                st.metric("Outages", "0")
                st.write("100% Online")

else:
    st.warning("Waiting for data stream...")

# --- Auto Refresh Logic ---
if auto_refresh:
    time.sleep(REFRESH_SECONDS)
    st.rerun()
