import streamlit as st
from PIL import Image, ImageDraw, ImageEnhance
from streamlit_cropper import st_cropper
import io

# Konfigurasi Halaman
st.set_page_config(
    page_title="Penjana Gambar Pasport & Visa Malaysia",
    page_icon="🇲🇾",
    layout="wide"
)

st.markdown("""
    <style>
    .main-title {
        font-size: 2.2rem;
        color: #1E3A8A;
        font-weight: 700;
        text-align: center;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        font-size: 1rem;
        color: #4B5563;
        text-align: center;
        margin-bottom: 1.5rem;
    }
    </style>
""", unsafe_allow_html=True)

# Semakan rembg
try:
    from rembg import remove, new_session
    REMBG_AVAILABLE = True
except ImportError:
    REMBG_AVAILABLE = False

@st.cache_resource
def get_rembg_session():
    if REMBG_AVAILABLE:
        return new_session("u2net")
    return None

# --- PRESET DOKUMEN MALAYSIA ---
# Saiz pada 300 DPI: (lebar_px, tinggi_px, kod_warna_bg, keterangan)
PRESETS = {
    "Passport (White background) (35 × 50 mm)": (413, 591, (255, 255, 255, 255), "Putih"),
    "Passport (Blue background) (35 × 50 mm)": (413, 591, (0, 114, 206, 255), "Biru"),
    "Visa (White background) (35 × 50 mm)": (413, 591, (255, 255, 255, 255), "Putih"),
    "Visa (Blue background) (35 × 50 mm)": (413, 591, (0, 114, 206, 255), "Biru"),
    "APEC Business Travel Card (35 × 50 mm)": (413, 591, (255, 255, 255, 255), "Putih"),
    "eVisa (35 × 50 mm)": (413, 591, (255, 255, 255, 255), "Putih"),
    "Visa (White background) (35 × 45 mm)": (413, 531, (255, 255, 255, 255), "Putih"),
    "Visa (Blue background) (35 × 45 mm)": (413, 531, (0, 114, 206, 255), "Biru"),
}

def remove_bg_cached(img_bytes):
    """Buang latar belakang dengan saiz terkawal supaya jimat RAM"""
    img = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
    max_dim = 1200
    w, h = img.size
    if max(w, h) > max_dim:
        ratio = max_dim / float(max(w, h))
        img = img.resize((int(w * ratio), int(h * ratio)), Image.Resampling.LANCZOS)
    session = get_rembg_session()
    return remove(img, session=session).convert("RGBA")

def draw_guidelines(img_rgb):
    """Lukis garis biru penanda atas kepala & dagu"""
    guide = img_rgb.copy()
    draw = ImageDraw.Draw(guide)
    w, h = guide.size
    top_y = int(h * 0.16)
    chin_y = int(h * 0.72)
    draw.line([(int(w * 0.2), top_y), (int(w * 0.8), top_y)], fill=(37, 99, 235), width=3)
    draw.line([(int(w * 0.2), chin_y), (int(w * 0.8), chin_y)], fill=(37, 99, 235), width=3)
    draw.line([(w // 2, 0), (w // 2, h)], fill=(147, 197, 253), width=1)
    return guide

def create_enhancements(base_img):
    """Jana 6 variasi tona gambar seperti di 123passportphoto"""
    variants = {}
    variants["Original"] = base_img
    
    # 1. Cerah sikit
    variants["Enhancement 1 (Cerah)"] = ImageEnhance.Brightness(base_img).enhance(1.08)
    
    # 2. Cerah + Kontras lembut
    e2 = ImageEnhance.Brightness(base_img).enhance(1.10)
    variants["Enhancement 2 (Studio)"] = ImageEnhance.Contrast(e2).enhance(1.08)
    
    # 3. Tajam + Jelas
    e3 = ImageEnhance.Sharpness(base_img).enhance(1.35)
    variants["Enhancement 3 (Tajam)"] = ImageEnhance.Contrast(e3).enhance(1.05)
    
    # 4. Cerah + Lebih berseri (Color + Brightness)
    e4 = ImageEnhance.Brightness(base_img).enhance(1.14)
    variants["Enhancement 4 (Berseri)"] = ImageEnhance.Color(e4).enhance(1.08)
    
    # 5. Kontras tinggi + Tajam
    e5 = ImageEnhance.Contrast(base_img).enhance(1.12)
    variants["Enhancement 5 (High Contrast)"] = ImageEnhance.Sharpness(e5).enhance(1.20)
    
    return variants

def generate_4r_sheet(passport_img):
    """Susun 6 keping dalam kertas 4R (1800x1200 px @ 300 DPI)"""
    pw, ph = passport_img.size
    sheet_w, sheet_h = 1800, 1200
    sheet = Image.new("RGB", (sheet_w, sheet_h), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    
    cols, rows = 3, 2
    margin_x = (sheet_w - (cols * pw)) // (cols + 1)
    margin_y = (sheet_h - (rows * ph)) // (rows + 1)
    
    for r in range(rows):
        for c in range(cols):
            x = margin_x + c * (pw + margin_x)
            y = margin_y + r * (ph + margin_y)
            sheet.paste(passport_img, (x, y))
            draw.rectangle([x-1, y-1, x + pw + 1, y + ph + 1], outline=(200, 200, 200), width=1)
    return sheet

# --- UI UTAMA ---
st.markdown('<div class="main-title">🇲🇾 Penjana Gambar Pasport & Visa Malaysia</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Pilih jenis dokumen, crop ikut garis panduan, pilih enhancement, dan muat turun!</div>', unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs([
    "1️⃣ Pilih Jenis & Upload",
    "2️⃣ Crop Gambar",
    "3️⃣ Enhancement",
    "4️⃣ Muat Turun & Cetak 4R"
])

with tab1:
    st