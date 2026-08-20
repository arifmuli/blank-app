import re
import urllib.parse

import pandas as pd
import pydeck as pdk
import streamlit as st

# =====================================================
# 0. KONSTANTA
# =====================================================
SHEET_ID = "13yufz2g1L2qElu8l6PXZnz0slsxexhFhfBnG-4QcKDM"
GID_STOCKIEST = "467024836"
SHEET_PART = "Data Part"

LOGO_URL = "https://static.jalin.co.id/uploads/setting/logo-header_(1)101.webp"
BNI_LOGO = "https://upload.wikimedia.org/wikipedia/commons/f/f0/Bank_Negara_Indonesia_logo_%282004%29.svg"

KPI_RASIO = 20          # 1 teknisi : 20 ATM
STOK_TIPIS = 2          # <= 2 dianggap menipis

st.set_page_config(
    page_title="CPSP Strategic Hub — Regional",
    page_icon=LOGO_URL,
    layout="wide",
)

# =====================================================
# 1. IKON (inline SVG stroke — bukan emoji)
# =====================================================
def icon(path: str, size: int = 16, color: str = "currentColor", w: float = 1.7) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{w}" '
        f'stroke-linecap="round" stroke-linejoin="round">{path}</svg>'
    )

I_ATM   = '<rect x="3" y="4" width="18" height="14" rx="2"/><path d="M7 20h10M8 8h8M8 12h5"/>'
I_USER  = '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/>'
I_GAUGE = '<path d="M12 14 15.5 9"/><circle cx="12" cy="14" r="1.4" fill="currentColor"/><path d="M3.5 18a9 9 0 1 1 17 0"/>'
I_ALERT = '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4M12 17h.01"/>'
I_BOX   = '<path d="m7.5 4.3 9 5.2M21 16V8a2 2 0 0 0-1-1.7l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.7l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5M12 22V12"/>'
I_PIN   = '<path d="M20 10c0 4.9-8 12-8 12s-8-7.1-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>'
I_LIST  = '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>'
I_CHIP  = '<rect x="6" y="6" width="12" height="12" rx="1.5"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>'

