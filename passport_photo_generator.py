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
    """Jana 6 variasi tona gambar"""
    variants = {}
    variants["Original"] = base_img
    variants["Enhancement 1 (Cerah)"] = ImageEnhance.Brightness(base_img).enhance(1.08)
    
    e2 = ImageEnhance.Brightness(base_img).enhance(1.10)
    variants["Enhancement 2 (Studio)"] = ImageEnhance.Contrast(e2).enhance(1.08)
    
    e3 = ImageEnhance.Sharpness(base_img).enhance(1.35)
    variants["Enhancement 3 (Tajam)"] = ImageEnhance.Contrast(e3).enhance(1.05)
    
    e4 = ImageEnhance.Brightness(base_img).enhance(1.14)
    variants["Enhancement 4 (Berseri)"] = ImageEnhance.Color(e4).enhance(1.08)
    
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
            draw.rectangle([x - 1, y - 1, x + pw + 1, y + ph + 1], outline=(200, 200, 200), width=1)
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
    st.subheader("Pilih Jenis Dokumen Malaysia")
    selected_preset = st.radio(
        "Senarai saiz & warna latar belakang:",
        list(PRESETS.keys()),
        index=0
    )
    target_w, target_h, bg_color, bg_label = PRESETS[selected_preset]
    st.info(f"Saiz dipilih: **{target_w} × {target_h} px** (300 DPI) | Latar Belakang: **{bg_label}**")
    
    uploaded_file = st.file_uploader("Muat naik gambar asal (JPG / PNG):", type=["jpg", "jpeg", "png"])
    use_ai_bg = st.checkbox("Buang & tukar latar belakang secara automatik (AI)", value=REMBG_AVAILABLE)

