import streamlit as st
import numpy as np
from PIL import Image, ImageDraw, ImageOps
import io

# Konfigurasi Halaman Streamlit
st.set_page_config(
    page_title="Penjana Gambar Pasport Malaysia",
    page_icon="🇲🇾",
    layout="wide"
)

# Visual Styling CSS
st.markdown("""
    <style>
    .main-title {
        font-size: 2.2rem;
        color: #1E3A8A;
        font-weight: 700;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .sub-title {
        font-size: 1rem;
        color: #4B5563;
        text-align: center;
        margin-bottom: 2rem;
    }
    </style>
""", unsafe_allow_html=True)

# Semakan modul rembg
try:
    from rembg import remove, new_session
    REMBG_AVAILABLE = True
except ImportError:
    REMBG_AVAILABLE = False

# SPESIFIKASI PASPORT MALAYSIA (300 DPI)
# 35mm x 50mm -> 413px x 591px
PASSPORT_WIDTH = 413
PASSPORT_HEIGHT = 591

@st.cache_resource
def get_rembg_session():
    if REMBG_AVAILABLE:
        return new_session("u2net")
    return None

def detect_subject_bbox(subject_rgba):
    """Mendapatkan koordinat subjek manusia berasaskan saluran Alpha (Tanpa OpenCV)"""
    alpha = subject_rgba.split()[-1]
    bbox = alpha.getbbox()
    return bbox

def process_passport_image(image_input, perform_bg_remove, scale_factor, shift_x, shift_y):
    # 1. Hadkan dimensi gambar asal maksima 1400px untuk kelancaran RAM
    max_dim = 1400
    w, h = image_input.size
    if max(w, h) > max_dim:
        scale_ratio = max_dim / float(max(w, h))
        new_w = int(w * scale_ratio)
        new_h = int(h * scale_ratio)
        working_img = image_input.resize((new_w, new_h), Image.Resampling.LANCZOS)
    else:
        working_img = image_input.copy()

    # 2. Buang latar belakang menggunakan AI rembg
    if perform_bg_remove and REMBG_AVAILABLE:
        session = get_rembg_session()
        subject_img = remove(working_img, session=session).convert("RGBA")
    else:
        subject_img = working_img.convert("RGBA")
    
    img_w, img_h = subject_img.size
    subject_bbox = detect_subject_bbox(subject_img)
    
    # 3. Pengiraan pusat subjek & saiz pemotongan
    if subject_bbox is not None and perform_bg_remove:
        bx1, by1, bx2, by2 = subject_bbox
        bw = bx2 - bx1
        bh = by2 - by1
        
        # Anggarkan pusat muka di 25% dari bahagian atas subjek
        center_x = (bx1 + bx2) / 2 + shift_x
        center_y = by1 + (bh * 0.25) + shift_y
        
        crop_h = (bh * 0.75) / scale_factor
        crop_w = crop_h * (PASSPORT_WIDTH / PASSPORT_HEIGHT)
    else:
        center_x = (img_w / 2) + shift_x
        center_y = (img_h * 0.40) + shift_y
        crop_h = (min(img_h, img_w * (PASSPORT_HEIGHT / PASSPORT_WIDTH)) * 0.85) / scale_factor
        crop_w = crop_h * (PASSPORT_WIDTH / PASSPORT_HEIGHT)

    # Titik sempadan pemotongan (crop)
    left = int(center_x - (crop_w / 2))
    top = int(center_y - (crop_h * 0.35))
    right = int(left + crop_w)
    bottom = int(top + crop_h)
    
    # Tambah padding jika crop terkeluar dari imej asal
    pad_left = max(0, -left)
    pad_top = max(0, -top)
    pad_right = max(0, right - img_w)
    pad_bottom = max(0, bottom - img_h)
    
    if pad_left or pad_top or pad_right or pad_bottom:
        subject_img = ImageOps.expand(subject_img, border=(pad_left, pad_top, pad_right, pad_bottom), fill=(0, 0, 0, 0))
        left += pad_left
        right += pad_left
        top += pad_top
        bottom += pad_top

    cropped = subject_img.crop((left, top, right, bottom))
    resized_subject = cropped.resize((PASSPORT_WIDTH, PASSPORT_HEIGHT), Image.Resampling.LANCZOS)
    
    # 4. Tampal di atas canvas putih bersih
    canvas = Image.new("RGBA", (PASSPORT_WIDTH, PASSPORT_HEIGHT), (255, 255, 255, 255))
    canvas.paste(resized_subject, (0, 0), resized_subject)
    
    return canvas.convert("RGB")

