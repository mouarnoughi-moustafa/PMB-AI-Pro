import streamlit as st
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from PIL import Image, ImageOps, ImageEnhance
from dotenv import load_dotenv
import database as db
import ui_tabs as ui

load_dotenv()
db.init_db()

st.set_page_config(
    page_title="PMB AI Pro | نظام الفهرسة الذكية",
    page_icon=":material/local_library:",
    layout="wide",
    initial_sidebar_state="collapsed"
)

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False
if "view_mode" not in st.session_state:
    st.session_state.view_mode = "عرض بالتبويبات"
if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0
if "img_page_idx" not in st.session_state:
    st.session_state.img_page_idx = 0
if "img_rotation" not in st.session_state:
    st.session_state.img_rotation = 0
if "img_zoom" not in st.session_state:
    st.session_state.img_zoom = 100
if "editing_record_id" not in st.session_state:
    st.session_state.editing_record_id = None

if st.session_state.dark_mode:
    bg_app, bg_card, bg_in, txt_main, txt_muted, brd = "#0f172a", "#1e293b", "#0f172a", "#f8fafc", "#94a3b8", "#334155"
else:
    bg_app, bg_card, bg_in, txt_main, txt_muted, brd = "#f8fafc", "#ffffff", "#f1f5f9", "#0f172a", "#475569", "#cbd5e1"

st.markdown(f"""
<style>
@import url('https://googleapis.com');

html, body, [class*="css"] {{
    font-family: 'IBM Plex Sans Arabic', sans-serif !important;
    font-size: 14px;
}}

#MainMenu, footer, [data-testid="stDecoration"], .stDeployButton {{
    display: none !important;
}}

header[data-testid="stHeader"] {{
    background-color: transparent !important;
    height: 2.2rem !important;
}}

section.main {{
    background-color: {bg_app};
    color: {txt_main};
    overflow-x: hidden;
}}

section.main .block-container {{
    direction: rtl;
    text-align: right;
    padding-top: 1.8rem !important;
    padding-bottom: 0.8rem !important;
    padding-left: 0.9rem !important;
    padding-right: 0.9rem !important;
    max-width: 100% !important;
}}

section[data-testid="stSidebar"] {{
    direction: rtl;
    text-align: right;
}}

div[data-testid="column"] {{
    min-width: 0 !important;
}}

.ws-topbar {{
    background: #0f172a;
    color: #f8fafc;
    padding: 0.45rem 0.9rem;
    border-radius: 6px;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 0.55rem;
    border-bottom: 3px solid #2563eb;
}}
.ws-title {{ font-size: 1.05rem; font-weight: 700; color: #ffffff; }}
.ws-sub {{ font-size: 0.8rem; font-weight: 400; color: #93c5fd; margin-right: 6px; }}
.ws-meta {{ font-size: 0.8rem; color: #cbd5e1; display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }}
.dot-live {{ height: 7px; width: 7px; background: #22c55e; border-radius: 50%; display: inline-block; margin-left: 5px; }}

div[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: {bg_card};
    border-radius: 6px !important;
    border: 1px solid {brd} !important;
    padding: 0.65rem 0.75rem !important;
    min-height: 0 !important;
}}
.panel-hdr {{ font-size: 0.95rem; font-weight: 700; color: {txt_main}; margin-bottom: 0.3rem; }}

.fld-row-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 6px;
    margin-bottom: 2px;
}}
.fld-name {{ font-weight: 600; font-size: 0.86rem; color: {txt_main}; }}
.req-badge {{ background: #fee2e2; color: #b91c1c; font-size: 0.68rem; padding: 0px 5px; border-radius: 3px; font-weight: 700; margin-right: 4px; }}
.opt-badge {{ background: #f1f5f9; color: #64748b; font-size: 0.68rem; padding: 0px 5px; border-radius: 3px; font-weight: 500; margin-right: 4px; }}

.um-tag {{
    display: inline-block;
    direction: ltr !important;
    unicode-bidi: isolate;
    background: #eff6ff;
    color: #1d4ed8;
    border: 1px solid #bfdbfe;
    font-family: monospace;
    font-size: 0.72rem;
    padding: 0px 4px;
    border-radius: 3px;
    font-weight: 700;
    margin-right: 4px;
}}

.st-pill {{ font-size: 0.7rem; padding: 1px 6px; border-radius: 3px; font-weight: 600; }}
.st-unentered {{ background: #f1f5f9; color: #64748b; border: 1px solid #e2e8f0; }}
.st-ai {{ background: #dbeafe; color: #1d4ed8; border: 1px solid #bfdbfe; }}
.st-nosrc {{ background: #e2e8f0; color: #334155; border: 1px solid #cbd5e1; }}
.st-warn {{ background: #fef3c7; color: #b45309; border: 1px solid #fde68a; }}
.st-ok {{ background: #dcfce7; color: #15803d; border: 1px solid #bbf7d0; }}

.stTextInput > div > div > input, .stSelectbox > div > div > div {{
    background-color: {bg_in} !important;
    color: {txt_main} !important;
    border: 1px solid {brd} !important;
    border-radius: 5px !important;
    height: 34px !important;
    min-height: 34px !important;
    padding: 0.2rem 0.55rem !important;
    font-size: 0.88rem !important;
    text-align: right !important;
    direction: rtl !important;
}}
.stTextArea > div > div > textarea {{
    background-color: {bg_in} !important;
    color: {txt_main} !important;
    border: 1px solid {brd} !important;
    border-radius: 5px !important;
    padding: 0.35rem 0.55rem !important;
    font-size: 0.88rem !important;
    line-height: 1.4 !important;
    text-align: right !important;
    direction: rtl !important;
}}

.unified-alert {{
    font-size: 0.82rem;
    font-weight: 600;
    padding: 5px 10px;
    border-radius: 5px;
    margin-bottom: 0.45rem;
    border: 1px solid transparent;
}}
.alert-ok {{ background: #dcfce7; color: #15803d; border-color: #86efac; }}
.alert-warn {{ background: #fef3c7; color: #b45309; border-color: #fcd34d; }}
.alert-err {{ background: #fee2e2; color: #b91c1c; border-color: #fca5a5; }}

.footer-sep {{
    border-top: 1px solid {brd};
    margin: 0.55rem 0 0.45rem 0;
}}

.stButton > button, .stDownloadButton > button {{
    height: 35px !important;
    min-height: 35px !important;
    border-radius: 5px !important;
    padding: 0 0.6rem !important;
    font-size: 0.84rem !important;
    font-weight: 600 !important;
}}
.stButton > button[kind="primary"] {{
    background: #2563eb !important;
    color: #ffffff !important;
    border: none !important;
}}
</style>
""", unsafe_allow_html=True)