# =====================================================
# 2. TEMA — biru batu + tinta laut, latar bertekstur titik
# =====================================================
# 2. TEMA — tinta laut di kiri, biru batu bertekstur di kanan
# =====================================================
st.markdown(
    """
    <style>
    :root{
      --ink:#0C1B2A;
      --ink-2:#3A4E66;
      --ink-3:#78899F;
      --line:#D6DFEA;
      --line-soft:#E7EDF4;
      --paper:#FFFFFF;
      --bg:#E9EEF5;
      --sea:#0B4F60;
      --sea-lit:#3E9DAF;
      --ok:#067647;
      --warn:#B54708;
      --bad:#B42318;
      --mono:ui-monospace,"JetBrains Mono","SF Mono",Menlo,Consolas,monospace;

      /* ikon tab sebagai mask CSS */
      --ico-users:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2'/><circle cx='9' cy='7' r='4'/><path d='M22 21v-2a4 4 0 0 0-3-3.87'/></svg>");
      --ico-box:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M21 16V8a2 2 0 0 0-1-1.7l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.7l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z'/><path d='m3.3 7 8.7 5 8.7-5M12 22V12'/></svg>");
    }

    /* ============ KANVAS ============ */
    .stApp{
      background-color:var(--bg);
      background-image:radial-gradient(circle at 1px 1px,#CFDAE7 1px,transparent 0);
      background-size:24px 24px;
    }
    /* toolbar Streamlit dibuat melayang supaya judul tidak tertutup */
    [data-testid="stHeader"]{background:transparent;height:0;}
    [data-testid="stToolbar"]{right:12px;top:8px;}
    .block-container{padding-top:4.2rem;padding-bottom:3.5rem;max-width:1500px;}

    /* ============ SIDEBAR ============ */
    [data-testid="stSidebar"]{
      width:262px!important;min-width:262px!important;
      border-right:none;
      background:linear-gradient(168deg,#0C2331 0%,#0B4F60 58%,#0A3A48 100%);
    }
    [data-testid="stSidebar"]::after{     /* tekstur kisi diagonal tipis */
      content:"";position:absolute;inset:0;pointer-events:none;opacity:.55;
      background-image:linear-gradient(rgba(255,255,255,.045) 1px,transparent 1px),
                       linear-gradient(90deg,rgba(255,255,255,.045) 1px,transparent 1px);
      background-size:26px 26px;
    }
    [data-testid="stSidebar"] > div{position:relative;z-index:1;}
    [data-testid="stSidebarContent"]{padding:20px 16px;}

    /* kartu logo putih supaya wordmark tetap terbaca di atas tinta */
    .brand{background:#fff;border-radius:10px;padding:9px 12px 7px;
           width:150px;box-shadow:0 4px 14px rgba(4,26,34,.26);margin:0 0 8px;}
    .brand img{width:100%;display:block;}

    .slbl{font-family:var(--mono);font-size:9.5px;font-weight:700;
          color:var(--sea-lit);text-transform:uppercase;letter-spacing:.16em;
          margin:20px 0 7px;display:flex;align-items:center;gap:7px;}
    .slbl::after{content:"";flex:1;height:1px;background:rgba(255,255,255,.14);}

    /* teks & kontrol di dalam sidebar */
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] .stMarkdown p{color:#CFE1E8!important;font-size:12.5px;}
    [data-testid="stSidebar"] [data-baseweb="select"] > div{
      background:rgba(255,255,255,.96);border:none;border-radius:8px;font-size:13px;}
    [data-testid="stSidebar"] svg{fill:var(--sea-lit);}

    /* papan angka kecil di kaki sidebar */
    .sfoot{margin-top:26px;padding:13px 14px;border-radius:10px;
           background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.13);}
    .sfoot u{display:block;text-decoration:none;font-family:var(--mono);font-size:9px;
             color:var(--sea-lit);text-transform:uppercase;letter-spacing:.15em;}
    .sfoot b{font-family:var(--mono);font-size:20px;color:#fff;font-weight:700;
             letter-spacing:-.03em;}
    .sfoot span{display:block;font-size:10.5px;color:rgba(207,225,232,.7);margin-top:3px;}

    /* ============ KEPALA HALAMAN ============ */
    .hdr{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;
         padding:0 0 12px;border-bottom:2.5px solid var(--sea);margin-bottom:20px;}
    .hdr-t{font-size:23px;font-weight:800;color:var(--ink);letter-spacing:-.028em;line-height:1;}
    .hdr-s{font-family:var(--mono);font-size:10.5px;color:var(--ink-3);
           text-transform:uppercase;letter-spacing:.16em;margin-top:7px;}
    .hdr-r{display:flex;align-items:center;gap:9px;background:var(--paper);
           border:1px solid var(--line);border-radius:8px;padding:6px 13px 6px 10px;
           box-shadow:0 1px 2px rgba(12,27,42,.05);}
    .hdr-r img{height:16px;}
    .hdr-r span{font-family:var(--mono);font-size:11.5px;font-weight:700;
                color:var(--sea);letter-spacing:.05em;}

    /* ============ STRIP KPI ============ */
    .strip{display:grid;background:var(--paper);border:1px solid var(--line);
           border-radius:11px;overflow:hidden;margin-bottom:18px;
           box-shadow:0 1px 3px rgba(12,27,42,.06);}
    .k4{grid-template-columns:repeat(4,1fr);}
    .k3{grid-template-columns:repeat(3,1fr);}
    .cell{padding:13px 17px 14px;border-left:1px solid var(--line-soft);position:relative;}
    .cell:first-child{border-left:none;}
    .cell::before{content:"";position:absolute;top:0;left:0;right:0;height:2.5px;
                  background:var(--accent,transparent);}
    .ctop{display:flex;align-items:center;gap:6px;color:var(--ink-3);margin-bottom:7px;}
    .ctop b{font-family:var(--mono);font-size:9.5px;font-weight:700;
            text-transform:uppercase;letter-spacing:.14em;}
    .cval{font-family:var(--mono);font-size:26px;font-weight:700;color:var(--ink);
          line-height:1;letter-spacing:-.035em;}
    .cval small{font-size:11.5px;font-weight:600;color:var(--ink-3);
                margin-left:5px;letter-spacing:0;}
    .cnote{font-size:11px;color:var(--ink-3);margin-top:6px;line-height:1.3;}

    .meter{height:4px;border-radius:2px;background:#E3E9F1;margin-top:9px;overflow:hidden;}
    .meter i{display:block;height:100%;border-radius:2px;}
    .mcap{display:flex;justify-content:space-between;font-family:var(--mono);
          font-size:9px;color:var(--ink-3);margin-top:4px;letter-spacing:.08em;}

    /* ============ JUDUL BAGIAN ============ */
    .sec{display:flex;align-items:center;gap:8px;color:var(--ink);margin:2px 0 9px;}
    .sec b{font-size:13px;font-weight:700;letter-spacing:-.01em;}
    .sec em{font-family:var(--mono);font-style:normal;font-size:10px;color:var(--ink-3);
            letter-spacing:.11em;text-transform:uppercase;margin-left:3px;}

    /* ============ TABEL ============ */
    [data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:11px;
                                overflow:hidden;box-shadow:0 1px 3px rgba(12,27,42,.06);}
    [data-testid="stDataFrame"] *{font-size:12.5px;}

    /* ============ TAB — pil dengan ikon CSS mask ============ */
    .stTabs [data-baseweb="tab-list"]{gap:8px;border-bottom:none;
      background:rgba(11,79,96,.06);padding:5px;border-radius:11px;
      display:inline-flex;margin-bottom:16px;}
    .stTabs [data-baseweb="tab-highlight"],
    .stTabs [data-baseweb="tab-border"]{display:none;}
    .stTabs [data-baseweb="tab"]{
      position:relative;height:36px;padding:0 17px 0 39px;border-radius:8px;
      font-size:12.5px;font-weight:650;color:var(--ink-2);
      transition:background .16s ease,color .16s ease;}
    .stTabs [data-baseweb="tab"]::before{
      content:"";position:absolute;left:16px;top:50%;transform:translateY(-50%);
      width:16px;height:16px;background-color:currentColor;
      -webkit-mask-repeat:no-repeat;mask-repeat:no-repeat;
      -webkit-mask-size:contain;mask-size:contain;}
    .stTabs [data-baseweb="tab"]:nth-of-type(1)::before{
      -webkit-mask-image:var(--ico-users);mask-image:var(--ico-users);}
    .stTabs [data-baseweb="tab"]:nth-of-type(2)::before{
      -webkit-mask-image:var(--ico-box);mask-image:var(--ico-box);}
    .stTabs [data-baseweb="tab"]:hover{background:rgba(11,79,96,.08);color:var(--sea);}
    .stTabs [aria-selected="true"]{background:var(--paper);color:var(--sea);
      box-shadow:0 1px 3px rgba(12,27,42,.14);}

    /* ============ DIALOG ============ */
    div[data-testid="stDialog"] > div,
    div[role="dialog"]{border-radius:16px!important;overflow:hidden!important;
      box-shadow:0 24px 60px rgba(6,22,30,.32)!important;border:none!important;}
    div[data-testid="stDialog"] h2,
    div[role="dialog"] h2{font-size:17px!important;font-weight:800!important;
      letter-spacing:-.02em;color:var(--ink)!important;}

    /* kartu KPI di kepala dialog */
    .fgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(118px,1fr));
           gap:9px;margin:4px 0 18px;}
    .fcard{background:linear-gradient(180deg,#FCFDFF 0%,#F1F6FA 100%);
           border:1px solid var(--line-soft);border-radius:11px;
           padding:11px 13px 12px 15px;position:relative;overflow:hidden;
           box-shadow:0 1px 2px rgba(12,27,42,.05);}
    .fcard::before{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;
                   background:var(--accent,var(--sea));}
    .fc-top{display:flex;align-items:center;gap:6px;color:var(--ink-3);margin-bottom:8px;}
    .fc-top b{font-family:var(--mono);font-size:8.5px;font-weight:700;
              text-transform:uppercase;letter-spacing:.15em;}
    .fc-val{font-size:14px;font-weight:700;color:var(--ink);line-height:1.15;
            letter-spacing:-.01em;}
    .fc-val.num{font-family:var(--mono);font-size:23px;letter-spacing:-.035em;line-height:1;}

    /* ============ LEGENDA ============ */
    .lg{display:flex;flex-wrap:wrap;gap:14px;font-size:11px;color:var(--ink-2);margin:0 0 9px;}
    .lg i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:6px;
          vertical-align:middle;border:1px solid rgba(12,27,42,.12);}
    .lg .dot{border-radius:50%;border:1.5px solid #fff;box-shadow:0 0 0 1px rgba(12,27,42,.15);}
    </style>
    """,
    unsafe_allow_html=True,
)

