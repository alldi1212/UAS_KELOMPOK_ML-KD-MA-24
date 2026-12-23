"""
FoodNutri AI — nutrition_matcher.py
Dataset 5 kelas YOLO: buah | lauk | makanan_pokok | sayur | susu

PERUBAHAN PENTING (akurasi gizi):
  * Semua nilai gizi di CSV adalah PER 100 g. Gizi porsi dihitung:
        nilai_porsi = nilai_per_100g × (serving_size_g × pengali_porsi) / 100
    Versi lama mengalikan nilai CSV hanya dengan pengali porsi, sehingga item kecil
    (keju 30 g, mentega 15 g) kalorinya membengkak dan item besar (nasi 200 g) kekecilan.
  * Label kategori YOLO (mis. "lauk") dipetakan ke baris "kategori" (rata-rata umum).
    Pengguna dapat memilih jenis spesifik (mis. "ayam_goreng") lewat UI -> lebih akurat.
  * `build_insights()` menghitung analisis keseimbangan gizi secara deterministik
    (dipakai langsung di UI dan sebagai fakta untuk LLM).
"""

import os
from pathlib import Path
import re
import difflib
import streamlit as st
import pandas as pd

# ─── Konfigurasi ──────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH_CSV = str(BASE_DIR / "data" / "nutrition_dataset.csv")
DATASET_PATH_JSON = str(BASE_DIR / "data" / "nutrition_dataset.json")
FUZZY_CUTOFF = 0.62

CATEGORIES = ["makanan_pokok", "lauk", "sayur", "buah", "susu"]

KATEGORI_DESC = {
    "buah":          "🍎 Buah-buahan segar",
    "lauk":          "🍗 Lauk pauk (protein)",
    "makanan_pokok": "🍚 Makanan pokok (karbohidrat)",
    "sayur":         "🥦 Sayuran",
    "susu":          "🥛 Susu & produk susu",
}

# Acuan Label Gizi (ALG) BPOM untuk 1 hari. Dipakai untuk persentase di UI.
ACUAN_HARIAN = {
    "calories": 2150, "protein_g": 60, "carbs_g": 325, "fat_g": 67,
    "fiber_g": 30, "sodium_mg": 2000,
}
# Satu kali makan utama ≈ 25–35% kebutuhan harian.
MEAL_SHARE = (0.25, 0.35)

# ─── Sinonim: label/teks → food_name di dataset ───────────────────────────────
SYNONYM_MAP = {
    # kelas YOLO + alias
    "buah": "buah", "buah-buahan": "buah", "fruit": "buah",
    "lauk": "lauk", "lauk pauk": "lauk", "lauk-pauk": "lauk", "side dish": "lauk",
    "makanan_pokok": "makanan_pokok", "makanan pokok": "makanan_pokok",
    "staple food": "makanan_pokok", "karbohidrat": "makanan_pokok", "carbs": "makanan_pokok",
    "sayur": "sayur", "sayuran": "sayur", "vegetable": "sayur", "vegetables": "sayur",
    "susu": "susu", "dairy": "susu", "milk": "susu",
    # makanan pokok
    "nasi": "nasi_putih", "nasi putih": "nasi_putih", "rice": "nasi_putih",
    "fried rice": "nasi_goreng", "mie": "mie_goreng", "noodle": "mie_goreng", "noodles": "mie_goreng",
    "roti": "roti_tawar", "bread": "roti_tawar", "toast": "roti_bakar",
    "kentang": "kentang_rebus", "potato": "kentang_rebus", "french fries": "kentang_goreng",
    "jagung": "jagung_rebus", "corn": "jagung_rebus", "singkong": "singkong_rebus",
    "ketupat": "lontong", "ubi": "ubi_rebus", "bubur": "bubur_ayam",
    # lauk
    "ayam": "ayam_goreng", "chicken": "ayam_goreng", "fried chicken": "ayam_goreng",
    "ikan": "ikan_goreng", "fish": "ikan_goreng",
    "telur": "telur_goreng", "egg": "telur_goreng", "boiled egg": "telur_rebus",
    "tempe": "tempe_goreng", "tempeh": "tempe_goreng", "tahu": "tahu_goreng", "tofu": "tahu_goreng",
    "daging": "daging_sapi", "beef": "daging_sapi", "meatball": "bakso",
    "udang": "udang_goreng", "shrimp": "udang_goreng", "sate": "sate_ayam", "satay": "sate_ayam",
    # sayur
    "kangkung": "kangkung_tumis", "spinach": "bayam_rebus", "bayam": "bayam_rebus",
    "brokoli": "brokoli_rebus", "broccoli": "brokoli_rebus", "wortel": "wortel_rebus",
    "carrot": "wortel_rebus", "sop": "sop_sayur", "soup": "sop_sayur",
    "gado-gado": "gado_gado", "gado gado": "gado_gado", "urap": "urap_sayur",
    "cucumber": "timun", "tomato": "tomat", "lodeh": "sayur_lodeh", "asem": "sayur_asem",
    # buah
    "banana": "pisang", "apple": "apel", "orange": "jeruk", "mango": "mangga",
    "watermelon": "semangka", "papaya": "pepaya", "pineapple": "nanas", "grape": "anggur",
    "strawberry": "stroberi", "avocado": "alpukat",
    # susu
    "susu sapi": "susu_sapi_full", "yogurt": "yogurt_plain", "cheese": "keju",
    "ice cream": "es_krim", "es krim": "es_krim", "butter": "mentega",
}


