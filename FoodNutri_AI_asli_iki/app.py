"""
FoodNutri AI — app.py
Antarmuka utama Streamlit dengan desain Rivora-style:
dark green hero, kartu bersih, metric cards, grafik, riwayat, dan analisis LLM.
"""

import os
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from hero_visual import HERO_CSS, hero_visual_html
from PIL import Image

from detector import draw_boxes, load_model, prepare_image, run_detection
from llm_advisor import get_nutrition_advice
from nutrition_matcher import (
    ACUAN_HARIAN, CATEGORIES, build_insights, foods_in_category,
    load_nutrition_data, match_and_calculate, sum_totals,
)

# ─── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FoodNutri AI — Deteksi Makanan & Analisis Gizi",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── Full Custom CSS — Rivora Fresh style ─────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --gd: #0B2617;
    --gm: #163E29;
    --ga: #2E8B57;
    --gb: #4CAF7D;
    --gb-light: #6CD49E;
    --gl: #DCF2E5;
    --cream: #F4F7F3;
    --td: #0D2B1A;
    --tm: #2B543B;
    --tx: #627F6B;
    --bd: #DCE8E0;
}

html { scroll-behavior: smooth; }
html, body, [class*="css"], .stApp {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}
.stApp { background: var(--cream) !important; color: var(--td); }