# =====================================================
# 3. PEMUAT DATA
# =====================================================
def _clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = (
        pd.Index(df.columns)
        .astype(str)
        .str.replace("\u00a0", " ", regex=False)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )
    return df


def _to_number(s: pd.Series) -> pd.Series:
    return pd.to_numeric(
        s.astype(str).str.strip().str.replace(",", ".", regex=False), errors="coerce"
    )


@st.cache_data(ttl=60, show_spinner=False)
def load_all_data():
    base = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&headers=1"
    df_stock = _clean_columns(pd.read_csv(f"{base}&gid={GID_STOCKIEST}"))
    df_part = _clean_columns(pd.read_csv(f"{base}&sheet={urllib.parse.quote(SHEET_PART)}"))

    # Sheet Data Part punya blok kolom stokis yang terduplikasi.
    # Pandas menamainya SUBANG.1 dsb — dibuang agar Total tidak dihitung dua kali.
    drop = [
        c for c in df_part.columns
        if re.search(r"\.\d+$", c) or c.upper().startswith(("GRAND TOTAL", "UNNAMED"))
    ]
    df_part = df_part.drop(columns=drop)
    df_part["MESIN"] = df_part["MESIN"].ffill().astype(str).str.upper().str.strip()

    for col in ["Latitude", "Longitude", "ATM Latitude", "ATM Longitude"]:
        df_stock[col] = _to_number(df_stock[col]) if col in df_stock.columns else pd.NA

    for col in ["TEKNISI", "STOKIS", "REGION KANWIL", "MERK MESIN"]:
        if col in df_stock.columns:
            df_stock[col] = (
                df_stock[col].astype(str).str.strip()
                .replace(["nan", "None", "-", "", "#N/A", "#ERROR!"], pd.NA)
            )

    return df_stock, df_part


