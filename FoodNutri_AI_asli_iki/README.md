# FoodNutri AI — YOLO11n

## Struktur
- `app.py`: antarmuka Streamlit
- `detector.py`: pemuatan dan inferensi YOLO
- `llm_advisor.py`: analisis Gemini dengan fallback lokal
- `nutrition_matcher.py`: pencocokan label dan kalkulasi gizi
- `models/best.pt`: model YOLO11n hasil training
- `data/nutrition_dataset.csv`: dataset gizi

## Menjalankan secara lokal
Disarankan Python 3.11 atau 3.12.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

Buka URL lokal yang ditampilkan Streamlit. Untuk kamera HP, buka URL jaringan komputer dari HP yang berada di jaringan Wi-Fi yang sama; atau deploy aplikasi ke hosting yang mendukung HTTPS.

## Gemini API (opsional)
Salin `.streamlit/secrets.toml.example` menjadi `.streamlit/secrets.toml`, lalu isi API key sendiri. Jangan unggah `secrets.toml` atau API key ke GitHub.

Tanpa API key, aplikasi tetap menampilkan analisis lokal berbasis dataset.

## Catatan penting
Model mendeteksi 5 kategori umum, bukan jenis masakan spesifik. Setelah deteksi, pilih jenis makanan yang sesuai pada panel penyesuaian agar estimasi gizi lebih masuk akal. Porsi tidak dapat ditentukan akurat hanya dari foto; ubah porsi berdasarkan perkiraan berat sebenarnya.

CSV yang disertakan hanya memiliki kolom kalori, protein, lemak, dan karbohidrat. Serat, gula, dan natrium ditampilkan sebagai tidak tersedia, bukan nol.
