"""
FoodNutri AI — llm_advisor.py
Analisis & saran gizi memakai Gemini API (SDK `google-genai`).

Perbaikan dibanding versi lama:
  * `gemini-1.5-flash` sudah dihentikan Google (request 404) dan SDK `google-generativeai`
    sudah deprecated -> pakai `google-genai`. Nama model bisa diatur lewat env/secret
    GEMINI_MODEL; ada daftar model cadangan.
  * `max_output_tokens` 600 memotong jawaban (token model modern juga dipakai untuk
    "berpikir") -> dinaikkan.
  * Prompt kini berisi FAKTA hasil hitung Python (persentase makro, % acuan harian,
    kelompok makanan yang kurang, peringatan) sehingga LLM tidak menghitung/mengarang.
  * Jika API gagal / tanpa API key -> tampil analisis lokal (deterministik), bukan error kosong.
  * Teks LLM di-escape sebelum diubah ke HTML, dan HTML dibuat tanpa baris kosong/indentasi
    supaya tidak rusak saat dirender `st.markdown(..., unsafe_allow_html=True)`.
"""

import html
import os
import re
import streamlit as st

DEFAULT_MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-flash-latest"]

GROUP_LABEL = {
    "makanan_pokok": "makanan pokok", "lauk": "lauk/protein",
    "sayur": "sayur", "buah": "buah", "susu": "susu/olahan susu",
}


# ─── Konfigurasi ──────────────────────────────────────────────────────────────
def _secret(name: str) -> str | None:
    val = os.getenv(name)
    if val:
        return val
    try:
        return st.secrets[name]
    except Exception:
        return None


def _get_api_key() -> str | None:
    return _secret("GEMINI_API_KEY") or _secret("GOOGLE_API_KEY")


def _model_candidates() -> list[str]:
    custom = _secret("GEMINI_MODEL")
    return ([custom] if custom else []) + [m for m in DEFAULT_MODELS if m != custom]


# ─── Prompt ───────────────────────────────────────────────────────────────────
def _item_lines(items: list[dict]) -> str:
    lines = []
    for it in items:
        if it.get("match_status") == "Tidak Ditemukan":
            lines.append(f"- {it['label']}: TIDAK ADA di dataset, gizi tidak dihitung")
            continue
        tag = " [perkiraan rata-rata kategori, jenis spesifik tidak diketahui]" if it.get("is_generic") else ""
        lines.append(
            f"- {it.get('matched_name', it['label'])}{tag}: {it['serving_size_g']:.0f} g | "
            f"{it['calories']:.0f} kkal | P {it['protein_g']:.1f} g | K {it['carbs_g']:.1f} g | "
            f"L {it['fat_g']:.1f} g | "
        )
    return "\n".join(lines) or "(tidak ada item)"