# =====================================================
# 4. KOMPONEN TAMPILAN
# =====================================================
def page_header(title: str, kicker: str, region: str):
    st.markdown(
        f'<div class="hdr"><div><div class="hdr-t">{title}</div>'
        f'<div class="hdr-s">{kicker}</div></div>'
        f'<div class="hdr-r"><img src="{BNI_LOGO}"><span>{region}</span></div></div>',
        unsafe_allow_html=True,
    )


def cell(ico: str, label: str, value, note: str = "", accent: str = "", suffix: str = "") -> str:
    tail = f"<small>{suffix}</small>" if suffix else ""
    sub = f'<div class="cnote">{note}</div>' if note else ""
    return (
        f'<div class="cell" style="--accent:{accent}">'
        f'<div class="ctop">{icon(ico, 14)}<b>{label}</b></div>'
        f'<div class="cval">{value}{tail}</div>{sub}</div>'
    )


def meter(ico: str, label: str, ratio: float, accent: str) -> str:
    pct = min(ratio / KPI_RASIO * 100, 100)
    return (
        f'<div class="cell" style="--accent:{accent}">'
        f'<div class="ctop">{icon(ico, 14)}<b>{label}</b></div>'
        f'<div class="cval">{ratio:.1f}<small>ATM / teknisi</small></div>'
        f'<div class="meter"><i style="width:{pct:.1f}%;background:{accent}"></i></div>'
        f'<div class="mcap"><span>0</span><span>AMBANG {KPI_RASIO}</span></div></div>'
    )


def section(ico: str, title: str, meta: str = ""):
    tail = f"<em>{meta}</em>" if meta else ""
    st.markdown(f'<div class="sec">{icon(ico)}<b>{title}</b>{tail}</div>', unsafe_allow_html=True)


