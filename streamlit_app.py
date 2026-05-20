import streamlit as st
import pandas as pd
import urllib.parse

# =====================================================
# 1. UI CONFIG & FIXED CSS
# =====================================================
LOGO_URL = "https://static.jalin.co.id/uploads/setting/logo-header_(1)101.webp"
BNI_LOGO = "https://upload.wikimedia.org/wikipedia/commons/f/f0/Bank_Negara_Indonesia_logo_%282004%29.svg"

st.set_page_config(page_title="CPSP Strategic Hub - Regional", page_icon=LOGO_URL, layout="wide")

st.markdown(f"""
    <style>
    .stApp {{ background-color: #f8fafc; }}
    
    .kpi-wrapper {{ display: flex; gap: 15px; margin-bottom: 15px; }}
    .kpi-box {{
        background-color: white; padding: 15px; border-radius: 12px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05); border-top: 6px solid #1EC94C;
        flex: 1; text-align: left;
    }}
    .kpi-label {{ color: #64748b; font-size: 10px; font-weight: 700; text-transform: uppercase; margin-bottom: 3px; }}
    .kpi-value {{ color: #1E293B; font-size: 24px; font-weight: 800; line-height: 1; }}

    .region-info-box {{
        background-color: white; padding: 10px 20px; border-radius: 12px;
        border-left: 8px solid #F59E0B; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        margin-bottom: 20px; display: flex; align-items: center; width: 100%;
    }}
    .bni-logo-img {{ height: 28px; margin-right: 15px; }}
    .region-text {{ color: #1E293B; font-size: 15px; font-weight: 700; }}
    
    /* CSS untuk membungkus scroll horizontal agar mulus */
    .table-container {{
        width: 100%;
        overflow-x: auto;
    }}
    </style>
""", unsafe_allow_html=True)

# =====================================================
# 2. DATA ENGINE & STYLING FUNCTION
# =====================================================
@st.cache_data(ttl=60)
def load_all_data():
    sheet_id = "13yufz2g1L2qElu8l6PXZnz0slsxexhFhfBnG-4QcKDM"
    stock_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&sheet={urllib.parse.quote('Data Stockiest')}"
    part_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&sheet={urllib.parse.quote('Data Part')}"
    
    df_stock = pd.read_csv(stock_url)
    df_part = pd.read_csv(part_url)
    
    df_stock.columns = df_stock.columns.str.strip()
    df_part.columns = df_part.columns.str.strip()
    df_part['MESIN'] = df_part['MESIN'].ffill() 
    
    return df_stock, df_part

def style_part_table(val):
    """Fungsi untuk mewarnai sel berdasarkan nilai angka"""
    if isinstance(val, (int, float)):
        if val > 0:
            return 'background-color: #dcfce7; color: #15803d; font-weight: bold; font-size: 13px;'
        elif val == 0:
            return 'background-color: #ffedd5; color: #9a3412; font-weight: normal; font-size: 13px;'
    return 'font-size: 13px;'