def _build_prompt(items: list[dict], insights: dict) -> str:
    t, m, p = insights["totals"], insights["macro_pct"], insights["pct_harian"]
    present = ", ".join(GROUP_LABEL[g] for g in insights["groups_present"]) or "-"
    missing = ", ".join(GROUP_LABEL[g] for g in insights["groups_missing"]) or "tidak ada"
    flags = "\n".join(f"- {f}" for f in insights["flags"]) or "- (tidak ada peringatan)"

    return f"""
Kamu ahli gizi Indonesia. Beri analisis untuk SATU KALI MAKAN berdasarkan data di bawah.
Kamu TIDAK melihat foto; makanan dikenali oleh model deteksi gambar, jadi bisa saja ada yang terlewat atau salah jenis.

DATA ITEM (nilai per porsi, dari dataset lokal):
{_item_lines(items)}

TOTAL: {t['calories']:.0f} kkal | protein {t['protein_g']:.1f} g | karbohidrat {t['carbs_g']:.1f} g | lemak {t['fat_g']:.1f} g

CATATAN KETERSEDIAAN DATA: Dataset yang digunakan hanya memuat kalori, protein, lemak, dan karbohidrat. Serat, gula, dan natrium tidak tersedia; angka nol pada kolom tersebut adalah placeholder, bukan hasil pengukuran. Jangan menilai atau menyimpulkan kandungan serat, gula, maupun natrium.

FAKTA HASIL HITUNG (sudah benar, jangan dihitung ulang):
- Distribusi energi: protein {m['protein']}%, karbohidrat {m['carbs']}%, lemak {m['fat']}%  (anjuran: protein ≥10%, karbo 45–65%, lemak 20–35%)
- % acuan harian BPOM: energi {p['calories']}%, protein {p['protein_g']}%, lemak {p['fat_g']}%, karbo {p['carbs_g']}%
- Kelompok makanan ada: {present}
- Kelompok makanan belum ada: {missing}
- Peringatan:
{flags}

ATURAN KETAT:
1. Hanya gunakan angka yang tertulis di atas. Jangan menambah angka gizi baru dan jangan menghitung ulang.
2. Jangan gunakan angka serat, gula, atau natrium karena tidak tersedia di dataset.
3. Untuk item bertanda [perkiraan rata-rata kategori], sebut bahwa jenis spesifiknya tidak diketahui sehingga angkanya perkiraan kasar.
4. Jika ada item "TIDAK ADA di dataset", sebut bahwa gizinya tidak dihitung.
5. Saran harus berupa makanan yang lazim di Indonesia dan sesuai FAKTA (mis. sarankan sayur hanya bila sayur memang kurang; jangan sarankan menambah lemak jika lemak sudah tinggi).
6. Jangan memberi diagnosis medis. Bahasa Indonesia, ramah, tidak teknis. Maksimal 220 kata.

FORMAT (gunakan persis judul tebal ini):
**Ringkasan Hidangan**
1–2 kalimat.
**Evaluasi Keseimbangan Gizi**
2–4 poin berawalan "- " yang merujuk ke angka/fakta di atas (yang baik DAN yang perlu diperbaiki).
**Saran Penyesuaian Menu**
2–3 poin berawalan "- ", konkret dan praktis (sebut jenis makanan + kira-kira berapa porsi).
**Catatan**
1 kalimat: ini estimasi dari dataset dan hasil deteksi gambar, bukan pengukuran pasti.
""".strip()


# ─── Panggil Gemini ───────────────────────────────────────────────────────────
def _call_gemini(prompt: str, api_key: str) -> tuple[str | None, str]:
    """Return (teks, info_error). teks=None bila semua model gagal."""
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        return None, "Library `google-genai` belum terpasang (jalankan: pip install -U google-genai)."

    client = genai.Client(api_key=api_key)
    last_err = ""
    for model_name in _model_candidates():
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.3, max_output_tokens=4096),
            )
            text = (resp.text or "").strip()
            if text:
                return text, ""
            last_err = f"{model_name}: respons kosong"
        except Exception as e:  # model tidak ada / kuota / jaringan -> coba model berikutnya
            last_err = f"{model_name}: {e}"
    return None, last_err


# ─── Teks → HTML aman ─────────────────────────────────────────────────────────
def _inline(text: str) -> str:
    text = html.escape(text)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)


def _md_to_html(text: str) -> str:
    """Subset Markdown (judul tebal, bullet, nomor) -> HTML satu baris, tanpa baris kosong."""
    out, in_list = [], False

    def close():
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    for raw in text.split("\n"):
        line = raw.strip()
        if not line:
            close()
            continue
        line = re.sub(r"^#{1,4}\s*", "", line)

        if re.fullmatch(r"\*\*[^*]+\*\*:?", line):                     # judul bagian
            close()
            out.append(f'<p style="margin:0.9rem 0 0.25rem;font-weight:700">{_inline(line.rstrip(":"))}</p>')
        elif re.match(r"^([-*•]|\d+[.)])\s+", line):                    # bullet / nomor
            if not in_list:
                out.append("<ul style='margin:0.25rem 0 0.25rem 1.2rem;padding:0'>")
                in_list = True
            item = re.sub(r"^([-*•]|\d+[.)])\s+", "", line)
            out.append(f"<li style='margin-bottom:0.2rem'>{_inline(item)}</li>")
        else:
            close()
            out.append(f"<p style='margin:0.3rem 0'>{_inline(line)}</p>")
    close()
    return "".join(out)


