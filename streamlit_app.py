import streamlit as st
import pandas as pd
import urllib.parse
import pydeck as pdk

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
    
    .table-container {{ width: 100%; overflow-x: auto; }}
    
    /* CSS Target khusus untuk memaksa tinggi elemen tabel ringkasan utama agar loss */
    .loss-height-table [data-testid="stDataFrame"] {{ height: auto !important; max-height: none !important; }}
    .loss-height-table [data-testid="stDataFrame"] > div {{ height: auto !important; max-height: none !important; }}
    .loss-height-table div[data-testid="stTableDataContainer"] {{ max-height: none !important; height: auto !important; }}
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
    
    # Konversi koordinat ke numerik untuk pemetaan PyDeck
    df_stock['Latitude'] = pd.to_numeric(df_stock['Latitude'], errors='coerce')
    df_stock['Longitude'] = pd.to_numeric(df_stock['Longitude'], errors='coerce')
    df_stock['ATM Latitude'] = pd.to_numeric(df_stock['ATM Latitude'], errors='coerce')
    df_stock['ATM Longitude'] = pd.to_numeric(df_stock['ATM Longitude'], errors='coerce')
    
    return df_stock, df_part

def style_part_table(val):
    if isinstance(val, (int, float)):
        if val > 0: return 'background-color: #dcfce7; color: #15803d; font-weight: bold; font-size: 13px;'
        elif val == 0: return 'background-color: #ffedd5; color: #9a3412; font-weight: normal; font-size: 13px;'
    return 'font-size: 13px;'

def create_modern_map(tech_data):
    if tech_data.empty: return None
    atm_coords = tech_data.dropna(subset=['ATM Latitude', 'ATM Longitude']).copy()
    if atm_coords.empty: return None

    atm_coords = atm_coords.rename(columns={'ATM Latitude': 'lat', 'ATM Longitude': 'lon'})
    stokis_coords = tech_data.dropna(subset=['Latitude', 'Longitude'])
    has_stokis_coords = not stokis_coords.empty
    
    if has_stokis_coords:
        stokis_data = pd.DataFrame([{
            'lat': stokis_coords.iloc[0]['Latitude'], 
            'lon': stokis_coords.iloc[0]['Longitude']
        }])

    center_lat = atm_coords['lat'].mean()
    center_lon = atm_coords['lon'].mean()

    layers = [
        pdk.Layer(
            "ScatterplotLayer",
            atm_coords,
            pickable=True,
            opacity=0.8,
            stroked=True,
            filled=True,
            radius_scale=6,
            radius_min_pixels=9,
            radius_max_pixels=30,
            line_width_min_pixels=1,
            get_position="[lon, lat]",
            get_fill_color=[239, 68, 68], # Red-Orange Bold untuk ATM
            get_line_color=[255, 255, 255],
        )
    ]

    if has_stokis_coords:
        layers.append(
            pdk.Layer(
                "ScatterplotLayer",
                stokis_data,
                pickable=True,
                opacity=1,
                radius_min_pixels=14,
                line_width_min_pixels=2,
                get_position="[lon, lat]",
                get_fill_color=[6, 182, 212], # Cyan Bold untuk Center Stokis
                get_line_color=[255, 255, 255],
            )
        )

    view_state = pdk.ViewState(latitude=center_lat, longitude=center_lon, zoom=11, pitch=0)
    
    return pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        map_style="road", 
        tooltip={"text": "ID MESIN: {ID MESIN}\nLokasi: {ID LOKASI}"},
    )

# =====================================================
# 3. DYNAMIC POP-UP MODAL FUNCTION
# =====================================================
@st.dialog("ATM Master & Location Analysis", width="large")
def show_technician_popup(technician_name, stokis_name, tech_data_filtered):
    """Fungsi Pop-up Modal Melayang Tengah Layar"""
    
    total_unit = len(tech_data_filtered)
    st.markdown(f"**Teknisi:** `{technician_name}` | **Stokis:** `{stokis_name}` | **Total Kelolaan:** `{total_unit} ATM`")
    
    # --- 1. SEKTOR ATAS: MAP PREVIEW FIX ---
    st.markdown("🌐 **Location Preview (Cyan: Lokasi Stokis | Red: Lokasi Titik ATM)**")
    map_obj = create_modern_map(tech_data_filtered)
    if map_obj:
        st.pydeck_chart(map_obj, height=380)
    else:
        st.info("Koordinat maps kosong atau tidak valid.")
        
    st.markdown("<br>", unsafe_allow_html=True)
    
    # --- 2. SEKTOR BAWAH: TABEL DETAIL ---
    st.markdown("📋 **Master Details Kelolaan:**")
    
    request_columns = [
        'ID MESIN', 'ID LOKASI', 'MERK MESIN', 'TYPE MESIN', 
        'REGION KANWIL', 'TEKNISI', 'SPV TIER UG', 'SERVICE POINT', 
        'STOKIS', 'REPAIR CENTER', 'WILAYAH MAPPING', 
        'Latitude', 'Longitude', 'ATM Latitude', 'ATM Longitude'
    ]
    
    valid_columns = [col for col in request_columns if col in tech_data_filtered.columns]
    df_modal_table = tech_data_filtered[valid_columns]
    
    st.markdown('<div class="table-container">', unsafe_allow_html=True)
    st.dataframe(df_modal_table, use_container_width=True, hide_index=True, height=280)
    st.markdown('</div>', unsafe_allow_html=True)