# ─── Load dataset ─────────────────────────────────────────────────────────────
def _normalize(text: str) -> str:
    text = str(text).lower().strip()
    text = re.sub(r"[^a-z0-9\s_]", "", text)
    text = re.sub(r"\s+", "_", text)
    return re.sub(r"_+", "_", text)


def _mtime(path: str) -> float:
    return os.path.getmtime(path) if os.path.exists(path) else 0.0


@st.cache_data(show_spinner=False)
def _read_dataset(csv_mtime: float, json_mtime: float) -> pd.DataFrame | None:
    """Membaca dataset lama maupun format Nutrisi Pangan Indonesia."""
    if os.path.exists(DATASET_PATH_CSV):
        df = pd.read_csv(DATASET_PATH_CSV)
    elif os.path.exists(DATASET_PATH_JSON):
        df = pd.read_json(DATASET_PATH_JSON)
    else:
        return None

    # Pemetaan nama kolom dataset baru: name, proteins, carbohydrate, fat.
    aliases = {
        "food_name": ["food_name", "name", "nama_makanan"],
        "calories": ["calories", "energi_kkal", "energy"],
        "protein_g": ["protein_g", "proteins", "protein"],
        "carbs_g": ["carbs_g", "carbohydrate", "carbohydrates", "karbohidrat"],
        "fat_g": ["fat_g", "fat", "lemak"],
        "fiber_g": ["fiber_g", "fiber", "serat"],
        "sugar_g": ["sugar_g", "sugar", "gula"],
        "sodium_mg": ["sodium_mg", "sodium", "natrium_mg"],
        "serving_size_g": ["serving_size_g", "berat_sajian"],
        "image": ["image", "gambar", "image_url"],
    }
    for canonical, candidates in aliases.items():
        if canonical not in df.columns:
            found = next((c for c in candidates if c in df.columns), None)
            if found:
                df[canonical] = df[found]
    required = ["food_name", "calories", "protein_g", "carbs_g", "fat_g"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan: {missing}")

    nutrient_sources = {}
    for col in ["calories", "protein_g", "carbs_g", "fat_g", "fiber_g", "sugar_g", "sodium_mg"]:
        nutrient_sources[col] = col in df.columns
        if col not in df.columns:
            df[col] = 0.0
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    df["nutrient_availability"] = nutrient_sources
    if "serving_size_g" not in df.columns:
        df["serving_size_g"] = 100.0
    df["serving_size_g"] = pd.to_numeric(df["serving_size_g"], errors="coerce").fillna(100.0)
    df.loc[df["serving_size_g"] <= 0, "serving_size_g"] = 100.0
    df["food_name"] = df["food_name"].astype(str).str.strip()
    df = df[df["food_name"].ne("")].copy()

    def infer_category(name):
        n = _normalize(name).replace("_", " ")
        groups = {
            "buah": ("buah", "alpukat", "apel", "anggur", "arbei", "belimbing", "blewah", "duku", "durian", "jambu", "jeruk", "kelapa", "kurma", "mangga", "melon", "nanas", "nangka", "pepaya", "pisang", "salak", "semangka", "sirsak", "stroberi", "rambutan", "sawo", "tomat"),
            "sayur": ("sayur", "bayam", "kangkung", "sawi", "wortel", "brokoli", "kol ", "kubis", "labu", "terong", "buncis", "kacang panjang", "daun singkong", "daun pepaya", "mentimun", "timun", "selada", "tauge", "toge", "rebung", "pare", "genjer", "kemangi", "seledri", "okra", "oyong", "gambas", "jamur"),
            "susu": ("susu", "keju", "yoghurt", "yogurt", "krim", "es krim", "whey"),
            "makanan_pokok": ("nasi", "beras", "jagung", "kentang", "singkong", "ubi", "sagu", "sorgum", "gandum", "tepung", "mi ", "mie ", "roti", "bubur", "lontong", "ketupat", "talas", "havermut", "oat"),
            "lauk": ("ayam", "itik", "bebek", "angsa", "sapi", "kerbau", "kambing", "domba", "babi", "ikan", "udang", "cumi", "kepiting", "kerang", "telur", "tahu", "tempe", "kedelai", "kacang", "abon", "bakso", "sosis", "dendeng", "hati", "ampela", "paru", "usus", "teri", "pindang", "pepes", "sate"),
        }
        for cat, words in groups.items():
            if any(w in n for w in words):
                return cat
        return "lainnya"

    if "kategori" not in df.columns or df["kategori"].fillna("").astype(str).str.strip().eq("").all():
        df["kategori"] = df["food_name"].apply(infer_category)
    else:
        df["kategori"] = df["kategori"].fillna("").astype(str).str.lower().str.strip()
        df.loc[~df["kategori"].isin(CATEGORIES), "kategori"] = df.loc[~df["kategori"].isin(CATEGORIES), "food_name"].apply(infer_category)
    if "deskripsi" not in df.columns:
        df["deskripsi"] = ""
    df["jenis"] = "spesifik"
    df["_search_key"] = df["food_name"].apply(_normalize)

    # Baris rata-rata kategori agar label keluaran YOLO tetap bisa dihitung.
    generic_rows = []
    for cat in CATEGORIES:
        subset = df[df["kategori"] == cat]
        if subset.empty:
            continue
        row = {c: 0 for c in df.columns}
        row.update({
            "food_name": cat, "kategori": cat, "jenis": "kategori",
            "deskripsi": f"Rata-rata dari {len(subset)} bahan pangan kategori {cat}",
            "serving_size_g": 100.0, "_search_key": _normalize(cat),
        })
        for col in ["calories", "protein_g", "carbs_g", "fat_g", "fiber_g", "sugar_g", "sodium_mg"]:
            row[col] = float(subset[col].mean())
        row["nutrient_availability"] = nutrient_sources
        generic_rows.append(row)
    df = pd.concat([pd.DataFrame(generic_rows), df], ignore_index=True)
    df["nutrient_availability"] = df["nutrient_availability"].apply(
        lambda value: value if isinstance(value, dict) else nutrient_sources
    )
    return df.drop_duplicates(subset="food_name", keep="first").reset_index(drop=True)

def load_nutrition_data() -> pd.DataFrame | None:
    try:
        df = _read_dataset(_mtime(DATASET_PATH_CSV), _mtime(DATASET_PATH_JSON))
    except Exception as e:
        st.error(f"Gagal membaca dataset gizi: {e}")
        return None
    if df is None:
        st.warning(
            "⚠️ Dataset gizi tidak ditemukan di `data/nutrition_dataset.csv`.\n\n"
            "Pastikan file ada di folder `data/`."
        )
    return df


def foods_in_category(df: pd.DataFrame, kategori: str) -> list[str]:
    """Daftar food_name dalam satu kategori; baris rata-rata umum di urutan pertama."""
    sub = df[df["kategori"] == kategori]
    generic = sub[sub["jenis"] == "kategori"]["food_name"].tolist()
    specific = sorted(sub[sub["jenis"] != "kategori"]["food_name"].tolist())
    return generic + specific


# ─── Matching ─────────────────────────────────────────────────────────────────
def _find_best_match(query: str, df: pd.DataFrame):
    q_raw = str(query).lower().strip()
    q_norm = _normalize(query)
    keys = df["_search_key"].tolist()

    # 1. Exact
    exact = df[df["_search_key"] == q_norm]
    if not exact.empty:
        return exact.iloc[0]["food_name"], 1.0, "Cocok"

    # 2. Sinonim (target harus ada di dataset)
    for key in (q_raw, q_norm, q_raw.replace("_", " ")):
        if key in SYNONYM_MAP:
            row = df[df["_search_key"] == _normalize(SYNONYM_MAP[key])]
            if not row.empty:
                return row.iloc[0]["food_name"], 1.0, "Cocok"

    # 3. Partial: pilih nama terpendek yang mengandung query (paling umum)
    if q_norm:
        part = df[df["_search_key"].str.contains(re.escape(q_norm), na=False)]
        if not part.empty:
            best = part.loc[part["_search_key"].str.len().idxmin()]
            return best["food_name"], 0.85, "Mirip"

    # 4. Fuzzy
    m = difflib.get_close_matches(q_norm, keys, n=1, cutoff=FUZZY_CUTOFF)
    if m:
        score = difflib.SequenceMatcher(None, q_norm, m[0]).ratio()
        name = df[df["_search_key"] == m[0]].iloc[0]["food_name"]
        return name, score, "Mirip"

    return None, 0.0, "Tidak Ditemukan"


# ─── Match & kalkulasi ────────────────────────────────────────────────────────
_NUTRIENTS = ["calories", "protein_g", "carbs_g", "fat_g", "fiber_g", "sugar_g", "sodium_mg"]


def match_and_calculate(
    detections: list[dict],
    df: pd.DataFrame,
    portion_multiplier: float = 1.0,
) -> list[dict]:
    """
    Cocokkan setiap deteksi/label ke dataset dan hitung gizi PORSI.
    Nilai dataset per 100 g -> dikalikan (serving_size_g × pengali) / 100.
    """
    if df is None:
        return []

    results = []
    for det in detections:
        label = det.get("label", "")
        confidence = det.get("confidence")
        name, similarity, status = _find_best_match(label, df)

        if name is None:
            results.append({
                "label": label, "confidence": confidence, "matched_name": "—",
                "similarity": 0.0, "match_status": "Tidak Ditemukan",
                "kategori_raw": "", "kategori": "", "jenis": "", "is_generic": False,
                "deskripsi": "", "serving_size_g": 0,
                **{n: 0 for n in _NUTRIENTS},
            })
            continue

        row = df[df["food_name"] == name].iloc[0]
        grams = float(row["serving_size_g"]) * portion_multiplier
        factor = grams / 100.0
        kat = str(row["kategori"])

        res = {
            "label": label, "confidence": confidence, "matched_name": name,
            "similarity": round(similarity, 2), "match_status": status,
            "kategori_raw": kat, "kategori": KATEGORI_DESC.get(kat, kat),
            "jenis": str(row["jenis"]), "is_generic": str(row["jenis"]) == "kategori",
            "deskripsi": str(row["deskripsi"]), "serving_size_g": round(grams, 1),
            "nutrient_availability": row.get("nutrient_availability", {}),
        }
        for n in _NUTRIENTS:
            res[n] = round(float(row[n]) * factor, 1)
        results.append(res)

    return results


def sum_totals(results: list[dict]) -> dict:
    return {n: round(sum(float(r.get(n, 0) or 0) for r in results), 1) for n in _NUTRIENTS}



def _dataset_nutrient_available(results: list[dict], nutrient: str) -> bool:
    return any(bool(r.get("nutrient_availability", {}).get(nutrient, False)) for r in results)

# ─── Analisis deterministik ───────────────────────────────────────────────────
def build_insights(results: list[dict]) -> dict:
    """
    Hitung fakta gizi yang tidak boleh 'dikarang' oleh LLM:
    distribusi energi makro, % acuan harian, kelompok makanan yang ada/kurang,
    dan peringatan (serat rendah, natrium/gula tinggi, dll).
    """
    t = sum_totals(results)
    e_p, e_c, e_f = t["protein_g"] * 4, t["carbs_g"] * 4, t["fat_g"] * 9
    e_sum = e_p + e_c + e_f

    macro_pct = (
        {"protein": round(e_p / e_sum * 100), "carbs": round(e_c / e_sum * 100), "fat": round(e_f / e_sum * 100)}
        if e_sum > 0 else {"protein": 0, "carbs": 0, "fat": 0}
    )
    pct_harian = {k: round(t.get(k, 0) / v * 100) for k, v in ACUAN_HARIAN.items()}

    groups = {c: sum(1 for r in results if r.get("kategori_raw") == c) for c in CATEGORIES}
    present = [c for c, n in groups.items() if n > 0]
    missing = [c for c in ("makanan_pokok", "lauk", "sayur", "buah") if groups[c] == 0]

    flags: list[str] = []
    lo, hi = MEAL_SHARE
    cal = t["calories"]
    if cal > 0:
        if cal < ACUAN_HARIAN["calories"] * lo * 0.6:
            flags.append(f"Energi rendah untuk satu kali makan ({cal:.0f} kkal).")
        elif cal > ACUAN_HARIAN["calories"] * hi * 1.15:
            flags.append(f"Energi cukup tinggi untuk satu kali makan ({cal:.0f} kkal, {pct_harian['calories']}% acuan harian).")
        if macro_pct["fat"] > 35:
            flags.append(f"Porsi energi dari lemak tinggi ({macro_pct['fat']}%; anjuran 20–35%).")
        if macro_pct["protein"] < 10:
            flags.append(f"Porsi energi dari protein rendah ({macro_pct['protein']}%; anjuran ≥10%).")
        if macro_pct["carbs"] > 65:
            flags.append(f"Porsi energi dari karbohidrat tinggi ({macro_pct['carbs']}%; anjuran 45–65%).")
        if _dataset_nutrient_available(results, "fiber_g") and t["fiber_g"] < 6:
            flags.append(f"Serat rendah ({t['fiber_g']:.1f} g; target harian ≈30 g, ±8–10 g per kali makan).")
        if _dataset_nutrient_available(results, "sodium_mg") and t["sodium_mg"] > 800:
            flags.append(f"Natrium tinggi untuk satu kali makan ({t['sodium_mg']:.0f} mg; batas harian 2000 mg).")
        if _dataset_nutrient_available(results, "sugar_g") and t["sugar_g"] > 25:
            flags.append(f"Gula total cukup tinggi ({t['sugar_g']:.1f} g).")
    if "sayur" in missing and "buah" in missing:
        flags.append("Tidak ada sayur maupun buah pada hidangan ini.")

    generic_items = [r["label"] for r in results if r.get("is_generic")]
    unknown_items = [r["label"] for r in results if r.get("match_status") == "Tidak Ditemukan"]

    return {
        "totals": t, "macro_pct": macro_pct, "pct_harian": pct_harian,
        "groups_present": present, "groups_missing": missing,
        "flags": flags, "generic_items": generic_items, "unknown_items": unknown_items,
    }
