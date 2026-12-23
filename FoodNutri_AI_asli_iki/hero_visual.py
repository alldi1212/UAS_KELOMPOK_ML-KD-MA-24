"""
FoodNutri AI — hero_visual.py
Pengganti kartu hijau "Pratinjau Deteksi Cerdas" di hero: ilustrasi piring gizi seimbang
(konsep "Isi Piringku") di atas latar hijau muda, lengkap dengan kartu info kecil.

Dipakai oleh app.py:
    from hero_visual import HERO_CSS, hero_visual_html
    st.markdown("<style>" + HERO_CSS + "</style>", unsafe_allow_html=True)
    ... di dalam markup hero:  {hero_visual_html()}

Foto sendiri (opsional): simpan sebagai  assets/hero-food.jpg  (atau .png/.webp)
di folder yang sama dengan app.py -> otomatis tampil sebagai lingkaran menggantikan ilustrasi.
Semua gambar disisipkan sebagai data-URI, jadi aman dirender oleh st.markdown.
"""
import base64
import math
import os
import random

# ─── helper ───────────────────────────────────────────────────────────────────
def _uri(svg: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode()


def _flat(html: str) -> str:
    """Satu baris tanpa indentasi/baris kosong -> aman untuk Markdown Streamlit."""
    return " ".join(l.strip() for l in html.splitlines() if l.strip())


def _photo_uri():
    for ext, mime in (("jpg", "jpeg"), ("jpeg", "jpeg"), ("png", "png"), ("webp", "webp")):
        p = os.path.join("assets", f"hero-food.{ext}")
        if os.path.exists(p):
            with open(p, "rb") as f:
                return f"data:image/{mime};base64," + base64.b64encode(f.read()).decode()
    return None


# ─── ilustrasi piring (SVG) ───────────────────────────────────────────────────
def _plate_group() -> str:
    random.seed(7)

    def grains():
        out = []
        for _ in range(46):
            a = random.uniform(0, 2 * math.pi); r = random.random() ** .6
            x = 265 + math.cos(a) * r * 46; y = 132 + math.sin(a) * r * 30 - 8 * (1 - r)
            c = random.choice(["#FFFFFF", "#F4E9C8", "#FFFDF2", "#E9DBB4"])
            out.append(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="4.6" ry="1.9" transform="rotate({random.randint(0,180)} {x:.1f} {y:.1f})" fill="{c}" opacity=".9"/>')
        return "".join(out)

    def crisp():
        out = []
        for _ in range(26):
            a = random.uniform(0, 2 * math.pi); r = random.random() ** .7
            x = 258 + math.cos(a) * r * 38; y = 272 + math.sin(a) * r * 24
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{random.uniform(1,2.4):.1f}" fill="{random.choice(["#F2C27A","#7A3E10","#B8691F"])}" opacity=".7"/>')
        return "".join(out)

    def leaf(cx, cy, ang, g):
        return (f'<g transform="rotate({ang} {cx} {cy})"><ellipse cx="{cx}" cy="{cy-22}" rx="22" ry="38" fill="url(#{g})"/>'
                f'<path d="M{cx} {cy+10} V{cy-52}" stroke="#E4F5C8" stroke-width="2" opacity=".7"/>'
                f'<path d="M{cx} {cy-14} l-9 -10 M{cx} {cy-14} l9 -10 M{cx} {cy-30} l-8 -9 M{cx} {cy-30} l8 -9" stroke="#E4F5C8" stroke-width="1.4" opacity=".6" fill="none"/></g>')

    def floret(cx, cy, s=1.0):
        pts = [(0, -8), (-11, 0), (11, 0), (-6, 8), (7, 8), (0, 1)]
        c = "".join(f'<circle cx="{cx+x*s:.1f}" cy="{cy+y*s:.1f}" r="{10*s:.1f}" fill="url(#gBroc)"/>' for x, y in pts)
        return f'<rect x="{cx-4*s:.1f}" y="{cy+8*s:.1f}" width="{8*s:.1f}" height="{16*s:.1f}" rx="3" fill="#B5D98A"/>{c}'

    def tomato_slice(cx, cy):
        seg = "".join(f'<ellipse cx="{cx+math.cos(a)*9:.1f}" cy="{cy+math.sin(a)*9:.1f}" rx="4" ry="2.6" transform="rotate({math.degrees(a):.0f} {cx+math.cos(a)*9:.1f} {cy+math.sin(a)*9:.1f})" fill="#FFB8A8"/>' for a in [i * math.pi / 3 for i in range(6)])
        return f'<circle cx="{cx}" cy="{cy}" r="17" fill="url(#gTom)"/><circle cx="{cx}" cy="{cy}" r="13" fill="#E8483A" opacity=".85"/>{seg}'

    def orange(cx, cy):
        seg = "".join(f'<path d="M{cx} {cy} L{cx+math.cos(a)*19:.1f} {cy+math.sin(a)*19:.1f}" stroke="#FFE2B0" stroke-width="1.6"/>' for a in [i * math.pi / 4 for i in range(8)])
        return f'<circle cx="{cx}" cy="{cy}" r="26" fill="#F7A23B"/><circle cx="{cx}" cy="{cy}" r="22" fill="url(#gOra)"/>{seg}<circle cx="{cx}" cy="{cy}" r="3" fill="#FFE2B0"/>'

    def grapes(cx, cy):
        pts = [(0, 0), (-10, 8), (10, 8), (-20, 16), (0, 17), (20, 16), (-10, 26), (10, 26)]
        c = "".join(f'<circle cx="{cx+x}" cy="{cy+y}" r="9" fill="url(#gGra)"/><circle cx="{cx+x-3}" cy="{cy+y-3}" r="2.2" fill="#fff" opacity=".45"/>' for x, y in pts)
        return f'<path d="M{cx} {cy-2} q4 -10 12 -12" stroke="#5E8F3A" stroke-width="3" fill="none" stroke-linecap="round"/>{c}'

    return (
        '<ellipse cx="200" cy="372" rx="150" ry="15" fill="#123B25" opacity=".25" filter="url(#blur)"/>'
        '<circle cx="200" cy="196" r="186" fill="url(#gPl)" stroke="#E4DECD" stroke-width="2"/>'
        '<circle cx="200" cy="196" r="152" fill="#FBF9F2" stroke="#EAE4D3" stroke-width="2"/>'
        '<g stroke="#E4DCC6" stroke-width="2.5" stroke-dasharray="3 7" stroke-linecap="round" fill="none"><path d="M200 66V326"/><path d="M200 196H330"/><path d="M70 252H200"/></g>'
        '<ellipse cx="270" cy="150" rx="56" ry="36" fill="#000" opacity=".08"/>'
        f'<ellipse cx="265" cy="136" rx="56" ry="40" fill="url(#gRice)"/>{grains()}'
        '<ellipse cx="262" cy="292" rx="50" ry="22" fill="#000" opacity=".08"/>'
        f'<path d="M214 268C212 242 246 232 272 240C298 248 308 274 292 292C276 310 226 302 214 268Z" fill="url(#gChk)"/>{crisp()}'
        '<path d="M226 252C238 244 256 242 270 246" stroke="#F6D49A" stroke-width="4" stroke-linecap="round" fill="none" opacity=".55"/>'
        '<g transform="rotate(35 300 306)"><rect x="288" y="298" width="32" height="10" rx="5" fill="#F3E9D2"/><circle cx="321" cy="303" r="7" fill="#F3E9D2"/><circle cx="321" cy="311" r="6" fill="#EADFC4"/></g>'
        '<g fill="#4FA64B"><ellipse cx="228" cy="312" rx="9" ry="4" transform="rotate(-30 228 312)"/><ellipse cx="240" cy="318" rx="9" ry="4" transform="rotate(20 240 318)"/></g>'
        f'{leaf(120,128,-70,"gL1")}{leaf(130,125,-20,"gL2")}{leaf(135,132,35,"gL1")}{leaf(112,138,-120,"gL2")}'
        f'{floret(108,214,1)}{floret(142,222,.85)}{tomato_slice(168,176)}'
        f'{orange(104,294)}{grapes(160,276)}'
    )


def _art_svg() -> str:
    defs = (
        '<defs>'
        '<linearGradient id="gBlob" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#E4EFDA"/><stop offset="1" stop-color="#C9DFC0"/></linearGradient>'
        '<radialGradient id="gPl" cx="38%" cy="32%" r="80%"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#EFE9DA"/></radialGradient>'
        '<radialGradient id="gRice" cx="40%" cy="30%" r="80%"><stop offset="0" stop-color="#FFFEF6"/><stop offset="1" stop-color="#E7DAB4"/></radialGradient>'
        '<linearGradient id="gL1" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#93D77A"/><stop offset="1" stop-color="#3B9644"/></linearGradient>'
        '<linearGradient id="gL2" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#6FC25F"/><stop offset="1" stop-color="#2C8439"/></linearGradient>'
        '<radialGradient id="gBroc" cx="40%" cy="35%" r="70%"><stop offset="0" stop-color="#63BE5F"/><stop offset="1" stop-color="#2E7D32"/></radialGradient>'
        '<radialGradient id="gChk" cx="35%" cy="30%" r="80%"><stop offset="0" stop-color="#E9AE5A"/><stop offset="1" stop-color="#92501B"/></radialGradient>'
        '<radialGradient id="gOra" cx="38%" cy="32%" r="75%"><stop offset="0" stop-color="#FFC962"/><stop offset="1" stop-color="#EA7A1D"/></radialGradient>'
        '<radialGradient id="gTom" cx="38%" cy="32%" r="75%"><stop offset="0" stop-color="#FF7F70"/><stop offset="1" stop-color="#C62F22"/></radialGradient>'
        '<radialGradient id="gGra" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#A874D1"/><stop offset="1" stop-color="#5A2D86"/></radialGradient>'
        '<filter id="blur" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="9"/></filter>'
        '</defs>'
    )
    blob = (
        '<path d="M300 14C410 8 506 84 508 200c2 90-34 130-60 186-26 56-96 126-196 116C150 492 38 446 16 340-4 240 44 168 94 112 144 56 214 20 300 14Z" fill="url(#gBlob)"/>'
        '<path d="M300 40C396 36 482 100 484 204c2 84-30 122-54 174-24 52-88 112-178 104C158 474 60 434 40 340 22 252 64 184 110 134 156 84 224 44 300 40Z" fill="none" stroke="#fff" stroke-width="2" opacity=".7" stroke-dasharray="2 9" stroke-linecap="round"/>'
    )
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 520">{defs}{blob}'
            f'<g transform="translate(52 48) scale(1.04)">{_plate_group()}</g></svg>')


def _deco_svgs() -> dict:
    head = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s">'
    return {
        "d1": head % "0 0 40 40" + '<defs><radialGradient id="t" cx="38%" cy="32%" r="75%"><stop offset="0" stop-color="#FF8374"/><stop offset="1" stop-color="#C62F22"/></radialGradient></defs><circle cx="20" cy="23" r="14" fill="url(#t)"/><path d="M20 10l-5 4 5-1 5 1z M20 9l-2 -5 M20 9l3 -4" fill="#3B9A44" stroke="#3B9A44" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/><circle cx="15" cy="19" r="3" fill="#fff" opacity=".4"/></svg>',
        "d2": head % "0 0 40 40" + '<path d="M6 34C4 16 16 5 35 5c1 19-9 31-29 29z" fill="#4FA64B"/><path d="M8 32C16 22 24 14 31 9" stroke="#C8EBB0" stroke-width="2" fill="none" stroke-linecap="round"/></svg>',
        "d3": head % "0 0 64 28" + '<path d="M4 6C20 2 46 8 60 20c-18 4-42 0-56-14z" fill="#D2352B"/><path d="M4 6C2 3 3 1 6 1" stroke="#3B9A44" stroke-width="3" fill="none" stroke-linecap="round"/><path d="M12 6c14 0 30 4 42 12" stroke="#FF7C6E" stroke-width="2" fill="none" opacity=".6" stroke-linecap="round"/></svg>',
        "d4": head % "0 0 40 40" + '<path d="M6 8c-3-2-3-5 0-6 3 0 4 3 2 5M10 6c2-4 6-4 6 0" stroke="#3B9A44" stroke-width="3" fill="none" stroke-linecap="round"/><path d="M8 10C20 8 34 22 36 34 24 36 10 24 8 10z" fill="#F08A24"/><path d="M16 16l5 1M20 22l5 1M25 27l4 1" stroke="#C86A12" stroke-width="1.6" stroke-linecap="round"/></svg>',
    }


# ─── HTML & CSS ───────────────────────────────────────────────────────────────
def hero_visual_html(kcal_example: int = 485) -> str:
    photo = _photo_uri()
    art = _uri(_art_svg())
    deco = {k: _uri(v) for k, v in _deco_svgs().items()}
    photo_html = f'<img class="fn-hv-photo" src="{photo}" alt="Foto makanan sehat">' if photo else ""
    decos = "".join(f'<img class="fn-hv-deco {k}" src="{u}" alt="">' for k, u in deco.items())
    return _flat(f'''
    <div class="fn-hv">
      <img class="fn-hv-art" src="{art}" alt="Ilustrasi piring gizi seimbang berisi sayur, buah, nasi, dan lauk">
      {photo_html}{decos}
      <div class="fn-hv-chip c1"><i style="--c:#2E8B57"></i><div><b>Sayur &amp; buah</b><span>Isi ½ piringmu</span></div></div>
      <div class="fn-hv-chip c2"><i style="--c:#E0A030"></i><div><b>Makanan pokok</b><span>Sumber karbohidrat</span></div></div>
      <div class="fn-hv-chip c3"><i style="--c:#D2492D"></i><div><b>Lauk pauk</b><span>Sumber protein</span></div></div>
      <div class="fn-hv-chip c4"><div class="kc">🔥</div><div><b>{kcal_example} kkal</b><span>Contoh estimasi 1 porsi</span></div></div>
    </div>''')


HERO_CSS = """
.fn-hv{position:relative;width:100%;max-width:500px;aspect-ratio:1/1;margin-left:auto}
.fn-hv-art{position:absolute;inset:0;width:100%;height:100%;filter:drop-shadow(0 18px 24px rgba(18,59,37,.16))}
.fn-hv-photo{position:absolute;left:14%;top:13%;width:72%;aspect-ratio:1/1;object-fit:cover;border-radius:50%;border:8px solid #fff;box-shadow:0 18px 40px rgba(18,59,37,.25)}
.fn-hv-deco{position:absolute;filter:drop-shadow(0 8px 8px rgba(18,59,37,.2));animation:fnHvFloat 5.5s ease-in-out infinite}
.fn-hv-deco.d1{right:2%;top:7%;width:56px;height:56px}
.fn-hv-deco.d2{left:5%;top:4%;width:46px;height:46px;animation-delay:.8s}
.fn-hv-deco.d3{left:0;bottom:12%;width:76px;height:34px;animation-delay:1.5s}
.fn-hv-deco.d4{right:3%;bottom:20%;width:50px;height:50px;animation-delay:2.2s}
@keyframes fnHvFloat{0%,100%{transform:translateY(0) rotate(0)}50%{transform:translateY(-8px) rotate(5deg)}}
.fn-hv-chip{position:absolute;display:flex;align-items:center;gap:.6rem;background:#fff;border:1px solid #ece7d8;border-radius:16px;padding:.55rem .85rem;box-shadow:0 12px 28px rgba(30,55,34,.14);line-height:1.25}
.fn-hv-chip i{width:.7rem;height:.7rem;border-radius:50%;background:var(--c);flex:none}
.fn-hv-chip b{display:block;font-size:.8rem;color:#17251b}
.fn-hv-chip span{display:block;font-size:.66rem;color:#6a786a}
.fn-hv-chip .kc{width:34px;height:34px;border-radius:10px;background:#E6F1DD;display:flex;align-items:center;justify-content:center;font-size:1.05rem;flex:none}
.fn-hv-chip.c1{left:-3%;top:30%}
.fn-hv-chip.c2{right:-2%;top:22%}
.fn-hv-chip.c3{right:0;top:56%}
.fn-hv-chip.c4{left:12%;bottom:3%}
@media(max-width:900px){
  .fn-hv{max-width:420px;margin:0 auto}
  .fn-hv-chip{padding:.4rem .65rem}.fn-hv-chip b{font-size:.72rem}.fn-hv-chip span{font-size:.6rem}
  .fn-hv-chip.c1{left:0}.fn-hv-chip.c2{right:0}.fn-hv-chip.c3{right:2%}
}
@media(prefers-reduced-motion:reduce){.fn-hv-deco{animation:none}}
"""
