"""
FoodNutri AI — detector.py
Pemuatan model YOLO, inferensi gambar, dan rendering bounding box.

Perbaikan utama dibanding versi sebelumnya (agar objek terdeteksi lebih banyak):
  1. Gambar dikirim sebagai objek PIL (RGB). Sebelumnya dikirim sebagai array numpy
     RGB, padahal Ultralytics menganggap array numpy sebagai BGR -> warna tertukar
     dan akurasi turun.
  2. Orientasi EXIF foto HP dikoreksi (lihat `prepare_image`).
  3. Default confidence diturunkan; `iou`, `max_det`, dan `imgsz` bisa diatur.
  4. Mode "Teliti": multi-skala (gambar penuh + potongan/tile yang saling tumpang
     tindih) lalu digabung dengan NMS. Berguna untuk piring berisi banyak item.
  5. Opsi TTA (augment) bawaan Ultralytics.
"""

import os
from pathlib import Path
import streamlit as st
from PIL import Image, ImageDraw, ImageFont, ImageOps

# ─── Konstanta ────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = os.getenv("FOODNUTRI_MODEL", str(BASE_DIR / "models" / "best.pt"))

# Warna per KELAS (bukan per urutan), supaya kategori yang sama selalu berwarna sama.
CLASS_COLORS = {
    "makanan_pokok": "#E0A030",
    "lauk":          "#D2492D",
    "sayur":         "#2E8B57",
    "buah":          "#8E44AD",
    "susu":          "#2F80C0",
}
FALLBACK_COLORS = ["#2E6F40", "#4A9B6F", "#1B5E20", "#388E3C", "#43A047", "#66BB6A"]

MAX_SIDE = 1920  # gambar terlalu besar diperkecil agar inferensi tidak lambat


# ─── Load model (cached) ──────────────────────────────────────────────────────
@st.cache_resource(show_spinner=False)
def load_model():
    """Muat model YOLO dari models/best.pt. Mengembalikan None jika belum ada."""
    if not os.path.isfile(MODEL_PATH):
        st.error(f"File model tidak ditemukan: {MODEL_PATH}. Pastikan best.pt berada di folder models/.")
        return None
    try:
        from ultralytics import YOLO
        model = YOLO(MODEL_PATH)
        # Tampilkan nama kelas aktual dari checkpoint untuk memudahkan verifikasi.
        st.sidebar.success(f"Model YOLO berhasil dimuat · {len(model.names)} kelas")
        st.sidebar.caption("Kelas: " + ", ".join(str(v) for v in model.names.values()))
        return model
    except Exception as e:
        st.error(f"Gagal memuat model YOLO: {e}")
        return None


# ─── Persiapan gambar ─────────────────────────────────────────────────────────
def prepare_image(img: Image.Image) -> Image.Image:
    """
    - Koreksi rotasi EXIF (foto HP sering tersimpan 'miring' + tag orientasi).
    - Konversi ke RGB.
    - Perkecil jika sisi terpanjang > MAX_SIDE.
    """
    img = ImageOps.exif_transpose(img)
    img = img.convert("RGB")
    w, h = img.size
    longest = max(w, h)
    if longest > MAX_SIDE:
        scale = MAX_SIDE / longest
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    return img


# ─── Utilitas geometri ────────────────────────────────────────────────────────
def _iou(a, b) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    if inter == 0:
        return 0.0
    area_a = (ax2 - ax1) * (ay2 - ay1)
    area_b = (bx2 - bx1) * (by2 - by1)
    return inter / float(area_a + area_b - inter)


def _contain(a, b) -> float:
    """Rasio irisan terhadap luas kotak yang LEBIH KECIL (membuang kotak serpihan tile)."""
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    smaller = min((ax2 - ax1) * (ay2 - ay1), (bx2 - bx1) * (by2 - by1))
    return inter / float(smaller) if smaller > 0 else 0.0


def _nms(dets: list[dict], iou_thr: float, contain_thr: float = 0.85) -> list[dict]:
    """NMS per-kelas. Kotak yang hampir seluruhnya berada di dalam kotak lain
    (skor lebih tinggi, kelas sama) dianggap duplikat."""
    dets = sorted(dets, key=lambda d: d["confidence"], reverse=True)
    kept: list[dict] = []
    for d in dets:
        dup = False
        for k in kept:
            if k["label"] != d["label"]:
                continue
            if _iou(d["bbox"], k["bbox"]) > iou_thr or _contain(d["bbox"], k["bbox"]) > contain_thr:
                dup = True
                break
        if not dup:
            kept.append(d)
    return kept