# =====================================================
# 4. MAIN APPLICATION
# =====================================================
try:
    df_stock, df_part = load_all_data()
    
    with st.sidebar:
        st.image(LOGO_URL, width=150)
        region_list = sorted(df_stock['REGION KANWIL'].dropna().unique())
        selected_region = st.sidebar.selectbox("Pilih Region Kanwil:", region_list)
    
    df_stock_filtered = df_stock[df_stock['REGION KANWIL'] == selected_region].copy()
    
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
        
        if available_cols: pivot_load['Total'] = pivot_load[available_cols].sum(axis=1)
        else: pivot_load['Total'] = 0
            
        pivot_load['Status KPI'] = pivot_load['Total'].apply(lambda x: "✅ Ideal" if x <= 20 else "⚠️ Overload")
        pivot_load.insert(0, 'No', range(1, len(pivot_load) + 1))

        # KPI Cards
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

        # --- PERBAIKAN DI SINI: Menghitung tinggi dinamis agar tabel teknisi loss tanpa scroll ---
        calc_height_tek = (len(pivot_load) + 1) * 35 + 45

        st.markdown('<div class="loss-height-table">', unsafe_allow_html=True)
        event_select = st.dataframe(
            pivot_load, 
            use_container_width=True, 
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            height=calc_height_tek  # Kunci tinggi tabel secara dinamis
        )
        st.markdown('</div>', unsafe_allow_html=True)

        selected_rows = event_select.get("selection", {}).get("rows", [])
        if selected_rows:
            row_index = selected_rows[0]
            clicked_technician = pivot_load.iloc[row_index]['TEKNISI']
            clicked_stokis = pivot_load.iloc[row_index]['STOKIS']
            
            tech_data_full_filtered = df_stock[
                (df_stock['TEKNISI'] == clicked_technician) & 
                (df_stock['STOKIS'] == clicked_stokis)
            ].copy()
            
            show_technician_popup(clicked_technician, clicked_stokis, tech_data_full_filtered)

    # --- TAB 2: PART Monitoring ---
    with tab_part_monitoring:
        col_hyo, col_ncr = st.columns(2, gap="large")
        for col_obj, machine in zip([col_hyo, col_ncr], ['HYOSUNG', 'NCR']):
            with col_obj:
                part_cols = ['NAMA PART'] + [c for c in df_part.columns if c.upper() in [s.upper() for s in active_stokis]]
                df_display = df_part[df_part['MESIN'].isin(['GENERAL', machine])][part_cols].copy()
                stokis_cols = [c for c in df_display.columns if c != 'NAMA PART']
                df_display[stokis_cols] = df_display[stokis_cols].apply(pd.to_numeric, errors='coerce').fillna(0).astype(int)
                df_display['Total'] = df_display[stokis_cols].sum(axis=1)
                total_stock = df_display['Total'].sum()
                pop_atm = len(df_stock_filtered[df_stock_filtered['MERK MESIN'] == machine])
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
                df_display.insert(0, 'No', range(1, len(df_display) + 1))
                numeric_sums = df_display.select_dtypes(include=['number']).sum().to_frame().T
                numeric_sums['No'] = None 
                numeric_sums['NAMA PART'] = "GRAND TOTAL"
                df_final = pd.concat([df_display, numeric_sums], ignore_index=True)
                styled_df = df_final.style.map(style_part_table, subset=stokis_cols + ['Total'])
                
                calc_height_part = (len(df_final) + 1) * 35 + 40
                st.markdown('<div class="table-container">', unsafe_allow_html=True)
                st.dataframe(styled_df, use_container_width=True, hide_index=True, height=calc_height_part)
                st.markdown('</div>', unsafe_allow_html=True)

except Exception as e:
    st.error(f"Gagal memuat dashboard. Detail: {e}")