class FieldMeta(BaseModel):
    value: str = Field(default="")
    status: str = Field(default="unentered")

class HeritageCatalog(BaseModel):
    doc_type: str = Field(default="كتاب مطبوع")
    main_title: FieldMeta = Field(default_factory=FieldMeta)
    subtitle: FieldMeta = Field(default_factory=FieldMeta)
    parallel_title: FieldMeta = Field(default_factory=FieldMeta)
    series: FieldMeta = Field(default_factory=FieldMeta)
    series_number: FieldMeta = Field(default_factory=FieldMeta)
    main_author: FieldMeta = Field(default_factory=FieldMeta)
    author_dates: FieldMeta = Field(default_factory=FieldMeta)
    editor_investigator: FieldMeta = Field(default_factory=FieldMeta)
    hadith_verifier: FieldMeta = Field(default_factory=FieldMeta)
    supervisor: FieldMeta = Field(default_factory=FieldMeta)
    publisher: FieldMeta = Field(default_factory=FieldMeta)
    pub_place: FieldMeta = Field(default_factory=FieldMeta)
    pub_year: FieldMeta = Field(default_factory=FieldMeta)
    isbn: FieldMeta = Field(default_factory=FieldMeta)
    collation: FieldMeta = Field(default_factory=FieldMeta)
    indexing: FieldMeta = Field(default_factory=FieldMeta)
    notes: FieldMeta = Field(default_factory=FieldMeta)
    language: FieldMeta = Field(default_factory=lambda: FieldMeta(value="العربية", status="reviewed"))

def prepare_image(uploaded_file) -> Image.Image:
    img = Image.open(uploaded_file)
    img = ImageOps.exif_transpose(img)
    if img.mode != "RGB":
        img = img.convert("RGB")
    img.thumbnail((950, 950))
    return ImageEnhance.Sharpness(img).enhance(1.2)

if "ai_record" not in st.session_state:
    _, saved_draft = db.load_draft()
    st.session_state.ai_record = saved_draft if saved_draft else HeritageCatalog().model_dump()

records_list = db.get_all_records()
with st.sidebar:
    st.markdown("### محطة PMB AI Pro")
    nav_choice = st.radio(
        "القائمة",
        ["الفهرسة الذكية", "الأرشيف والسجلات", "الضبط الاستنادي", "التصدير والإعدادات"],
        label_visibility="collapsed"
    )
    st.divider()
    st.session_state.view_mode = st.radio(
        "طريقة عرض الحقول",
        ["عرض بالتبويبات", "عرض موحد"],
        index=0 if st.session_state.view_mode == "عرض بالتبويبات" else 1
    )
    fast_mode = st.toggle("الاستخراج السريع", value=True)
    dark_t = st.toggle("الوضع الليلي", value=st.session_state.dark_mode)
    if dark_t != st.session_state.dark_mode:
        st.session_state.dark_mode = dark_t
        st.rerun()