# ─── Inferensi ────────────────────────────────────────────────────────────────
def _predict_once(model, img: Image.Image, conf: float, iou: float, imgsz: int,
                  augment: bool, offset=(0, 0)) -> list[dict]:
    # PENTING: kirim PIL langsung (RGB). Jangan np.array
    results = model.predict(
    source=img,
    conf=0.35,
    iou=0.45,
    max_det=100,
    agnostic_nms=False,
    verbose=False
)
    out = []
    if not results:
        return out
    ox, oy = offset
    names = model.names
    for box in results[0].boxes:
        cls_id = int(box.cls[0].item())
        label = names.get(cls_id, f"class_{cls_id}") if isinstance(names, dict) else names[cls_id]
        x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
        out.append({
            "label": label,
            "confidence": float(box.conf[0].item()),
            "bbox": (x1 + ox, y1 + oy, x2 + ox, y2 + oy),
        })
    return out


def run_detection(
    model,
    pil_image: Image.Image,
    conf: float = 0.25,
    iou: float = 0.60,
    imgsz: int = 640,
    augment: bool = False,
    thorough: bool = False,
) -> list[dict]:
    """
    Jalankan deteksi YOLO.

    Args:
        conf:      ambang confidence (lebih rendah = lebih banyak objek).
        iou:       ambang IoU NMS bawaan YOLO (lebih tinggi = kotak yang tumpang tindih
                   lebih banyak dipertahankan, cocok untuk makanan yang berdempetan).
        imgsz:     resolusi inferensi (640 / 960 / 1280).
        augment:   TTA bawaan Ultralytics (lebih lambat, sering lebih sensitif).
        thorough:  mode multi-skala: gambar penuh + 4 tile tumpang tindih, digabung via NMS.

    Returns:
        list of {"label", "confidence", "bbox": (x1, y1, x2, y2)}
    """
    img = prepare_image(pil_image)
    dets = _predict_once(model, img, conf, iou, imgsz, augment)

    if thorough:
        w, h = img.size
        tw, th = int(w * 0.6), int(h * 0.6)   # tile 60% sisi, tumpang tindih ±20%
        for y0 in (0, h - th):
            for x0 in (0, w - tw):
                tile = img.crop((x0, y0, x0 + tw, y0 + th))
                dets += _predict_once(model, tile, conf, iou, imgsz, augment, offset=(x0, y0))

    dets = _nms(dets, iou_thr=max(0.5, iou))
    # urutkan kiri-atas -> kanan-bawah agar nomor item stabil
    dets.sort(key=lambda d: (d["bbox"][1] // 40, d["bbox"][0]))
    return dets


# ─── Render bounding box ──────────────────────────────────────────────────────
def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))


def _load_font(size: int):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "DejaVuSans-Bold.ttf",
        "arialbd.ttf",
        "Arial Bold.ttf",
    ):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def draw_boxes(pil_image: Image.Image, detections: list[dict]) -> Image.Image:
    """Gambar bounding box + label bernomor pada salinan gambar."""
    img = prepare_image(pil_image)
    if not detections:
        return img

    draw = ImageDraw.Draw(img, "RGBA")
    width, height = img.size

    font = _load_font(max(14, int(min(width, height) * 0.025)))  # skala mengikuti ukuran gambar
    box_thickness = max(2, int(min(width, height) * 0.004))

    for idx, det in enumerate(detections):
        x1, y1, x2, y2 = det["bbox"]
        color_hex = CLASS_COLORS.get(det["label"], FALLBACK_COLORS[idx % len(FALLBACK_COLORS)])
        color_rgb = _hex_to_rgb(color_hex)

        for t in range(box_thickness):
            draw.rectangle([x1 + t, y1 + t, x2 - t, y2 - t], outline=color_rgb)

        label_text = f"#{idx + 1} {det['label']} {det['confidence'] * 100:.0f}%"
        tb = draw.textbbox((0, 0), label_text, font=font)
        text_w, text_h = tb[2] - tb[0], tb[3] - tb[1]
        pad = 4

        label_y = y1 - text_h - pad * 2
        if label_y < 0:                       # mentok atas gambar -> taruh di dalam kotak
            label_y = y1
        label_x = min(max(0, x1), max(0, width - text_w - pad * 2))

        draw.rectangle(
            [label_x, label_y, label_x + text_w + pad * 2, label_y + text_h + pad * 2],
            fill=(*color_rgb, 225),
        )
        draw.text((label_x + pad, label_y + pad - tb[1]), label_text, fill=(255, 255, 255), font=font)

    return img