/* ── Hide default Streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 0 !important; padding-bottom: 2rem !important; max-width: 1160px; }

/* ── NAVBAR ── */
.fn-nav {
    background: rgba(11, 38, 23, 0.94);
    backdrop-filter: blur(12px);
    border-bottom: 1px solid rgba(76, 175, 125, 0.16);
    padding: 0 2rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
    height: 62px;
    margin: -1rem -1rem 0 -1rem;
    position: sticky;
    top: 0;
    z-index: 999;
}
.fn-logo {
    display: flex;
    align-items: center;
    gap: 10px;
    text-decoration: none;
}
.fn-logo-icon {
    width: 34px; height: 34px;
    background: linear-gradient(135deg, #4CAF7D, #389968);
    border-radius: 9px;
    display: flex; align-items: center; justify-content: center;
    font-weight: 800; font-size: 13px;
    color: #0B2617;
    box-shadow: 0 4px 12px rgba(76,175,125,0.28);
}
.fn-logo-text { color: white; font-weight: 800; font-size: 1.02rem; letter-spacing: -0.02em; }
.fn-nav-links { display: flex; gap: 1.65rem; align-items: center; }
.fn-nav-links a {
    color: rgba(255,255,255,0.72);
    text-decoration: none;
    font-size: 0.86rem;
    font-weight: 600;
    padding: 0.3rem 0;
    border-bottom: 2px solid transparent;
    transition: all 0.15s;
}
.fn-nav-links a:hover, .fn-nav-links a.active {
    color: white;
    border-bottom-color: #4CAF7D;
}
.fn-nav-cta {
    background: #4CAF7D;
    color: #0B2617 !important;
    text-decoration: none !important;
    border-radius: 9px;
    padding: 0.48rem 1.05rem;
    font-size: 0.82rem;
    font-weight: 700;
    transition: all 0.15s;
}
.fn-nav-cta:hover { background: #6CD49E; }

/* ── HERO ── */
.fn-hero {
    background:
        radial-gradient(circle at 82% 25%, rgba(76,175,125,0.16), transparent 48%),
        radial-gradient(circle at 12% 85%, rgba(46,139,87,0.20), transparent 45%),
        #0B2617;
    padding: 3.2rem 2.2rem 2.8rem;
    margin: 0 -1rem 0;
    display: grid;
    grid-template-columns: 1.1fr 0.9fr;
    align-items: center;
    gap: 2.2rem;
}
.fn-hero-eyebrow {
    display: inline-flex; align-items: center; gap: 7px;
    background: rgba(76,175,125,0.14);
    border: 1px solid rgba(76,175,125,0.32);
    border-radius: 999px;
    padding: 5px 13px;
    font-size: 0.72rem; font-weight: 700;
    color: #6CD49E;
    margin-bottom: 1rem;
}
.fn-dot-pulse {
    width: 7px; height: 7px; background: #4CAF7D; border-radius: 50%;
    display: inline-block; animation: fnPulse 2s infinite;
}
@keyframes fnPulse { 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:.4;transform:scale(.8)} }
.fn-hero h1 {
    font-size: 2.65rem; font-weight: 800;
    color: white; line-height: 1.08;
    letter-spacing: -0.03em;
    margin-bottom: 0.85rem;
}
.fn-hero h1 em { color: #4CAF7D; font-style: normal; }
.fn-hero-sub {
    color: rgba(255,255,255,0.68);
    font-size: 0.9rem; line-height: 1.7;
    max-width: 440px;
    margin-bottom: 1.4rem;
}
.fn-hero-btns { display: flex; gap: 0.75rem; flex-wrap: wrap; margin-bottom: 1.65rem; }
.fn-hero-btn {
    display: inline-flex; align-items: center; gap: 7px;
    background: #4CAF7D; color: #0B2617 !important;
    border-radius: 11px; padding: 0.72rem 1.35rem;
    font-size: 0.88rem; font-weight: 700;
    text-decoration: none !important; transition: all 0.15s;
}
.fn-hero-btn:hover { background: #6CD49E; transform: translateY(-1px); }
.fn-hero-btn-outline {
    display: inline-flex; align-items: center; gap: 7px;
    background: rgba(255,255,255,0.05); color: white !important;
    border: 1.5px solid rgba(255,255,255,0.24);
    border-radius: 11px; padding: 0.72rem 1.25rem;
    font-size: 0.88rem; font-weight: 600;
    text-decoration: none !important; transition: all 0.15s;
}
.fn-hero-btn-outline:hover { background: rgba(255,255,255,0.12); border-color: rgba(255,255,255,0.55); }
.fn-hero-stats { display: flex; gap: 1.8rem; flex-wrap: wrap; }
.fn-hero-stat { border-left: 2px solid rgba(76,175,125,0.38); padding-left: 0.8rem; }
.fn-hero-stat .num { font-size: 1.35rem; font-weight: 800; color: white; line-height: 1.1; }
.fn-hero-stat .lbl { font-size: 0.7rem; color: rgba(255,255,255,0.5); margin-top: 2px; }

/* ── HERO SCANNER CARD ── */
.fn-scanner-card {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(76,175,125,0.26);
    border-radius: 20px;
    padding: 1rem;
    box-shadow: 0 22px 55px rgba(0,0,0,0.35);
}
.fn-scanner-top {
    display: flex; justify-content: space-between; align-items: center;
    font-size: 0.72rem; font-weight: 600; color: rgba(255,255,255,0.78);
    margin-bottom: 0.75rem;
}
.fn-scanner-badge {
    background: rgba(76,175,125,0.22); color: #6CD49E;
    padding: 2px 9px; border-radius: 999px; font-size: 0.66rem; font-weight: 700;
}
.fn-plate-stage {
    position: relative; height: 235px; border-radius: 14px;
    background: radial-gradient(circle at center, #1d4b31 0%, #0d2618 100%);
    border: 1px solid rgba(76,175,125,0.18); overflow: hidden;
}
.fn-plate {
    position: absolute; top: 50%; left: 50%; transform: translate(-50%,-50%);
    width: 165px; height: 165px; border-radius: 50%;
    background: radial-gradient(circle at 38% 35%, #2d6340, #173724);
    border: 3px solid rgba(76,175,125,0.2);
    box-shadow: 0 14px 36px rgba(0,0,0,0.45);
}
.fn-nasi { position:absolute;top:50%;left:50%;transform:translate(-56%,-55%);width:74px;height:44px;background:radial-gradient(ellipse,#f8ebd2,#e5cd94);border-radius:50% 50% 45% 45%; }
.fn-lauk { position:absolute;top:50%;left:50%;transform:translate(8%,-45%);width:52px;height:38px;background:radial-gradient(ellipse,#cb4335,#8e241b);border-radius:42% 58% 50% 50%; }
.fn-sayur { position:absolute;top:50%;left:50%;transform:translate(-40%,12%);width:48px;height:28px;background:radial-gradient(ellipse,#2ecc71,#1d8348);border-radius:50%; }
.fn-buah { position:absolute;top:50%;left:50%;transform:translate(16%,8%);width:30px;height:30px;background:radial-gradient(circle at 35% 30%,#f5b041,#d35400);border-radius:50%; }
.fn-float-chip {
    position: absolute; background: rgba(255,255,255,0.95);
    border-radius: 11px; padding: 6px 10px;
    display: flex; align-items: center; gap: 7px;
    box-shadow: 0 8px 22px rgba(0,0,0,0.22);
}
.fn-fc-1 { top: 12px; right: 12px; }
.fn-fc-2 { bottom: 12px; left: 12px; }
.fn-fc-3 { top: 12px; left: 12px; }
.fn-fc-v { font-size: 0.76rem; font-weight: 800; color: #0D2B1A; line-height: 1.1; }
.fn-fc-l { font-size: 0.58rem; color: #627F6B; }
.fn-scanner-foot {
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.5rem; margin-top: 0.75rem;
}
.fn-smini {
    background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.08);
    border-radius: 9px; padding: 0.45rem 0.55rem; text-align: center;
}
.fn-smini strong { display: block; color: white; font-size: 0.74rem; }
.fn-smini span { font-size: 0.62rem; color: rgba(255,255,255,0.52); }

/* ── TRUST BAR ── */
.fn-trust {
    background: #163E29;
    padding: 0.95rem 2rem;
    margin: 0 -1rem 1.8rem;
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 1rem;
    border-top: 1px solid rgba(255,255,255,0.06);
}
.fn-trust-item { display: flex; align-items: center; gap: 10px; }
.fn-trust-icon {
    width: 36px; height: 36px;
    background: rgba(76,175,125,0.16);
    border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    font-size: 16px; flex-shrink: 0;
}
.fn-trust-item strong { font-size: 0.8rem; font-weight: 700; color: white; display: block; }
.fn-trust-item span { font-size: 0.68rem; color: rgba(255,255,255,0.52); }

/* ── SECTION LABEL ── */
.fn-section-label {
    font-size: 1.05rem; font-weight: 800;
    color: #0D2B1A; letter-spacing: -0.015em;
    margin: 1.5rem 0 0.8rem;
}

/* ── INPUT TABS ── */
.stTabs [data-baseweb="tab-list"] {
    background: #DCE8E0;
    border-radius: 12px;
    padding: 4px;
    gap: 4px;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 9px !important;
    font-size: 0.85rem !important;
    font-weight: 700 !important;
    color: #627F6B !important;
    padding: 0.5rem 1.25rem !important;
}
.stTabs [aria-selected="true"] {
    background: white !important;
    color: #0D2B1A !important;
    box-shadow: 0 2px 8px rgba(13,43,26,0.08) !important;
}

/* ── FILE UPLOADER ── */
[data-testid="stFileUploader"] {
    border: 2px dashed #C7DDD0;
    border-radius: 16px;
    background: white;
    padding: 1rem;
    transition: border-color .15s;
}
[data-testid="stFileUploader"]:hover { border-color: #2E8B57; }

/* ── EXPANDER ── */
[data-testid="stExpander"] {
    background: white;
    border: 1px solid #DCE8E0;
    border-radius: 14px;
    overflow: hidden;
}

/* ── BUTTONS ── */
.stButton > button, .stDownloadButton > button {
    background: #0B2617;
    color: white;
    border: none;
    border-radius: 11px;
    font-weight: 700;
    font-size: 0.88rem;
    padding: 0.65rem 1.2rem;
    font-family: 'Plus Jakarta Sans', sans-serif;
    transition: all 0.15s;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    background: #163E29;
    color: white;
}

/* ── METRIC CARDS ── */
.fn-metric-card {
    background: white;
    border: 1px solid #DCE8E0;
    border-radius: 15px;
    padding: 1.1rem 1.2rem;
    position: relative;
    overflow: hidden;
    box-shadow: 0 2px 10px rgba(13,43,26,0.04);
}
.fn-metric-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3.5px;
    background: #4CAF7D;
}
.fn-metric-label { font-size: 0.68rem; font-weight: 700; color: #627F6B; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 0.3rem; }
.fn-metric-value { font-size: 1.8rem; font-weight: 800; color: #0D2B1A; line-height: 1; }
.fn-metric-unit { font-size: 0.72rem; color: #627F6B; margin-top: 3px; }
.fn-akg-bar { margin-top: 0.55rem; height: 4px; background: #F4F7F3; border-radius: 4px; overflow: hidden; }
.fn-akg-fill { height: 100%; background: #2E8B57; border-radius: 4px; }
.fn-akg-txt { font-size: 0.66rem; color: #627F6B; margin-top: 0.25rem; font-weight: 600; }

/* ── DATAFRAME ── */
[data-testid="stDataFrame"] {
    border: 1px solid #DCE8E0;
    border-radius: 14px;
    overflow: hidden;
}

/* ── LLM ADVICE CARD ── */
.fn-llm-card {
    background: linear-gradient(155deg, #0B2617, #113722);
    border-radius: 16px;
    padding: 1.55rem;
    color: white;
    box-shadow: 0 10px 28px rgba(13,43,26,0.12);
    margin-top: 0.75rem;
}
.fn-llm-eyebrow { font-size: 0.69rem; font-weight: 800; color: #6CD49E; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 0.35rem; }
.fn-llm-title { font-size: 1.02rem; font-weight: 800; color: white; margin-bottom: 0.9rem; }
.fn-llm-card p, .fn-llm-card li {
    color: rgba(255,255,255,0.82) !important;
    font-size: 0.84rem !important;
    line-height: 1.65 !important;
}
.fn-llm-card strong {
    color: #6CD49E !important;
}

/* ── CARA KERJA / BANNER ── */
.fn-hiw-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 1rem;
    margin: 1rem 0 1.5rem;
}
.fn-hiw-card {
    background: white;
    border: 1px solid #DCE8E0;
    border-radius: 16px;
    padding: 1.25rem;
}
.fn-hiw-num {
    display: inline-flex; width: 26px; height: 26px; border-radius: 8px;
    background: #DCF2E5; color: #0D2B1A; font-size: 0.76rem; font-weight: 800;
    align-items: center; justify-content: center; margin-bottom: 0.6rem;
}
.fn-hiw-card h4 { font-size: 0.92rem; font-weight: 800; color: #0D2B1A; margin-bottom: 0.3rem; }
.fn-hiw-card p { font-size: 0.78rem; color: #627F6B; line-height: 1.6; margin: 0; }

.fn-farm-banner {
    background: #0B2617;
    border-radius: 20px;
    padding: 2rem;
    margin: 1.5rem 0 0;
    display: grid;
    grid-template-columns: 1.2fr 1fr;
    gap: 2rem;
    align-items: center;
}
.fn-farm-banner h2 { font-size: 1.55rem; font-weight: 800; color: white; line-height: 1.18; margin-bottom: 0.6rem; }
.fn-farm-banner h2 em { color: #4CAF7D; font-style: normal; }
.fn-farm-banner p { font-size: 0.82rem; color: rgba(255,255,255,0.6); line-height: 1.65; }
.fn-farm-stats { display: flex; flex-direction: column; gap: 0.75rem; }
.fn-farm-stat { display: flex; align-items: center; gap: 10px; }
.fn-fstat-icon { width: 38px; height: 38px; background: rgba(76,175,125,0.16); border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 16px; flex-shrink: 0; }
.fn-fstat-num { font-size: 0.98rem; font-weight: 800; color: white; line-height: 1.1; }
.fn-fstat-lbl { font-size: 0.68rem; color: rgba(255,255,255,0.5); }

.fn-footer {
    background: #0B2617; border-radius: 16px; padding: 1.6rem 2rem;
    margin-top: 2rem; display: grid; grid-template-columns: 2fr 1fr 1fr 1fr; gap: 1.5rem;
}
.fn-footer a {
    display: block; color: rgba(255,255,255,0.52); text-decoration: none;
    font-size: 0.76rem; line-height: 1.85;
}
.fn-footer a:hover { color: white; }

@media (max-width: 900px) {
    .fn-hero, .fn-trust, .fn-hiw-grid, .fn-farm-banner, .fn-footer {
        grid-template-columns: 1fr !important;
    }
    .fn-nav-links { display: none; }
}

/* ── Foodeeza-inspired visual refresh ── */
:root{--gd:#123b25;--gm:#1d5634;--ga:#287b49;--gb:#4d9b63;--gb-light:#78ad70;--gl:#e5efdf;--cream:#fbf8f0;--td:#17251b;--tm:#38513d;--tx:#71806f;--bd:#e7e4d9}
.stApp{background:#fbf8f0!important;color:#17251b!important}
.block-container{max-width:1240px!important;padding-top:0!important}
.fn-nav{background:rgba(251,248,240,.96)!important;border-bottom:1px solid #e9e5d9!important;box-shadow:0 4px 20px rgba(27,54,32,.04)}
.fn-logo-icon{background:#174b2d!important;color:#fff!important;border-radius:50%!important}
.fn-logo-text{color:#174b2d!important;font-family:Georgia,serif!important;font-style:italic!important;font-size:1.35rem!important}
.fn-nav-links a{color:#465347!important}
.fn-nav-links a:hover,.fn-nav-links a.active{color:#174b2d!important;border-bottom-color:#4d9b63!important}
.fn-nav-cta,.fn-hero-btn{background:#174b2d!important;color:#fff!important;border-radius:999px!important}
.fn-nav-cta:hover,.fn-hero-btn:hover{background:#286b40!important}
.fn-hero{background:#fbf8f0!important;margin:0 -1rem!important;padding:3.7rem 2.4rem 3rem!important;grid-template-columns:1.05fr .95fr!important;gap:2.6rem!important}
.fn-hero h1{color:#17251b!important;font-family:Georgia,serif!important;font-weight:700!important;font-size:clamp(2.5rem,4vw,4rem)!important;letter-spacing:-.04em!important}
.fn-hero h1 em{color:#286b40!important}
.fn-hero-sub{color:#59665a!important}
.fn-hero-eyebrow{background:#e9f0e4!important;border-color:#d8e5d2!important;color:#286b40!important}
.fn-dot-pulse{background:#4d9b63!important}
.fn-hero-btn-outline{color:#174b2d!important;border-color:#9aab95!important;background:transparent!important;border-radius:999px!important}
.fn-hero-stat{border-left-color:#91ad84!important}
.fn-hero-stat .num{color:#174b2d!important}
.fn-hero-stat .lbl{color:#778373!important}
.fn-scanner-card{background:#174b2d!important;border-color:#d9e5d4!important;box-shadow:0 20px 50px rgba(21,64,37,.14)!important}
.fn-plate-stage{background:radial-gradient(circle at center,#386d43,#153b26)!important}
.fn-trust{background:#174b2d!important;border-radius:18px!important;margin:1rem 0 2rem!important}
.fn-trust-item strong,.fn-trust-item span{color:#fff!important}
.fn-section-label{color:#1b4b2d!important;font-family:Georgia,serif!important;font-size:1.45rem!important;font-weight:700!important}
.fn-metric-card,.fn-hiw-card{background:#fffdf8!important;border:1px solid #e9e5d9!important;border-radius:16px!important;box-shadow:0 8px 24px rgba(30,55,34,.05)!important}
.stButton>button,.stDownloadButton>button{background:#174b2d!important;color:#fff!important;border:1px solid #174b2d!important;border-radius:999px!important;font-weight:700!important}
.stButton>button:hover,.stDownloadButton>button:hover{background:#286b40!important;border-color:#286b40!important}
.stTextInput input,.stNumberInput input,.stSelectbox>div>div,.stFileUploader section{border-radius:12px!important}
[data-testid="stTabs"] button[aria-selected="true"]{color:#174b2d!important;border-bottom-color:#4d9b63!important}
.fn-farm-banner,.fn-footer{background:#174b2d!important;border-radius:18px!important}
@media(max-width:800px){.fn-hero{grid-template-columns:1fr!important;padding:2.4rem 1.2rem!important}.fn-scanner-card{margin-top:1rem}.fn-nav{padding:0 1rem!important}.fn-nav-links{gap:.65rem!important}}

</style>
""", unsafe_allow_html=True)

# ─── Load resources ───────────────────────────────────────────────────────────
model = load_model()
nutrition_df = load_nutrition_data()
dataset_count = int((nutrition_df["jenis"] != "kategori").sum()) if nutrition_df is not None else 0
nutrient_available = (nutrition_df.iloc[0]["nutrient_availability"] if nutrition_df is not None and len(nutrition_df) else {})

# ─── Session state ────────────────────────────────────────────────────────────
for key, default in {
    "detections": [],
    "annotated_image": None,
    "original_image": None,
    "manual_items": [],
    "item_portions": {},
    "item_overrides": {},
    "edit_version": 0,
    "ai_advice": None,
    "history": [],
    "uploader_version": 0,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ─── NAVBAR ───────────────────────────────────────────────────────────────────
st.markdown(f"""
<div id="beranda"></div>
<div class="fn-nav">
  <a class="fn-logo" href="#beranda">
    <div class="fn-logo-icon">FN</div>
    <span class="fn-logo-text">FoodNutri AI</span>
  </a>
  <div class="fn-nav-links">
    <a href="#beranda" class="active">Beranda</a>
    <a href="#analisis">Analisis</a>
    <a href="#dataset">Dataset ({dataset_count})</a>
    <a href="#riwayat">Riwayat</a>
    <a href="#tentang">Tentang</a>
  </div>
  <a class="fn-nav-cta" href="#analisis">Mulai Analisis →</a>
</div>
""", unsafe_allow_html=True)

# ─── HERO ─────────────────────────────────────────────────────────────────────
st.markdown("<style>" + HERO_CSS + "</style>", unsafe_allow_html=True)
st.markdown(f"""
<div class="fn-hero">
  <div>
    <div class="fn-hero-eyebrow"><span class="fn-dot-pulse"></span> YOLO11n + Dataset Gizi Lokal + Gemini AI</div>
    <h1>Ketahui Gizi<br><em>Makananmu</em><br>Seketika.</h1>
    <p class="fn-hero-sub">Foto makananmu, YOLO11n mendeteksi objek secara real-time, lalu dataset lokal dan Gemini AI menganalisis kandungan gizi serta memberi saran personal.</p>
    <div class="fn-hero-btns">
      <a class="fn-hero-btn" href="#analisis">📷 Analisis Sekarang →</a>
      <a class="fn-hero-btn-outline" href="#cara-kerja">Lihat Cara Kerja</a>
    </div>
    <div class="fn-hero-stats">
      <div class="fn-hero-stat"><div class="num">5</div><div class="lbl">Kategori YOLO</div></div>
      <div class="fn-hero-stat"><div class="num">{dataset_count}</div><div class="lbl">Item Dataset Lokal</div></div>
      <div class="fn-hero-stat"><div class="num">AI</div><div class="lbl">Saran Personal</div></div>
    </div>
  </div>
  {hero_visual_html()}
</div>
""", unsafe_allow_html=True)

# ─── TRUST BAR ────────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="fn-trust">
  <div class="fn-trust-item"><div class="fn-trust-icon">📸</div><div><strong>Foto & Kamera HP</strong><span>Upload atau ambil langsung</span></div></div>
  <div class="fn-trust-item"><div class="fn-trust-icon">🎯</div><div><strong>Deteksi YOLO11n</strong><span>Real-time, 5 kategori</span></div></div>
  <div class="fn-trust-item"><div class="fn-trust-icon">📊</div><div><strong>Dataset Lokal</strong><span>{dataset_count} item gizi Indonesia</span></div></div>
  <div class="fn-trust-item"><div class="fn-trust-icon">🤖</div><div><strong>Saran Gemini AI</strong><span>Evaluasi & rekomendasi</span></div></div>
</div>
""", unsafe_allow_html=True)

# ─── INPUT SECTION ────────────────────────────────────────────────────────────
st.markdown('<div id="analisis"></div>', unsafe_allow_html=True)
st.markdown('<div class="fn-section-label">📷 Input Gambar Makanan</div>', unsafe_allow_html=True)

tab_upload, tab_cam = st.tabs(["📁  Unggah Foto", "📷  Kamera HP"])
uploaded_image = None
uploader_v = st.session_state.uploader_version

with tab_upload:
    uploaded_file = st.file_uploader(
        "Pilih gambar makanan (JPG, JPEG, PNG, WEBP)",
        type=["jpg", "jpeg", "png", "webp"],
        label_visibility="collapsed",
        key=f"file_uploader_{uploader_v}",
    )
    if uploaded_file:
        try:
            uploaded_image = prepare_image(Image.open(uploaded_file))
            st.image(uploaded_image, caption="Pratinjau foto yang dipilih", width=360)
        except Exception:
            st.error("File gambar tidak dapat dibaca. Pastikan format valid.")

with tab_cam:
    cam_photo = st.camera_input(
        "Ambil foto makanan",
        label_visibility="collapsed",
        key=f"camera_input_{uploader_v}",
    )
    if cam_photo:
        try:
            uploaded_image = prepare_image(Image.open(cam_photo))
        except Exception:
            st.error("Tidak dapat membaca foto dari kamera.")

# ─── SETTINGS ─────────────────────────────────────────────────────────────────
with st.expander("⚙️  Pengaturan Deteksi & Porsi"):
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        conf_threshold = st.slider(
            "Confidence Threshold", 0.05, 0.90, 0.25, 0.05,
            help="Semakin rendah → lebih banyak objek terdeteksi (tapi lebih banyak salah deteksi).",
        )
        iou_threshold = st.slider(
            "IoU NMS", 0.30, 0.90, 0.60, 0.05,
            help="Semakin tinggi → kotak yang saling tumpang tindih lebih banyak dipertahankan (makanan berdempetan).",
        )
        portion_label = st.selectbox(
            "Estimasi Porsi Global",
            ["0.5× — Kecil", "1.0× — Sedang", "1.5× — Besar"],
            index=1,
        )
        portion_multiplier = float(portion_label.split("×")[0])
    with col_s2:
        detect_mode = st.radio(
            "Mode deteksi",
            ["Teliti (multi-skala, objek lebih banyak)", "Cepat (1 kali proses)"],
            index=0,
        )
        imgsz = st.select_slider("Resolusi inferensi", options=[640, 960, 1280], value=640)
        use_tta = st.checkbox("TTA / augment (lebih lambat, sering lebih sensitif)", value=False)
    thorough = detect_mode.startswith("Teliti")

def _reset_all():
    st.session_state.detections = []
    st.session_state.annotated_image = None
    st.session_state.original_image = None
    st.session_state.manual_items = []
    st.session_state.item_portions = {}
    st.session_state.item_overrides = {}
    st.session_state.edit_version += 1
    st.session_state.ai_advice = None
    st.session_state.uploader_version += 1


# ─── ANALYZE & RESET BUTTONS ──────────────────────────────────────────────────
st.markdown("<div style='margin-top:0.85rem'></div>", unsafe_allow_html=True)
col_act1, col_act2 = st.columns([4, 1])

with col_act1:
    if uploaded_image is not None:
        if model is None:
            st.warning(
                "⚠️ **Model YOLO belum ditemukan.**\n\n"
                "Taruh file `best.pt` di folder `models/` lalu restart aplikasi."
            )
        else:
            if st.button("🔍  Analisis Makanan", use_container_width=True):
                with st.spinner("Mendeteksi makanan dengan YOLO…"):
                    kw = dict(iou=iou_threshold, imgsz=imgsz, augment=use_tta, thorough=thorough)
                    used_conf = conf_threshold
                    dets = run_detection(model, uploaded_image, conf=used_conf, **kw)
                    if not dets and conf_threshold > 0.10:      # coba ulang otomatis dengan ambang lebih rendah
                        used_conf = max(0.05, round(conf_threshold / 2, 2))
                        dets = run_detection(model, uploaded_image, conf=used_conf, **kw)
                    base_img = prepare_image(uploaded_image)
                    st.session_state.detections = dets
                    st.session_state.annotated_image = draw_boxes(base_img, dets)
                    st.session_state.original_image = base_img
                    st.session_state.manual_items = []
                    st.session_state.item_portions = {}
                    st.session_state.item_overrides = {}
                    st.session_state.edit_version += 1
                    st.session_state.ai_advice = None

                if used_conf != conf_threshold and dets:
                    st.info(f"Tidak ada objek pada confidence {conf_threshold:.2f}; diulang otomatis pada {used_conf:.2f}.")
                if not dets:
                    st.info("Tidak ada makanan terdeteksi. Turunkan Confidence Threshold, pilih mode Teliti, atau tambah item manual.")
    else:
        st.button(
            "🔍  Analisis Makanan (Pilih / ambil foto dulu)",
            disabled=True,
            use_container_width=True,
        )

with col_act2:
    if st.button("🔄  Reset", use_container_width=True):
        _reset_all()
        st.rerun()



def _set_override(i: int, widget_key: str):
    st.session_state.item_overrides[i] = st.session_state[widget_key]
    st.session_state.ai_advice = None


def _set_portion(i: int, widget_key: str):
    st.session_state.item_portions[f"det_{i}"] = float(st.session_state[widget_key])
    st.session_state.ai_advice = None


def _remove_detection(idx: int):
    """Hapus satu deteksi dan geser index override/porsi yang berada di belakangnya."""
    st.session_state.detections.pop(idx)

    def shift(d, keyfn):
        return {(keyfn(k) - 1 if keyfn(k) > idx else keyfn(k)): v for k, v in d.items() if keyfn(k) != idx}

    st.session_state.item_overrides = shift(st.session_state.item_overrides, lambda k: k)
    new_p = {}
    for k, v in st.session_state.item_portions.items():
        n = int(k.split("_")[1])
        if n == idx:
            continue
        new_p[f"det_{n - 1 if n > idx else n}"] = v
    st.session_state.item_portions = new_p
    st.session_state.edit_version += 1
    if st.session_state.original_image is not None:
        st.session_state.annotated_image = draw_boxes(
            st.session_state.original_image, st.session_state.detections
        )


def _compute_full_results(detections: list[dict], manual_items: list[dict], global_mult: float) -> list[dict]:
    """Hitung gizi tiap item. Mendukung jenis spesifik (override) dan pengali porsi per item."""
    if nutrition_df is None:
        return []
    combined = []
    for idx, det in enumerate(detections):
        rel = st.session_state.item_portions.get(f"det_{idx}", 1.0)
        item_mult = global_mult * rel
        target = st.session_state.item_overrides.get(idx, det["label"])
        res = match_and_calculate([{**det, "label": target}], nutrition_df, item_mult)
        if res:
            res[0]["label"] = det["label"]          # tetap tampilkan label asli YOLO
            res[0]["_source"] = "det"
            res[0]["_idx"] = idx
            res[0]["_mult"] = item_mult
            combined.append(res[0])
    for idx, man in enumerate(manual_items):
        item_mult = man.get("portion", 1.0) * global_mult
        res = match_and_calculate(
            [{"label": man["label"], "confidence": None, "bbox": None}],
            nutrition_df,
            item_mult,
        )
        if res:
            res[0]["_source"] = "manual"
            res[0]["_idx"] = idx
            res[0]["_mult"] = item_mult
            combined.append(res[0])
    return combined


# ─── RESULTS ──────────────────────────────────────────────────────────────────
if st.session_state.original_image is not None:

    # ── Gambar ──
    st.markdown('<div class="fn-section-label">🎯 Hasil Deteksi YOLO</div>', unsafe_allow_html=True)
    col_img1, col_img2 = st.columns(2)
    with col_img1:
        st.caption("Foto asli")
        st.image(st.session_state.original_image, use_container_width=True)
    with col_img2:
        st.caption(f"Deteksi objek — {len(st.session_state.detections)} item ditemukan")
        if st.session_state.annotated_image:
            st.image(st.session_state.annotated_image, use_container_width=True)

    # ── Manual items ──
    with st.expander("➕  Tambahkan makanan yang terlewat YOLO"):
        all_names = sorted(nutrition_df["food_name"].dropna().unique().tolist()) if nutrition_df is not None else []
        col_m1, col_m2, col_m3 = st.columns([2, 1, 1])
        with col_m1:
            m_food = st.selectbox("Cari nama makanan di dataset", [""] + all_names)
        with col_m2:
            m_portion = st.number_input("Pengali porsi", 0.1, 5.0, 1.0, 0.1)
        with col_m3:
            st.markdown("<div style='height:1.7rem'></div>", unsafe_allow_html=True)
            if st.button("➕ Tambahkan", use_container_width=True) and m_food:
                st.session_state.manual_items.append({
                    "label": m_food,
                    "confidence": None,
                    "bbox": None,
                    "portion": float(m_portion),
                })
                st.session_state.ai_advice = None
                st.rerun()

    full_results = _compute_full_results(
        st.session_state.detections,
        st.session_state.manual_items,
        portion_multiplier,
    )

    # ── Sesuaikan jenis makanan & porsi tiap deteksi ──
    if st.session_state.detections and nutrition_df is not None:
        with st.expander("🎯  Sesuaikan jenis makanan & porsi tiap deteksi (membuat gizi lebih akurat)", expanded=True):
            st.caption(
                "Model YOLO hanya mengenali 5 kategori umum. Pilih jenis spesifik (mis. lauk → ayam goreng) "
                "agar kalori & gizi sesuai makanan sebenarnya. Pengali porsi dikalikan dengan porsi global."
            )
            ver = st.session_state.edit_version
            all_food_names = sorted(nutrition_df["food_name"].tolist())
            for i, det in enumerate(st.session_state.detections):
                opts = foods_in_category(nutrition_df, det["label"]) if det["label"] in CATEGORIES else all_food_names
                cur = st.session_state.item_overrides.get(i, det["label"])
                cur_idx = opts.index(cur) if cur in opts else 0
                e1, e2, e3 = st.columns([2, 3, 1.4])
                with e1:
                    st.markdown(f"**#{i + 1}** `{det['label']}` · {det['confidence'] * 100:.0f}%")
                with e2:
                    st.selectbox(
                        "Jenis", opts, index=cur_idx, key=f"ov_{ver}_{i}",
                        format_func=lambda n: f"{n} (rata-rata umum)" if n in CATEGORIES else n,
                        on_change=_set_override, args=(i, f"ov_{ver}_{i}"),
                        label_visibility="collapsed",
                    )
                with e3:
                    st.number_input(
                        "Porsi ×", 0.25, 5.0, float(st.session_state.item_portions.get(f"det_{i}", 1.0)), 0.25,
                        key=f"pt_{ver}_{i}", on_change=_set_portion, args=(i, f"pt_{ver}_{i}"),
                        label_visibility="collapsed",
                    )

    if full_results:
        totals = sum_totals(full_results)
        total_cal, total_prot = totals["calories"], totals["protein_g"]
        total_carb, total_fat = totals["carbs_g"], totals["fat_g"]
        insights = build_insights(full_results)

        def _metric_card(label, value_str, unit, pct=None, note=""):
            bar = (f'<div class="fn-akg-bar"><div class="fn-akg-fill" style="width:{min(100, pct)}%"></div></div>'
                   if pct is not None else "")
            st.markdown(
                f'<div class="fn-metric-card"><div class="fn-metric-label">{label}</div>'
                f'<div class="fn-metric-value">{value_str}</div><div class="fn-metric-unit">{unit}</div>'
                f'{bar}<div class="fn-akg-txt">{note}</div></div>',
                unsafe_allow_html=True,
            )

        # ── Metric cards ──
        st.markdown('<div class="fn-section-label">📊 Ringkasan Gizi Total</div>', unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns(4)
        for col, key, label, unit, dec in [
            (c1, "calories", "Kalori", "kkal", 0),
            (c2, "protein_g", "Protein", "gram", 1),
            (c3, "carbs_g", "Karbohidrat", "gram", 1),
            (c4, "fat_g", "Lemak", "gram", 1),
        ]:
            ref = ACUAN_HARIAN[key]
            pct = int(round(totals[key] / ref * 100))
            with col:
                _metric_card(label, f"{totals[key]:.{dec}f}", unit, pct, f"{pct}% acuan harian ({ref} {unit})")

        c5, c6, c7 = st.columns(3)
        with c5:
            if nutrient_available.get("fiber_g", False):
                pct = int(round(totals["fiber_g"] / ACUAN_HARIAN["fiber_g"] * 100))
                _metric_card("Serat", f"{totals['fiber_g']:.1f}", "gram", pct, f"{pct}% acuan harian")
            else:
                _metric_card("Serat", "—", "tidak tersedia", None, "Tidak ada di dataset")
        with c6:
            if nutrient_available.get("sugar_g", False):
                _metric_card("Gula total", f"{totals['sugar_g']:.1f}", "gram", None, "dari semua item")
            else:
                _metric_card("Gula total", "—", "tidak tersedia", None, "Tidak ada di dataset")
        with c7:
            if nutrient_available.get("sodium_mg", False):
                pct = int(round(totals["sodium_mg"] / ACUAN_HARIAN["sodium_mg"] * 100))
                _metric_card("Natrium", f"{totals['sodium_mg']:.0f}", "mg", pct, f"{pct}% batas harian")
            else:
                _metric_card("Natrium", "—", "tidak tersedia", None, "Tidak ada di dataset")
        st.caption("Acuan harian: Acuan Label Gizi BPOM (2150 kkal). Nilai serat, gula, dan natrium hanya ditampilkan jika kolomnya tersedia pada dataset.")

        # ── Evaluasi otomatis (dihitung dari dataset, tanpa LLM) ──
        st.markdown('<div class="fn-section-label">⚖️ Evaluasi Keseimbangan (Otomatis)</div>', unsafe_allow_html=True)
        mp = insights["macro_pct"]
        st.markdown(
            f"**Distribusi energi:** protein **{mp['protein']}%** · karbohidrat **{mp['carbs']}%** · lemak **{mp['fat']}%** "
            f"&nbsp;(anjuran: protein ≥10%, karbo 45–65%, lemak 20–35%)"
        )
        if insights["flags"]:
            for f in insights["flags"]:
                st.warning(f)
        else:
            st.success("Tidak ada peringatan gizi untuk satu kali makan ini.")
        if insights["groups_missing"]:
            names = {"makanan_pokok": "makanan pokok", "lauk": "lauk", "sayur": "sayur", "buah": "buah"}
            st.info("Belum ada: " + ", ".join(names[g] for g in insights["groups_missing"]) + ".")
        if insights["generic_items"]:
            st.info(
                f"{len(insights['generic_items'])} item masih memakai rata-rata kategori (angka perkiraan kasar). "
                "Pilih jenis spesifik pada panel penyesuaian di atas untuk hasil lebih akurat."
            )

        # ── Tabel ──
        st.markdown('<div class="fn-section-label">🍽️ Rincian Per Makanan</div>', unsafe_allow_html=True)
        rows = []
        for r in full_results:
            conf_str = f"{r['confidence'] * 100:.0f}%" if r.get("confidence") is not None else "Manual"
            rows.append({
                "Makanan (YOLO)": r.get("label", "-"),
                "Dihitung sebagai": r.get("matched_name", "-"),
                "Tipe": "Rata-rata kategori" if r.get("is_generic") else ("Spesifik" if r.get("matched_name") != "—" else "Tidak ditemukan"),
                "Conf.": conf_str,
                "Porsi (g)": f"{r.get('serving_size_g', 0):.0f}",
                "Kalori": f"{r.get('calories', 0):.0f}",
                "Protein (g)": f"{r.get('protein_g', 0):.1f}",
                "Karbo (g)": f"{r.get('carbs_g', 0):.1f}",
                "Lemak (g)": f"{r.get('fat_g', 0):.1f}",
                "Serat (g)": f"{r.get('fiber_g', 0):.1f}" if nutrient_available.get("fiber_g", False) else "—",
                "Natrium (mg)": f"{r.get('sodium_mg', 0):.0f}" if nutrient_available.get("sodium_mg", False) else "—",
            })
        df_display = pd.DataFrame(rows)
        st.dataframe(df_display, use_container_width=True, hide_index=True)

        # ── Kelola item & aksi cepat ──
        col_tb1, col_tb2, col_tb3 = st.columns([2, 1, 1])
        with col_tb1:
            with st.expander("✏️  Kelola / Hapus Item dari Daftar"):
                for pos, r in enumerate(full_results):
                    ic1, ic2 = st.columns([4, 1])
                    src = r["_source"]
                    orig_idx = r["_idx"]
                    lbl_txt = f"**{r.get('matched_name', r.get('label'))}** ({r.get('serving_size_g', 0):.0f}g · {r.get('calories', 0):.0f} kkal)"
                    with ic1:
                        st.markdown(lbl_txt)
                    with ic2:
                        if st.button("🗑️ Hapus", key=f"del_{src}_{orig_idx}_{pos}", use_container_width=True):
                            if src == "manual":
                                st.session_state.manual_items.pop(orig_idx)
                            else:
                                _remove_detection(orig_idx)
                            st.session_state.ai_advice = None
                            st.rerun()
        with col_tb2:
            if st.button("💾  Simpan Riwayat", use_container_width=True):
                st.session_state.history.insert(0, {
                    "items": [r.get("matched_name") or r.get("label") for r in full_results],
                    "calories": round(total_cal),
                    "protein_g": round(total_prot, 1),
                    "carbs_g": round(total_carb, 1),
                    "fat_g": round(total_fat, 1),
                    "detections": list(st.session_state.detections),
                    "manual_items": list(st.session_state.manual_items),
                    "overrides": dict(st.session_state.item_overrides),
                    "portions": dict(st.session_state.item_portions),
                    "image": st.session_state.original_image,
                })
                st.session_state.history = st.session_state.history[:10]
                st.success("Disimpan ke Riwayat!")
        with col_tb3:
            csv_bytes = df_display.to_csv(index=False).encode("utf-8")
            st.download_button(
                "📥  Unduh CSV",
                data=csv_bytes,
                file_name="foodnutri_analisis.csv",
                mime="text/csv",
                use_container_width=True,
            )

        # ── Grafik ──
        st.markdown('<div class="fn-section-label">📈 Komposisi Makronutrisi</div>', unsafe_allow_html=True)
        g1, g2 = st.columns([1, 2])

        with g1:
            fig_donut = go.Figure(go.Pie(
                labels=["Protein", "Karbohidrat", "Lemak"],
                values=[total_prot, total_carb, total_fat],
                hole=0.58,
                marker_colors=["#2E8B57", "#4CAF7D", "#B8D4BD"],
                textinfo="label+percent",
                textfont=dict(size=11, family="Plus Jakarta Sans"),
                showlegend=False,
            ))
            fig_donut.update_layout(
                margin=dict(t=10, b=10, l=10, r=10),
                height=230,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                annotations=[dict(
                    text=f"<b>{total_cal:.0f}</b><br><span style='font-size:9px'>kkal</span>",
                    x=0.5, y=0.5, font_size=14, showarrow=False, font_color="#0D2B1A",
                )],
            )
            st.plotly_chart(fig_donut, use_container_width=True)

        with g2:
            food_labels = [f"{i + 1}. {r.get('matched_name') or r.get('label', '?')}" for i, r in enumerate(full_results)]
            fig_bar = go.Figure()
            for nutrient, color, name in [
                ("protein_g", "#2E8B57", "Protein"),
                ("carbs_g", "#4CAF7D", "Karbohidrat"),
                ("fat_g", "#B8D4BD", "Lemak"),
            ]:
                fig_bar.add_trace(go.Bar(
                    name=name,
                    y=food_labels,
                    x=[r.get(nutrient, 0) for r in full_results],
                    orientation="h",
                    marker_color=color,
                ))
            fig_bar.update_layout(
                barmode="stack",
                height=max(210, len(full_results) * 46),
                margin=dict(t=10, b=10, l=10, r=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                legend=dict(orientation="h", y=-0.2, font=dict(size=11, family="Plus Jakarta Sans")),
                xaxis=dict(title="gram", gridcolor="#DCE8E0", tickfont=dict(family="Plus Jakarta Sans")),
                yaxis=dict(gridcolor="#DCE8E0", tickfont=dict(family="Plus Jakarta Sans"), autorange="reversed"),
                font=dict(family="Plus Jakarta Sans", size=11),
            )
            st.plotly_chart(fig_bar, use_container_width=True)

        # ── LLM Analysis ──
        st.markdown('<div class="fn-section-label">🤖 Analisis & Saran Gizi AI</div>', unsafe_allow_html=True)
        col_ai1, col_ai2 = st.columns([2, 1])
        with col_ai1:
            ask_ai = st.button("✨  Minta Analisis dari Gemini AI", use_container_width=True)
        with col_ai2:
            if st.button("🔄  Analisis Foto Baru", use_container_width=True):
                _reset_all()
                st.rerun()

        if ask_ai:
            with st.spinner("Gemini AI sedang menganalisis hidanganmu…"):
                st.session_state.ai_advice = get_nutrition_advice(full_results, insights)

        if st.session_state.ai_advice:
            # HTML satu blok TANPA indentasi/baris kosong, agar tidak dianggap code-block oleh Markdown.
            card = (
                '<div class="fn-llm-card">'
                '<div class="fn-llm-eyebrow">🤖 Gemini AI Analysis</div>'
                '<div class="fn-llm-title">Analisis &amp; Saran Gizi</div>'
                f'{st.session_state.ai_advice}'
                '</div>'
            )
            st.markdown(card, unsafe_allow_html=True)


# ─── DATASET EXPLORER ─────────────────────────────────────────────────────────
st.markdown('<div id="dataset"></div>', unsafe_allow_html=True)
st.markdown(f'<div class="fn-section-label">📚 Dataset Gizi Lokal ({dataset_count} Item)</div>', unsafe_allow_html=True)
with st.expander("🔍  Jelajahi & Cari Daftar Makanan Lokal Indonesia"):
    if nutrition_df is not None:
        ds_c1, ds_c2 = st.columns([2, 1])
        with ds_c1:
            ds_query = st.text_input("Cari nama makanan atau deskripsi", placeholder="contoh: nasi goreng, ayam, sayur...")
        with ds_c2:
            cats = ["Semua"] + sorted(nutrition_df["kategori"].dropna().unique().tolist()) if "kategori" in nutrition_df.columns else ["Semua"]
            ds_cat = st.selectbox("Filter Kategori", cats)

        view_df = nutrition_df.copy()
        if ds_cat != "Semua" and "kategori" in view_df.columns:
            view_df = view_df[view_df["kategori"] == ds_cat]
        if ds_query:
            q_low = ds_query.lower().strip()
            mask = view_df["food_name"].astype(str).str.lower().str.contains(q_low, na=False)
            if "deskripsi" in view_df.columns:
                mask = mask | view_df["deskripsi"].astype(str).str.lower().str.contains(q_low, na=False)
            view_df = view_df[mask]

        cols_show = [c for c in ["food_name", "kategori", "jenis", "serving_size_g", "calories", "protein_g", "carbs_g", "fat_g", "fiber_g", "sodium_mg", "deskripsi"] if c in view_df.columns]
        st.caption("Nilai gizi pada tabel ini adalah **per 100 g**. Gizi satu porsi = nilai × serving_size_g ÷ 100.")
        st.dataframe(view_df[cols_show], use_container_width=True, hide_index=True)

# ─── RIWAYAT SECTION ──────────────────────────────────────────────────────────
st.markdown('<div id="riwayat"></div>', unsafe_allow_html=True)
st.markdown('<div class="fn-section-label">🕘 Riwayat Analisis Sesi Ini</div>', unsafe_allow_html=True)
if st.session_state.history:
    for h_idx, h in enumerate(st.session_state.history):
        hc1, hc2, hc3 = st.columns([3, 1, 1])
        with hc1:
            st.markdown(
                f"**{', '.join(h['items'])}** — 🔥 {h['calories']} kkal · "
                f"P {h['protein_g']}g · K {h['carbs_g']}g · L {h['fat_g']}g"
            )
        with hc2:
            if st.button("📂 Muat Ulang", key=f"hist_load_{h_idx}", use_container_width=True):
                st.session_state.detections = list(h["detections"])
                st.session_state.manual_items = list(h["manual_items"])
                st.session_state.item_overrides = dict(h.get("overrides", {}))
                st.session_state.item_portions = dict(h.get("portions", {}))
                st.session_state.edit_version += 1
                if h.get("image") is not None:
                    st.session_state.original_image = h["image"]
                    st.session_state.annotated_image = draw_boxes(h["image"], st.session_state.detections)
                st.session_state.ai_advice = None
                st.rerun()
        with hc3:
            if st.button("🗑️ Hapus", key=f"hist_del_{h_idx}", use_container_width=True):
                st.session_state.history.pop(h_idx)
                st.rerun()
else:
    st.info("Belum ada riwayat tersimpan di sesi ini. Setelah menganalisis foto, klik **💾 Simpan Riwayat**.")

# ─── CARA KERJA & TENTANG ─────────────────────────────────────────────────────
st.markdown('<div id="cara-kerja"></div>', unsafe_allow_html=True)
st.markdown('<div class="fn-section-label">⚙️ Cara Kerja FoodNutri AI</div>', unsafe_allow_html=True)
st.markdown("""
<div class="fn-hiw-grid">
  <div class="fn-hiw-card">
    <div class="fn-hiw-num">1</div>
    <h4>📸 Upload atau Kamera</h4>
    <p>Unggah foto makanan dari perangkat atau potret langsung lewat tab Kamera HP.</p>
  </div>
  <div class="fn-hiw-card">
    <div class="fn-hiw-num">2</div>
    <h4>🎯 Deteksi YOLO11n</h4>
    <p>Model mengenali kategori makanan secara otomatis sesuai Confidence Threshold pilihanmu.</p>
  </div>
  <div class="fn-hiw-card">
    <div class="fn-hiw-num">3</div>
    <h4>🤖 Kalkulasi & Gemini AI</h4>
    <p>Dataset lokal menghitung makronutrisi, lalu Gemini AI memberi evaluasi & saran menu.</p>
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div id="tentang"></div>
<div class="fn-farm-banner">
  <div>
    <h2>Teknologi<br><em>YOLO + Gemini</em><br>Untuk Gizimu.</h2>
    <p>Model deteksi makanan real-time dikombinasikan dengan dataset gizi lokal Indonesia dan kecerdasan Gemini AI untuk analisis yang akurat dan personal.</p>
  </div>
  <div class="fn-farm-stats">
    <div class="fn-farm-stat"><div class="fn-fstat-icon">🧠</div><div><div class="fn-fstat-num">YOLO11n</div><div class="fn-fstat-lbl">Model Deteksi Objek (5 Kategori)</div></div></div>
    <div class="fn-farm-stat"><div class="fn-fstat-icon">📊</div><div><div class="fn-fstat-num">Fuzzy Match</div><div class="fn-fstat-lbl">{dataset_count} Item Dataset Gizi Lokal</div></div></div>
    <div class="fn-farm-stat"><div class="fn-fstat-icon">💬</div><div><div class="fn-fstat-num">Gemini AI</div><div class="fn-fstat-lbl">Saran Nutrisi Personal</div></div></div>
  </div>
</div>
""", unsafe_allow_html=True)

# ─── FOOTER ───────────────────────────────────────────────────────────────────
st.markdown("""
<div class="fn-footer">
  <div>
    <div style="color:white;font-weight:700;font-size:0.95rem;margin-bottom:0.5rem">🥗 FoodNutri AI</div>
    <p style="font-size:0.75rem;color:rgba(255,255,255,0.45);line-height:1.6;max-width:230px">Deteksi makanan berbasis YOLO dan analisis gizi otomatis untuk gaya hidup lebih sehat.</p>
  </div>
  <div>
    <div style="font-size:0.68rem;font-weight:700;color:#4CAF7D;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:0.5rem">Navigasi</div>
    <a href="#beranda">Beranda</a>
    <a href="#analisis">Analisis Foto</a>
    <a href="#dataset">Dataset Lokal</a>
    <a href="#riwayat">Riwayat</a>
  </div>
  <div>
    <div style="font-size:0.68rem;font-weight:700;color:#4CAF7D;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:0.5rem">Teknologi</div>
    <a href="#tentang">YOLO11n (Ultralytics)</a>
    <a href="#tentang">Gemini AI</a>
    <a href="#cara-kerja">Cara Kerja</a>
  </div>
  <div>
    <div style="font-size:0.68rem;font-weight:700;color:#4CAF7D;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:0.5rem">Catatan</div>
    <div style="font-size:0.75rem;color:rgba(255,255,255,0.45);line-height:1.8">Estimasi gizi bukan pengganti konsultasi ahli gizi profesional.</div>
  </div>
</div>
<div style="text-align:center;padding:1rem 0;font-size:0.7rem;color:#627F6B">© 2026 FoodNutri AI — Dibuat dengan Streamlit + YOLO11n + Gemini AI</div>
""", unsafe_allow_html=True)