st.markdown(f"""
<div class="ws-topbar">
    <div>
        <span class="ws-title">PMB AI Pro</span>
        <span class="ws-sub">محطة الفهرسة الببليوغرافية القياسية (UNIMARC)</span>
    </div>
    <div class="ws-meta">
        <span><span class="dot-live"></span>قاعدة البيانات متصلة</span>
        <span>|</span>
        <span>التسجيلات المحفوظة: <b>{len(records_list)}</b></span>
        <span>|</span>
        <span>حفظ سريع: <kbd style="background:#1e293b; padding:1px 5px; border-radius:3px;">Ctrl+S</kbd></span>
    </div>
</div>
""", unsafe_allow_html=True)

if "الفهرسة الذكية" in nav_choice:
    col_form, col_doc = st.columns([0.65, 0.35], gap="small")
    rec = st.session_state.ai_record

    with col_doc:
        with st.container(border=True):
            st.markdown('<div class="panel-hdr">عارض الوثيقة ومصادر الاستخراج</div>', unsafe_allow_html=True)
        has_uploaded = f"up_{st.session_state.uploader_key}" in st.session_state and bool(st.session_state[f"up_{st.session_state.uploader_key}"])
        with st.expander("رفع / إدارة صور الوثيقة", expanded=not has_uploaded):
            if "captured_photos" not in st.session_state:
                    st.session_state.captured_photos = []

    has_uploaded = (
                    (f"up_{st.session_state.uploader_key}" in st.session_state and bool(st.session_state[f"up_{st.session_state.uploader_key}"]))
                    or bool(st.session_state.captured_photos)
                )

    with st.expander("رفع / إدارة صور الوثيقة", expanded=not has_uploaded):
                    u_files = st.file_uploader(
                        "اسحب صور الغلاف وصفحة العنوان وحقوق النشر هنا",
                        type=["jpg", "jpeg", "png"],
                        accept_multiple_files=True,
                        key=f"up_{st.session_state.uploader_key}",
                        label_visibility="collapsed"
                    )
                    cam_file = st.camera_input(
                        "أو التقط صورة بكاميرا الهاتف",
                        key=f"cam_{st.session_state.uploader_key}_{len(st.session_state.captured_photos)}"
                    )
                    if cam_file is not None:
                        st.session_state.captured_photos.append(cam_file)
                        st.rerun()

                    if st.session_state.captured_photos:
                        st.caption(f"تم التقاط {len(st.session_state.captured_photos)} صورة بالكاميرا")
                        if st.button("مسح صور الكاميرا", key="clear_cam_btn"):
                            st.session_state.captured_photos = []
                            st.rerun()
                   u_files = (list(u_files) if u_files else []) + st.session_state.captured_photos
                   imgs = [prepare_image(f) for f in u_files] if u_files else []
                   source_tags = []

            if imgs:
                if st.session_state.img_page_idx >= len(imgs):
                    st.session_state.img_page_idx = 0

                tb1, tb2, tb3, tb4, tb5 = st.columns([1, 1, 1, 1.3, 1], gap="small")
                if tb1.button("السابق", disabled=(len(imgs) < 2), use_container_width=True):
                    st.session_state.img_page_idx = (st.session_state.img_page_idx - 1) % len(imgs)
                if tb2.button("التالي", disabled=(len(imgs) < 2), use_container_width=True):
                    st.session_state.img_page_idx = (st.session_state.img_page_idx + 1) % len(imgs)
                if tb3.button("تدوير", use_container_width=True):
                    st.session_state.img_rotation = (st.session_state.img_rotation - 90) % 360
                st.session_state.img_zoom = tb4.selectbox("تكبير", [100, 140, 180], format_func=lambda x: f"{x}%", label_visibility="collapsed")
                if tb5.button("مسح", use_container_width=True):
                    st.session_state.uploader_key += 1
                    st.session_state.captured_photos = []
                    st.session_state.img_page_idx = 0
                    st.session_state.img_rotation = 0
                    st.rerun()

                cur_idx = st.session_state.img_page_idx
                src_types = ["صفحة العنوان", "الغلاف الأمامي", "صفحة حقوق النشر", "الغلاف الخلفي"]
                default_idx = 0 if cur_idx == 0 else 2
                cur_src_type = st.selectbox(
                    f"تصنيف المصدر (صورة {cur_idx + 1} من {len(imgs)}):",
                    src_types,
                    index=default_idx,
                    key=f"src_type_{st.session_state.uploader_key}_{cur_idx}"
                )
                for i in range(len(imgs)):
                    st_val = st.session_state.get(f"src_type_{st.session_state.uploader_key}_{i}", "صفحة العنوان" if i == 0 else "صفحة حقوق النشر")
                    source_tags.append(f"صورة {i+1}: {st_val}")

                cur_img = imgs[cur_idx]
                if st.session_state.img_rotation != 0:
                    cur_img = cur_img.rotate(st.session_state.img_rotation, expand=True)

                if st.session_state.img_zoom == 100:
                    st.image(cur_img, use_container_width=True)
                else:
                    new_w = int(340 * (st.session_state.img_zoom / 100))
                    st.image(cur_img, width=new_w)
            else:
                st.info("لم تُرفع أي صور بعد. اسحب صورة الغلاف أو صفحة العنوان أعلاه لتفعيل التحليل.")

            if st.button("تحليل الوثيقة بالذكاء الاصطناعي", type="primary", use_container_width=True, disabled=(len(imgs) == 0), icon=":material/auto_awesome:"):
                with st.status("جاري تحليل الصفحات واستخراج الحقول الببليوغرافية...", expanded=False) as status:

                        send_imgs = imgs
                        if len(imgs) >= 2:
                            w1, h1 = imgs[0].size
                            w2, h2 = imgs[1].size
                            merged = Image.new("RGB", (w1 + w2, max(h1, h2)), (255, 255, 255))
                            merged.paste(imgs[0], (0, 0))
                            merged.paste(imgs[1], (w1, 0))
                            merged.thumbnail((1150, 1150))
                            send_imgs = [merged]

                        client = genai.Client()
                        sources_desc = " ، ".join(source_tags)
                        prompt = (
                            f"أنت مفهرس كتب تراثية وحديثة خبير في نظام PMB ومعيار UNIMARC. الصور المرفقة هي: ({sources_desc}). "
                            "استخرج الحقول بدقة وحدد حالة كل حقل حصراً بإحدى هذه القيم: "
                            "'ai_extracted' للحقول المستخرجة بوضوح، 'review' للحقول التي تحتمل لبساً في الخط، أو 'not_in_source' للحقول غير الموجودة في الصور. "
                            "لا تستخدم 'reviewed'. استخرج: العنوان الرئيسي، العنوان الفرعي، السلسلة ورقمها، المؤلف الرئيسي وتواريخه، "
                            "المحقق، مخرج الأحاديث، المشرف، الناشرون، مكان وسنة النشر، ISBN، التوريق، والتكشيف."
                        )
                        models = ["gemini-3.5-flash-lite", "gemini-3.5-flash"] if fast_mode else ["gemini-3.5-flash", "gemini-2.5-pro", "gemini-3.5-flash-lite"]
                        response = None
                        last_err = None
                        for m in models:
                            try:
                                response = client.models.generate_content(
                                    model=m,
                                    contents=[prompt] + send_imgs,
                                    config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=HeritageCatalog, temperature=0.1)
                                )
                                break
                            except Exception as e:
                                last_err = e
                                if "503" in str(e) or "UNAVAILABLE" in str(e):
                                    continue
                                raise e
                        if response is None:
                            raise last_err
                        parsed = HeritageCatalog.model_validate_json(response.text).model_dump()
                        for k, v in parsed.items():
                            if isinstance(v, dict):
                                if v.get("value", "").strip():
                                    if v.get("status") not in ["ai_extracted", "review"]:
                                        v["status"] = "ai_extracted"
                                else:
                                    v["status"] = "not_in_source"
                        st.session_state.ai_record = parsed
                        status.update(label="اكتمل الاستخراج بنجاح", state="complete")
                        st.rerun()
                    except Exception as e:
                        status.update(label="فشل الاستخراج", state="error")
                        st.error(f"خطأ في المعالجة: {e}")

    with col_form:
        ui.render_form_panel(rec, HeritageCatalog, st.session_state.view_mode)

elif "الأرشيف" in nav_choice:
    ui.render_archive_tab(records_list)

elif "الضبط الاستنادي" in nav_choice:
    ui.render_authority_tab()

elif "التصدير والإعدادات" in nav_choice:
    with st.container(border=True):
        st.markdown('<div class="panel-hdr">التصدير المجمع وإدارة المسودات</div>', unsafe_allow_html=True)
        st.write(f"إجمالي التسجيلات في قاعدة البيانات: **{len(records_list)}**")
        c_exp1, c_exp2 = st.columns(2, gap="small")
        if records_list:
            c_exp1.download_button(
                "تصدير كافة التسجيلات (PMB CSV)",
                data=db.export_pmb_csv(records_list),
                file_name="pmb_full_export.csv",
                mime="text/csv",
                type="primary",
                use_container_width=True,
                icon=":material/download:"
            )
        if c_exp2.button("حذف المسودة المحفوظة تلقائياً", type="secondary", use_container_width=True, icon=":material/delete_sweep:"):
            db.clear_draft()
            st.toast("تم حذف المسودة التلقائية.")