def draw_guidelines(image_passport):
    """Garis panduan standard Imigresen Malaysia (IMI)"""
    overlay_img = image_passport.copy()
    draw = ImageDraw.Draw(overlay_img)
    w, h = PASSPORT_WIDTH, PASSPORT_HEIGHT
    
    # Margin atas kepala (10mm -> ~20% ketinggian)
    top_margin_y = int(h * 0.20)
    draw.line([(0, top_margin_y), (w, top_margin_y)], fill=(239, 68, 68), width=2)
    
    # Garis kedudukan dagu
    chin_y = int(h * 0.78)
    draw.line([(0, chin_y), (w, chin_y)], fill=(239, 68, 68), width=2)
    
    # Garis tengah simetri
    draw.line([(w // 2, 0), (w // 2, h)], fill=(59, 130, 246), width=1)
    
    return overlay_img

def generate_4r_sheet(passport_img):
    """Menyusun 6 keping gambar pasport dalam saiz cetakan 4R (1800x1200 px @ 300DPI)"""
    sheet_w, sheet_h = 1800, 1200
    sheet = Image.new("RGB", (sheet_w, sheet_h), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    
    cols, rows = 3, 2
    margin_x = (sheet_w - (cols * PASSPORT_WIDTH)) // (cols + 1)
    margin_y = (sheet_h - (rows * PASSPORT_HEIGHT)) // (rows + 1)
    
    for r in range(rows):
        for c in range(cols):
            x = margin_x + c * (PASSPORT_WIDTH + margin_x)
            y = margin_y + r * (PASSPORT_HEIGHT + margin_y)
            sheet.paste(passport_img, (x, y))
            draw.rectangle([x-1, y-1, x + PASSPORT_WIDTH + 1, y + PASSPORT_HEIGHT + 1], outline=(200, 200, 200), width=1)
            
    return sheet

# --- Paparan Web ---
st.markdown('<div class="main-title">🇲🇾 Penjana Gambar Pasport Malaysia</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Cipta gambar pasport mengikut saiz rasmi 35mm x 50mm (Jabatan Imigresen Malaysia)</div>', unsafe_allow_html=True)

with st.expander("📌 Lihat Keperluan Rasmi Gambar Pasport Malaysia"):
    st.markdown("""
    - **Saiz Gambar:** 35 mm x 50 mm (Nisbah 7:10 / 413 x 591 piksel pada 300 DPI).
    - **Latar Belakang:** Putih bersih (*Plain White* - RGB 255, 255, 255).
    - **Saiz Muka:** Ketinggian muka mestilah merangkumi sekitar 50% - 60% tinggi gambar.
    - **Margin Atas:** Ruang di atas kepala dianggarkan sekitar 10 mm.
    """)

# Sidebar Kawalan
st.sidebar.header("⚙️ Tetapan & Kawalan")
uploaded_file = st.sidebar.file_uploader("Muat Naik Gambar Asal", type=["jpg", "jpeg", "png"])

use_ai_bg = st.sidebar.checkbox("Buang Latar Belakang (AI)", value=True)

st.sidebar.subheader("🔍 Pelarasan Manual")
scale = st.sidebar.slider("Saiz Zoom / Skala", min_value=0.5, max_value=2.0, value=1.0, step=0.05)
shift_x = st.sidebar.slider("Anjakan Kiri / Kanan (X)", min_value=-250, max_value=250, value=0, step=5)
shift_y = st.sidebar.slider("Anjakan Atas / Bawah (Y)", min_value=-250, max_value=250, value=0, step=5)

show_guides = st.sidebar.checkbox("Tunjukkan Garis Panduan IMI", value=True)

if uploaded_file is not None:
    raw_image = Image.open(uploaded_file)
    
    col1, col2, col3 = st.columns([1, 1, 1.2])
    
    with col1:
        st.subheader("1. Gambar Asal")
        st.image(raw_image, use_container_width=True)
        
    with st.spinner("Memproses gambar pasport..."):
        final_passport = process_passport_image(
            raw_image, 
            perform_bg_remove=use_ai_bg,
            scale_factor=scale,
            shift_x=shift_x,
            shift_y=shift_y
        )
    
    with col2:
        st.subheader("2. Hasil Pasport (35x50mm)")
        display_img = draw_guidelines(final_passport) if show_guides else final_passport
        st.image(display_img, caption="Pra-tonton Hasil (413x591 px @ 300DPI)", use_container_width=True)
        
        buf_single = io.BytesIO()
        final_passport.save(buf_single, format="JPEG", quality=95, dpi=(300, 300))
        st.download_button(
            label="💾 Muat Turun Pasport (JPG)",
            data=buf_single.getvalue(),
            file_name="passport_malaysia_35x50.jpg",
            mime="image/jpeg",
            use_container_width=True
        )

    with col3:
        st.subheader("3. Helaian Cetak 4R (6 Keping)")
        sheet_4r = generate_4r_sheet(final_passport)
        st.image(sheet_4r, caption="Helaian Cetakan 4R Sedia Dicetak", use_container_width=True)
        
        buf_4r = io.BytesIO()
        sheet_4r.save(buf_4r, format="JPEG", quality=95, dpi=(300, 300))
        st.download_button(
            label="🖨️ Muat Turun Helaian Cetak 4R (JPG)",
            data=buf_4r.getvalue(),
            file_name="passport_malaysia_4R_sheet.jpg",
            mime="image/jpeg",
            use_container_width=True
        )
else:
    st.info("👈 Sila muat naik gambar berformat JPG atau PNG di sidebar sebelah kiri untuk bermula.")