# ─── Analisis lokal (tanpa LLM) ───────────────────────────────────────────────
def local_analysis_html(items: list[dict], insights: dict) -> str:
    """Ringkasan deterministik — selalu akurat karena murni dari dataset."""
    t, m, p = insights["totals"], insights["macro_pct"], insights["pct_harian"]
    present = ", ".join(GROUP_LABEL[g] for g in insights["groups_present"]) or "-"
    md = [
        "**Ringkasan Hidangan**",
        f"Hidangan mengandung {t['calories']:.0f} kkal ({p['calories']}% acuan harian) dari kelompok: {present}.",
        "**Keseimbangan Gizi**",
        f"- Distribusi energi: protein {m['protein']}%, karbohidrat {m['carbs']}%, lemak {m['fat']}%.",
        "- Data serat, gula, dan natrium tidak tersedia pada dataset sehingga tidak dievaluasi.",
    ]
    md += [f"- ⚠️ {f}" for f in insights["flags"]]
    md.append("**Saran Penyesuaian Menu**")
    sug = []
    if "sayur" in insights["groups_missing"]:
        sug.append("- Tambahkan 1 porsi sayur (mis. tumis kangkung, sop sayur, atau urap).")
    if "buah" in insights["groups_missing"]:
        sug.append("- Lengkapi dengan 1 porsi buah segar (mis. pepaya, jeruk, atau pisang).")
    if "lauk" in insights["groups_missing"]:
        sug.append("- Tambahkan lauk protein (mis. telur rebus, tempe, tahu, atau ikan bakar).")
    if "makanan_pokok" in insights["groups_missing"]:
        sug.append("- Tambahkan sumber karbohidrat secukupnya (mis. nasi, ubi, atau kentang rebus).")
    if t["sodium_mg"] > 800:
        sug.append("- Kurangi kuah/bumbu asin dan lauk olahan untuk menurunkan natrium.")
    if m["fat"] > 35:
        sug.append("- Ganti sebagian menu goreng dengan rebus/bakar/kukus.")
    md += sug or ["- Komposisi sudah cukup seimbang; pertahankan dan sesuaikan porsi dengan kebutuhan energimu."]
    if insights["generic_items"]:
        md.append("**Catatan**")
        md.append("Item berlabel kategori umum dihitung memakai rata-rata kategori sehingga angkanya perkiraan kasar; pilih jenis spesifiknya untuk hasil lebih akurat.")
    if insights["unknown_items"]:
        md.append("- Gizi item berikut tidak dapat dihitung: " + ", ".join(insights["unknown_items"]))
    return _md_to_html("\n".join(md))


# ─── Fungsi utama ─────────────────────────────────────────────────────────────
def get_nutrition_advice(nutrition_items: list[dict], insights: dict) -> str:
    """
    Kembalikan HTML analisis (satu string tanpa baris kosong).
    Dengan API key + model tersedia -> narasi Gemini; jika tidak -> analisis lokal + catatan.
    """
    api_key = _get_api_key()
    if not api_key:
        note = ("<p style='margin:0 0 0.5rem;opacity:.8'>ℹ️ API key Gemini belum diatur "
                "(env <code>GEMINI_API_KEY</code> atau <code>.streamlit/secrets.toml</code>). "
                "Menampilkan analisis otomatis dari dataset.</p>")
        return note + local_analysis_html(nutrition_items, insights)

    text, err = _call_gemini(_build_prompt(nutrition_items, insights), api_key)
    if text is None:
        note = (f"<p style='margin:0 0 0.5rem;opacity:.8'>ℹ️ Gemini tidak dapat dihubungi "
                f"({html.escape(err[:180])}). Menampilkan analisis otomatis dari dataset.</p>")
        return note + local_analysis_html(nutrition_items, insights)

    return _md_to_html(text)