def number_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Nomor urut ditaruh di indeks, bukan kolom biasa.

    Kolom indeks dirender jauh lebih sempit oleh Streamlit daripada
    kolom angka biasa, jadi tidak memakan lebar tabel.
    """
    out = df.reset_index(drop=True).copy()
    out.index = pd.RangeIndex(1, len(out) + 1, name="No")
    return out


NO_COL = {"_index": st.column_config.Column("No")}


# --- pewarnaan sel stok: nol = merah, tipis = kuning, aman = hijau ---
def tint(v):
    try:
        n = float(v)
    except (TypeError, ValueError):
        return ""
    if n <= 0:
        return "background-color:#FEF0EF;color:#B42318;font-weight:700;"
    if n <= STOK_TIPIS:
        return "background-color:#FFF7EC;color:#B54708;font-weight:600;"
    return "background-color:#EDF9F2;color:#067647;font-weight:600;"


def build_map(data: pd.DataFrame):
    atm = data.dropna(subset=["ATM Latitude", "ATM Longitude"]).rename(
        columns={"ATM Latitude": "lat", "ATM Longitude": "lon"}
    )
    if atm.empty:
        return None

    layers = []
    stok = data.dropna(subset=["Latitude", "Longitude"])

    if not stok.empty:
        s_lat, s_lon = float(stok.iloc[0]["Latitude"]), float(stok.iloc[0]["Longitude"])
        layers.append(
            pdk.Layer(
                "LineLayer",
                atm.assign(s_lat=s_lat, s_lon=s_lon),
                get_source_position="[s_lon, s_lat]",
                get_target_position="[lon, lat]",
                get_color=[11, 79, 96, 60],
                get_width=1,
            )
        )

    layers.append(
        pdk.Layer(
            "ScatterplotLayer", atm, pickable=True, opacity=0.9,
            stroked=True, filled=True, radius_min_pixels=8, radius_max_pixels=26,
            line_width_min_pixels=1.5, get_position="[lon, lat]",
            get_fill_color=[217, 45, 32], get_line_color=[255, 255, 255],
        )
    )

    if not stok.empty:
        layers.append(
            pdk.Layer(
                "ScatterplotLayer",
                pd.DataFrame([{"lat": s_lat, "lon": s_lon}]),
                pickable=False, opacity=1, stroked=True, filled=True,
                radius_min_pixels=13, line_width_min_pixels=3,
                get_position="[lon, lat]",
                get_fill_color=[11, 79, 96], get_line_color=[255, 255, 255],
            )
        )

    return pdk.Deck(
        layers=layers,
        initial_view_state=pdk.ViewState(
            latitude=float(atm["lat"].mean()),
            longitude=float(atm["lon"].mean()),
            zoom=9, pitch=0,
        ),
        map_style="light",
        tooltip={"text": "{ID MESIN}\n{ID LOKASI}"},
    )


# =====================================================
# 5. MODAL DETAIL TEKNISI
# =====================================================
@st.dialog("Kelolaan teknisi", width="large")
def technician_detail(teknisi: str, stokis: str, data: pd.DataFrame):
    merk = data["MERK MESIN"].value_counts() if "MERK MESIN" in data.columns else pd.Series(dtype=int)
    facts = [
        (I_USER, "Teknisi", teknisi, False, "var(--sea)"),
        (I_PIN, "Stokis", stokis, False, "var(--sea)"),
        (I_ATM, "Total unit", len(data), True,
         "var(--bad)" if len(data) > KPI_RASIO else "var(--ok)"),
        (I_CHIP, "Hyosung", int(merk.get("HYOSUNG", 0)), True, "var(--sea-lit)"),
        (I_CHIP, "NCR", int(merk.get("NCR", 0)), True, "var(--warn)"),
    ]
    st.markdown(
        '<div class="fgrid">'
        + "".join(
            f'<div class="fcard" style="--accent:{acc}">'
            f'<div class="fc-top">{icon(ico, 13)}<b>{label}</b></div>'
            f'<div class="fc-val{" num" if num else ""}">{value}</div></div>'
            for ico, label, value, num, acc in facts
        )
        + "</div>",
        unsafe_allow_html=True,
    )

    section(I_PIN, "Sebaran titik", "peta kelolaan")
    st.markdown(
        '<div class="lg">'
        '<span><i class="dot" style="background:#0B4F60"></i>Pusat stokis</span>'
        '<span><i class="dot" style="background:#D92D20"></i>Titik ATM</span>'
        '<span>Garis tipis = jangkauan dari stokis ke titik</span></div>',
        unsafe_allow_html=True,
    )
    deck = build_map(data)
    if deck:
        st.pydeck_chart(deck, height=330)
    else:
        st.info("Koordinat ATM belum terisi untuk teknisi ini.")

    st.write("")
    section(I_LIST, "Rincian unit")
    cols = [
        "ID MESIN", "ID LOKASI", "MERK MESIN", "TYPE MESIN", "REGION KANWIL",
        "SPV TIER UG", "SERVICE POINT", "STOKIS", "REPAIR CENTER", "WILAYAH MAPPING",
        "Latitude", "Longitude", "ATM Latitude", "ATM Longitude",
    ]
    st.dataframe(
        number_rows(data[[c for c in cols if c in data.columns]]),
        width="stretch", hide_index=False, height=260,
        column_config=NO_COL,
    )


# =====================================================
# 6. HALAMAN
# =====================================================
try:
    df_stock, df_part = load_all_data()

    with st.sidebar:
        st.markdown(
            f'<div class="brand"><img src="{LOGO_URL}"></div>', unsafe_allow_html=True
        )
        st.markdown('<div class="slbl">Region kanwil</div>', unsafe_allow_html=True)
        regions = sorted(df_stock["REGION KANWIL"].dropna().unique())
        region = st.selectbox("Region kanwil", regions, label_visibility="collapsed")

        st.markdown('<div class="slbl">Saringan</div>', unsafe_allow_html=True)
        only_overload = st.toggle("Hanya teknisi overload", value=False)
        only_thin = st.toggle("Hanya part menipis", value=False,
                              help=f"Part dengan total {STOK_TIPIS} unit atau kurang")

    scope = df_stock[df_stock["REGION KANWIL"] == region].copy()
    active_stokis = [s.upper() for s in scope["STOKIS"].dropna().unique()]

    with st.sidebar:
        st.markdown(
            f'<div class="sfoot"><u>Cakupan region</u><b>{len(scope):,}</b>'
            f'<span>unit ATM · {len(active_stokis)} stokis</span></div>'.replace(",", "."),
            unsafe_allow_html=True,
        )

    page_header("Dashboard Teknisi & Part", "Beban teknisi & kesiapan sparepart", region)

    tab_tek, tab_part = st.tabs(["Beban teknisi", "Stok sparepart"])

    # ---------------- TAB 1: BEBAN TEKNISI ----------------
    with tab_tek:
        valid = scope.dropna(subset=["TEKNISI"])
        load = (
            valid.groupby(["STOKIS", "TEKNISI", "MERK MESIN"])
            .size().unstack(fill_value=0).reset_index()
        )
        merk_cols = [c for c in ["HYOSUNG", "NCR"] if c in load.columns]
        load["Total"] = load[merk_cols].sum(axis=1) if merk_cols else 0
        load["Status"] = load["Total"].apply(lambda x: "Ideal" if x <= KPI_RASIO else "Overload")

        total_atm = len(scope)
        total_tek = int(load["TEKNISI"].nunique())
        ratio = total_atm / total_tek if total_tek else 0
        overload = int((load["Total"] > KPI_RASIO).sum())
        accent = "var(--ok)" if ratio <= KPI_RASIO else "var(--bad)"

        st.markdown(
            '<div class="strip k4">'
            + cell(I_ATM, "ATM kelolaan", f"{total_atm:,}".replace(",", "."),
                   f"Region {region}", "var(--sea)")
            + cell(I_USER, "Teknisi aktif", total_tek,
                   f"Tersebar di {len(active_stokis)} stokis", "var(--sea)")
            + meter(I_GAUGE, "Rasio beban", ratio, accent)
            + cell(I_ALERT, "Perlu ditinjau", overload,
                   "Teknisi di atas ambang" if overload else "Semua dalam ambang",
                   "var(--warn)" if overload else "var(--ok)")
            + "</div>",
            unsafe_allow_html=True,
        )

        table = load[load["Total"] > KPI_RASIO] if only_overload else load
        table = table.sort_values("Total", ascending=False).reset_index(drop=True)

        section(I_USER, "Beban per teknisi", f"{len(table)} baris · ambang {KPI_RASIO} unit")

        if table.empty:
            st.info("Tidak ada teknisi yang melewati ambang di region ini.")
        else:
            shown = number_rows(table[["TEKNISI", "STOKIS", *merk_cols, "Total", "Status"]])
            event = st.dataframe(
                shown, width="stretch", hide_index=False,
                on_select="rerun", selection_mode="single-row",
                height=min((len(shown) + 1) * 35 + 45, 620),
                column_config={
                    **NO_COL,
                    "TEKNISI": st.column_config.TextColumn("Teknisi", width="medium"),
                    "STOKIS": st.column_config.TextColumn("Stokis", width="small"),
                    "Total": st.column_config.ProgressColumn(
                        "Beban", format="%d", min_value=0,
                        max_value=int(max(shown["Total"].max(), KPI_RASIO)),
                    ),
                    "Status": st.column_config.TextColumn("Status", width="small"),
                },
            )
            st.caption("Pilih satu baris untuk membuka peta dan rincian unitnya.")

            rows = event.get("selection", {}).get("rows", [])
            if rows:
                pick = table.iloc[rows[0]]
                detail = df_stock[
                    (df_stock["TEKNISI"] == pick["TEKNISI"])
                    & (df_stock["STOKIS"] == pick["STOKIS"])
                ].copy()
                technician_detail(pick["TEKNISI"], pick["STOKIS"], detail)

    # ---------------- TAB 2: STOK SPAREPART ----------------
    with tab_part:
        stok_cols = [c for c in df_part.columns if c.upper() in active_stokis]

        if not stok_cols:
            st.warning(
                f"Tidak ada kolom stokis region {region} di sheet Data Part. "
                f"Stokis yang dicari: {', '.join(sorted(active_stokis))}."
            )
        else:
            st.markdown(
                '<div class="lg">'
                '<span><i style="background:#FEF0EF;border-color:#F3B5B0"></i>Kosong</span>'
                f'<span><i style="background:#FFF7EC;border-color:#F5CD93"></i>Menipis (≤ {STOK_TIPIS})</span>'
                '<span><i style="background:#EDF9F2;border-color:#A6E0C0"></i>Aman</span>'
                '<span>Kolom = stokis di region ini</span></div>',
                unsafe_allow_html=True,
            )

            for machine in ["HYOSUNG", "NCR"]:
                view = df_part[
                    df_part["MESIN"].str.contains("GENERAL", na=False)
                    | df_part["MESIN"].str.contains(machine, na=False)
                ][["NAMA PART"] + stok_cols].copy()

                view[stok_cols] = (
                    view[stok_cols].apply(pd.to_numeric, errors="coerce").fillna(0).astype(int)
                )
                view["Total"] = view[stok_cols].sum(axis=1)
                view = view.sort_values("Total").reset_index(drop=True)

                stock_sum = int(view["Total"].sum())
                population = int((scope["MERK MESIN"] == machine).sum())
                kosong = int((view["Total"] == 0).sum())
                tipis = int((view["Total"] <= STOK_TIPIS).sum())
                coverage = stock_sum / population if population else 0

                st.markdown(
                    '<div class="strip k3">'
                    + cell(I_CHIP, f"Populasi {machine}", population,
                           "unit ATM di region ini", "var(--sea)")
                    + cell(I_BOX, "Part tersedia", stock_sum,
                           f"{coverage:.2f} part per unit ATM", "var(--ok)")
                    + cell(I_ALERT, "Part menipis", tipis,
                           f"{kosong} di antaranya kosong" if kosong else "Tidak ada yang kosong",
                           "var(--bad)" if kosong else "var(--warn)" if tipis else "var(--ok)")
                    + "</div>",
                    unsafe_allow_html=True,
                )

                shown = view[view["Total"] <= STOK_TIPIS] if only_thin else view
                section(I_BOX, f"Sparepart {machine.title()}",
                        f"{len(shown)} part · urut dari stok paling tipis")

                if shown.empty:
                    st.info(f"Semua part {machine.title()} punya stok di atas {STOK_TIPIS} unit.")
                else:
                    numbered = number_rows(shown)
                    styler = (
                        numbered.style
                        .map(tint, subset=stok_cols + ["Total"])
                        .set_properties(subset=["NAMA PART"], **{"font-weight": "600"})
                    )
                    st.dataframe(
                        styler, width="stretch", hide_index=False,
                        height=min((len(numbered) + 1) * 35 + 42, 620),
                        column_config={
                            **NO_COL,
                            "NAMA PART": st.column_config.TextColumn("Nama part", width="large"),
                        },
                    )
                    st.caption(
                        f"Grand total {machine.title()}: {stock_sum} unit part "
                        f"untuk {population} mesin."
                    )
                st.write("")

except Exception as exc:  # noqa: BLE001
    st.error(f"Dashboard tidak bisa dimuat. Rincian: {exc}")
    st.caption(
        "Cek dua hal: sheet dibagikan sebagai Anyone with the link → Viewer, "
        "dan tab Data Part masih bernama persis seperti itu."
    )