if uploaded_file is not None:
    file_bytes = uploaded_file.getvalue()
    
    if use_ai_bg and REMBG_AVAILABLE:
        if "processed_key" not in st.session_state or st.session_state["processed_key"] != (file_bytes, selected_preset):
            with st.spinner("Sedang menukar latar belakang dengan AI..."):
                subject_rgba = remove_bg_cached(file_bytes)
                st.session_state["subject_rgba"] = subject_rgba
                st.session_state["processed_key"] = (file_bytes, selected_preset)
        base_rgba = st.session_state["subject_rgba"]
    else:
        base_rgba = Image.open(io.BytesIO(file_bytes)).convert("RGBA")
        
    bg_layer = Image.new("RGBA", base_rgba.size, bg_color)
    bg_layer.paste(base_rgba, (0, 0), base_rgba)
    composed_rgb = bg_layer.convert("RGB")

    with tab2:
        st.subheader("Crop & Laraskan Kedudukan Gambar")
        
        mode_crop = st.radio(
            "Pilih cara crop:",
            ["Guna Slider (Paling Stabil)", "Guna Kotak Seret (st_cropper)"],
            horizontal=True
        )
        
        col_crop, col_prev = st.columns([1.8, 1])
        
        if mode_crop == "Guna Kotak Seret (st_cropper)":
            with col_crop:
                st.caption("Tarik bucu atau geser kotak biru di atas gambar.")
                disp_img = composed_rgb.copy()
                disp_img.thumbnail((600, 600))
                aspect_ratio = (target_w, target_h)
                cropped_img = st_cropper(
                    disp_img,
                    realtime_update=True,
                    box_color="#2563EB",
                    aspect_ratio=aspect_ratio,
                    key="passport_cropper"
                )
            final_resized = cropped_img.resize((target_w, target_h), Image.Resampling.LANCZOS)
        else:
            with col_crop:
                st.caption("Laraskan slider untuk zoom dan gerakkan muka ke tengah garis biru.")
                zoom = st.slider("🔍 Zoom", min_value=0.5, max_value=2.5, value=1.0, step=0.05)
                shift_x = st.slider("↔️ Kiri / Kanan", min_value=-300, max_value=300, value=0, step=5)
                shift_y = st.slider("↕️ Atas / Bawah", min_value=-300, max_value=300, value=0, step=5)
                
                cw, ch = composed_rgb.size
                base_h = min(ch, cw * (target_h / target_w))
                crop_h = base_h / zoom
                crop_w = crop_h * (target_w / target_h)
                
                center_x = (cw / 2) - shift_x
                center_y = (ch / 2) - shift_y
                
                left = int(center_x - crop_w / 2)
                top = int(center_y - crop_h / 2)
                right = int(left + crop_w)
                bottom = int(top + crop_h)
                
                canvas_crop = Image.new("RGB", (int(crop_w), int(crop_h)), bg_color[:3])
                paste_x = max(0, -left)
                paste_y = max(0, -top)
                src_left = max(0, left)
                src_top = max(0, top)
                src_right = min(cw, right)
                src_bottom = min(ch, bottom)
                
                if src_right > src_left and src_bottom > src_top:
                    sub = composed_rgb.crop((src_left, src_top, src_right, src_bottom))
                    canvas_crop.paste(sub, (paste_x, paste_y))
                    
                final_resized = canvas_crop.resize((target_w, target_h), Image.Resampling.LANCZOS)

        with col_prev:
            st.markdown("**Pra-tonton Garis Panduan IMI:**")
            st.image(draw_guidelines(final_resized), caption="Garis atas kepala & dagu", use_container_width=True)

    with tab3:
        st.subheader("Pilih Variasi Enhancement Terbaik")
        variants = create_enhancements(final_resized)
        variant_names = list(variants.keys())
        
        cols_r1 = st.columns(3)
        for i in range(3):
            with cols_r1[i]:
                st.markdown(f"**{variant_names[i]}**")
                st.image(variants[variant_names[i]], use_container_width=True)
                
        cols_r2 = st.columns(3)
        for i in range(3, 6):
            with cols_r2[i - 3]:
                st.markdown(f"**{variant_names[i]}**")
                st.image(variants[variant_names[i]], use_container_width=True)
                
        chosen_name = st.radio("Pilih gambar akhir anda:", variant_names, horizontal=True)
        chosen_img = variants[chosen_name]

    with tab4:
        st.subheader("Muat Turun Hasil Akhir")
        c1, c2 = st.columns([1, 1.5])
        
        with c1:
            st.markdown(f"**Gambar Tunggal ({chosen_name})**")
            st.image(chosen_img, width=250)
            
            buf_single = io.BytesIO()
            chosen_img.save(buf_single, format="JPEG", quality=95, dpi=(300, 300))
            st.download_button(
                label="💾 Muat Turun Gambar Tunggal (JPG)",
                data=buf_single.getvalue(),
                file_name=f"gambar_rasmi_{target_w}x{target_h}.jpg",
                mime="image/jpeg",
                use_container_width=True
            )
            
        with c2:
            st.markdown("**Helaian Cetak 4R (6 Keping)**")
            sheet_4r = generate_4r_sheet(chosen_img)
            st.image(sheet_4r, use_container_width=True)
            
            buf_4r = io.BytesIO()
            sheet_4r.save(buf_4r, format="JPEG", quality=95, dpi=(300, 300))
            st.download_button(
                label="🖨️ Muat Turun Helaian Cetak 4R (JPG)",
                data=buf_4r.getvalue(),
                file_name="helaian_4R_6keping.jpg",
                mime="image/jpeg",
                use_container_width=True
            )
else:
    with tab2:
        st.warning("Sila muat naik gambar dahulu di tab **1️⃣ Pilih Jenis & Upload**.")
    with tab3:
        st.warning("Sila muat naik gambar dahulu di tab **1️⃣ Pilih Jenis & Upload**.")
    with tab4:
        st.warning("Sila muat naik gambar dahulu di tab **1️⃣ Pilih Jenis & Upload**.")