try:
    df_stock, df_part = load_all_data()
    
    with st.sidebar:
        st.image(LOGO_URL, width=150)
        region_list = sorted(df_stock['REGION KANWIL'].dropna().unique())
        selected_region = st.sidebar.selectbox("Pilih Region Kanwil:", region_list)
    
    df_stock_filtered = df_stock[df_stock['REGION KANWIL'] == selected_region].copy()
    
    # --- PEMBERSIHAN DATA TEKNISI AGAR KPI SINKRON ---
    if 'TEKNISI' in df_stock_filtered.columns:
        df_stock_filtered['TEKNISI'] = df_stock_filtered['TEKNISI'].astype(str).str.strip()
        df_stock_filtered['TEKNISI'] = df_stock_filtered['TEKNISI'].replace(['nan', 'None', '-', ''], None)

    active_stokis = df_stock_filtered['STOKIS'].dropna().unique().tolist()

    tab_tek, tab_part_monitoring = st.tabs(["📊 Info Teknisi", "🔧 Monitoring Sparepart (Hyosung & NCR)"])

    # --- TAB 1: INFO TEKNISI ---
    with tab_tek:
        df_stock_valid_tek = df_stock_filtered.dropna(subset=['TEKNISI'])
        
        pivot_load = df_stock_valid_tek.groupby(['STOKIS', 'TEKNISI', 'MERK MESIN']).size().unstack(fill_value=0).reset_index()
        available_cols = [c for c in ['HYOSUNG', 'NCR'] if c in pivot_load.columns]
        
        if available_cols:
            pivot_load['Total'] = pivot_load[available_cols].sum(axis=1)
        else:
            pivot_load['Total'] = 0
            
        pivot_load['Status KPI'] = pivot_load['Total'].apply(lambda x: "✅ Ideal" if x <= 20 else "⚠️ Overload")
        pivot_load.insert(0, 'No', range(1, len(pivot_load) + 1))

        # HITUNG KPI TEKNISI
        total_atm = len(df_stock_filtered)
        total_tek = pivot_load['TEKNISI'].nunique() 
        ratio = total_atm / total_tek if total_tek > 0 else 0
        
        st.markdown(f"""
            <div class="kpi-wrapper">
                <div class="kpi-box"><div class="kpi-label">TOTAL ATM KELOLAAN</div><div class="kpi-value">{total_atm}</div></div>
                <div class="kpi-box"><div class="kpi-label">TOTAL TEKNISI</div><div class="kpi-value">{total_tek}</div></div>
                <div class="kpi-box" style="border-top-color: {'#1EC94C' if ratio <= 20 else '#EF4444'}">
                    <div class="kpi-label">RASIO LOAD (KPI 1:20)</div><div class="kpi-value">{ratio:.1f}</div>
                </div>
            </div>
            <div class="region-info-box">
                <img src="{BNI_LOGO}" class="bni-logo-img">
                <span class="region-text">Teknisi Wilayah {selected_region}</span>
            </div>
        """, unsafe_allow_html=True)

        # Mengukur tinggi dinamis untuk tabel teknisi agar loss tampil semua barisnya
        calc_height_tek = (len(pivot_load) + 1) * 35 + 40
        st.dataframe(pivot_load, use_container_width=True, hide_index=True, height=calc_height_tek)

    # --- TAB 2: PART TABLES (LAYOUT KIRI & KANAN FIXED) ---
    with tab_part_monitoring:
        col_hyo, col_ncr = st.columns(2, gap="large")
        
        for col_obj, machine in zip([col_hyo, col_ncr], ['HYOSUNG', 'NCR']):
            with col_obj:
                # 1. Processing Data
                part_cols = ['NAMA PART'] + [c for c in df_part.columns if c.upper() in [s.upper() for s in active_stokis]]
                df_display = df_part[df_part['MESIN'].isin(['GENERAL', machine])][part_cols].copy()
                
                stokis_cols = [c for c in df_display.columns if c != 'NAMA PART']
                df_display[stokis_cols] = df_display[stokis_cols].apply(pd.to_numeric, errors='coerce').fillna(0).astype(int)
                df_display['Total'] = df_display[stokis_cols].sum(axis=1)
                
                total_stock = df_display['Total'].sum()
                pop_atm = len(df_stock_filtered[df_stock_filtered['MERK MESIN'] == machine])
                
                # 2. Render KPI Cards dan Header Box
                st.markdown(f"""
                    <div class="kpi-wrapper">
                        <div class="kpi-box" style="border-top-color: #0284c7"><div class="kpi-label">Populasi ATM {machine}</div><div class="kpi-value">{pop_atm}</div></div>
                        <div class="kpi-box" style="border-top-color: #F59E0B"><div class="kpi-label">Total Part {machine} Tersedia</div><div class="kpi-value">{total_stock}</div></div>
                    </div>
                    <div class="region-info-box">
                        <img src="{BNI_LOGO}" class="bni-logo-img">
                        <span class="region-text">Rekap Part {machine.capitalize()} {selected_region}</span>
                    </div>
                """, unsafe_allow_html=True)

                # 3. Struktur Baris Grand Total
                df_display.insert(0, 'No', range(1, len(df_display) + 1))
                numeric_sums = df_display.select_dtypes(include=['number']).sum().to_frame().T
                
                numeric_sums['No'] = None 
                numeric_sums['NAMA PART'] = "GRAND TOTAL"
                
                df_final = pd.concat([df_display, numeric_sums], ignore_index=True)
                styled_df = df_final.style.map(style_part_table, subset=stokis_cols + ['Total'])
                
                # 4. Hitung Tinggi Dinamis Secara Matematika: (Jumlah Baris * 35 pixel) + 40 pixel (Header tabel)
                # Cara ini menjamin tabel melebar otomatis pas sampai GRAND TOTAL tanpa terpotong
                calc_height_part = (len(df_final) + 1) * 35 + 40
                
                # 5. Render Tabel dalam kontainer horizontal scroll
                st.markdown('<div class="table-container">', unsafe_allow_html=True)
                st.dataframe(styled_df, use_container_width=True, hide_index=True, height=calc_height_part)
                st.markdown('</div>', unsafe_allow_html=True)

except Exception as e:
    st.error(f"Gagal memuat dashboard. Detail: {e}")