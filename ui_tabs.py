import streamlit as st
import streamlit.components.v1 as components
import database as db

@st.dialog("تأكيد تفريغ الحقول والمسودة")
def confirm_reset_dialog(catalog_cls):
    st.write("سيتم مسح جميع الحقول الحالية والمسودة التلقائية. هل تريد المتابعة؟")
    c1, c2 = st.columns(2)
    if c1.button("نعم، تفريغ الكل", type="primary", use_container_width=True):
        st.session_state.ai_record = catalog_cls().model_dump()
        st.session_state.editing_record_id = None
        db.clear_draft()
        st.rerun()
    if c2.button("إلغاء", use_container_width=True):
        st.rerun()

@st.dialog("مقارنة مع التسجيلة الموجودة في الأرشيف", width="large")
def compare_records_dialog(current_data: dict, existing_rec: dict):
    st.caption(f"مقارنة بين البيانات الحالية والتسجيلة المحفوظة مسبقاً برقم #{existing_rec['id']}")
    comp_rows = [
        {"الحقل": "العنوان الرئيسي (200$a)", "الحالي": current_data.get("main_title", ""), "المحفوظ": existing_rec.get("main_title", "")},
        {"الحقل": "العنوان الفرعي (200$e)", "الحالي": current_data.get("subtitle", ""), "المحفوظ": existing_rec.get("subtitle", "")},
        {"الحقل": "المؤلف الرئيسي (700$a)", "الحالي": current_data.get("main_author", ""), "المحفوظ": existing_rec.get("main_author", "")},
        {"الحقل": "المحقق / المترجم (702$a)", "الحالي": current_data.get("editor_investigator", ""), "المحفوظ": existing_rec.get("editor_investigator", "")},
        {"الحقل": "الناشر (210$c)", "الحالي": current_data.get("publisher", ""), "المحفوظ": existing_rec.get("publisher", "")},
        {"الحقل": "مكان وسنة النشر", "الحالي": f"{current_data.get('pub_place', '')} - {current_data.get('pub_year', '')}", "المحفوظ": f"{existing_rec.get('pub_place', '')} - {existing_rec.get('pub_year', '')}"},
        {"الحقل": "رقم ISBN (010$a)", "الحالي": current_data.get("isbn", ""), "المحفوظ": existing_rec.get("isbn", "")},
        {"الحقل": "التوريق (215$a)", "الحالي": current_data.get("collation", ""), "المحفوظ": existing_rec.get("collation", "")},
    ]
    st.dataframe(comp_rows, use_container_width=True, hide_index=True)

def load_existing_into_editor(existing_rec: dict, catalog_cls):
    new_rec = catalog_cls().model_dump()
    new_rec["doc_type"] = existing_rec.get("doc_type", "كتاب مطبوع")
    for k in new_rec:
        if k != "doc_type" and k in existing_rec:
            val = existing_rec[k] or ""
            new_rec[k] = {"value": val, "status": "reviewed" if val.strip() else "unentered"}
    st.session_state.ai_record = new_rec
    st.session_state.editing_record_id = existing_rec["id"]
    st.rerun()

def render_field(rec: dict, key: str, label: str, tag: str, required: bool = False, multiline: bool = False, area_height: int = 64, help_txt: str = ""):
    field = rec[key]
    val = field["value"]
    status = field["status"]

    if status == "empty":
        status = "unentered"
        field["status"] = "unentered"
    if not val.strip() and status not in ["unentered", "not_in_source"]:
        status = "unentered"
        field["status"] = "unentered"

    status_map = {
        "unentered": ("لم يُدخل", "st-unentered"),
        "ai_extracted": ("مستخرج آلياً", "st-ai"),
        "not_in_source": ("غير موجود في المصدر", "st-nosrc"),
        "review": ("يحتاج إلى مراجعة", "st-warn"),
        "reviewed": ("تمت مراجعته", "st-ok"),
    }
    st_label, st_cls = status_map.get(status, ("لم يُدخل", "st-unentered"))
    req_badge = '<span class="req-badge">مطلوب *</span>' if required else '<span class="opt-badge">اختياري</span>'

    st.markdown(f"""
    <div class="fld-row-head">
        <span><span class="fld-name">{label}</span> {req_badge} <span class="um-tag" dir="ltr">{tag}</span></span>
        <span class="st-pill {st_cls}">{st_label}</span>
    </div>
    """, unsafe_allow_html=True)

    show_chk = bool(val.strip() and status != "reviewed")
    if show_chk:
        c_in, c_btn = st.columns([9.2, 0.8], gap="small")
    else:
        c_in = st.container()

    with c_in:
        if multiline:
            new_val = st.text_area(f"in_{key}", value=val, height=area_height, label_visibility="collapsed", help=help_txt)
        else:
            new_val = st.text_input(f"in_{key}", value=val, label_visibility="collapsed", help=help_txt)

    if show_chk:
        with c_btn:
            if st.button("اعتماد", key=f"chk_{key}", help="تأكيد مراجعة الحقل", use_container_width=True):
                field["status"] = "reviewed"
                st.rerun()

    if new_val != val:
        field["value"] = new_val
        field["status"] = "reviewed" if new_val.strip() else "unentered"

def render_title_section(rec: dict):
    render_field(rec, "main_title", "العنوان الرئيسي", "200$a", required=True, multiline=True, area_height=64, help_txt="العنوان الخالص للوثيقة كما يرد في صفحة العنوان.")
    render_field(rec, "subtitle", "العنوان الفرعي / تكملة العنوان", "200$e", multiline=True, area_height=60, help_txt="العبارة الشارحة أو المكملة للعنوان الرئيسي.")

    has_series = bool(rec["series"]["value"].strip() or rec["series_number"]["value"].strip())
    with st.expander("بيانات السلسلة والمجموعة (اختياري)", expanded=has_series):
        c_s1, c_s2 = st.columns([3, 1], gap="small")
        with c_s1:
            render_field(rec, "series", "عنوان السلسلة", "225$a", help_txt="اسم السلسلة العلمية أو المجموعة.")
        with c_s2:
            render_field(rec, "series_number", "رقم الجزء", "225$v", help_txt="الرقم التسلسلي داخل السلسلة.")

def render_resp_section(rec: dict):
    authors_auth = db.get_authorities("main_author")
    a1, a2 = st.columns([3, 1], gap="small")
    with a1:
        render_field(rec, "main_author", "المؤلف الرئيسي", "700$a", required=True, multiline=True, area_height=60, help_txt="الاسم الكامل للمؤلف الرئيسي.")
    with a2:
        render_field(rec, "author_dates", "تواريخ المؤلف", "700$f", help_txt="سنة الولادة والوفاة.")

    if authors_auth:
        sel_a = st.selectbox("إدراج من الضبط الاستنادي للمؤلفين:", [""] + authors_auth, key="quick_auth_sel", label_visibility="collapsed")
        if sel_a and sel_a != rec["main_author"]["value"]:
            rec["main_author"]["value"] = sel_a
            rec["main_author"]["status"] = "reviewed"
            st.rerun()

    has_sec = any(rec[k]["value"].strip() for k in ["editor_investigator", "hadith_verifier", "supervisor"])
    with st.expander("المسؤوليات الثانوية: المحقق، المخرّج، المشرف (اختياري)", expanded=has_sec):
        e1, e2, e3 = st.columns(3, gap="small")
        with e1:
            render_field(rec, "editor_investigator", "المحقق / المترجم", "702$a", multiline=True, area_height=60)
        with e2:
            render_field(rec, "hadith_verifier", "مخرّج الأحاديث", "702$a", multiline=True, area_height=60)
        with e3:
            render_field(rec, "supervisor", "المشرف / المراجع", "702$a", multiline=True, area_height=60)

def render_pub_section(rec: dict):
    p1, p2, p3 = st.columns([2, 1.2, 1], gap="small")
    with p1:
        render_field(rec, "publisher", "الناشرون", "210$c")
    with p2:
        render_field(rec, "pub_place", "مكان النشر", "210$a")
    with p3:
        render_field(rec, "pub_year", "سنة النشر", "210$d")

    m1, m2, m3 = st.columns(3, gap="small")
    with m1:
        render_field(rec, "isbn", "الترقيم الدولي ISBN", "010$a")
    with m2:
        render_field(rec, "collation", "الوصف المادي", "215$a")
    with m3:
        render_field(rec, "language", "لغة النشر", "101$a", required=True)

    has_extra = bool(rec["indexing"]["value"].strip() or rec["notes"]["value"].strip())
    with st.expander("التكشيف والملاحظات الببليوغرافية (اختياري)", expanded=has_extra):
        c_idx, c_not = st.columns([1.2, 1], gap="small")
        with c_idx:
            render_field(rec, "indexing", "التكشيف ورؤوس الموضوعات", "610$a")
        with c_not:
            render_field(rec, "notes", "ملاحظات عامة / الطبعة", "300$a", multiline=True, area_height=60)
def render_form_panel(rec: dict, catalog_cls, view_mode: str):
    components.html("""
    <script>
    const doc = window.parent.document;
    if (!doc.pmbShortcutAttached) {
        doc.addEventListener('keydown', function(e) {
            if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
                e.preventDefault();
                const btns = Array.from(doc.querySelectorAll('button'));
                const saveBtn = btns.find(b => b.innerText.includes('حفظ') || b.innerText.includes('تحديث التسجيلة'));
                if (saveBtn) saveBtn.click();
            }
        });
        doc.pmbShortcutAttached = true;
    }
    </script>
    """, height=0)

    editing_id = st.session_state.get("editing_record_id")

    with st.container(border=True):
        h1, h2, h3 = st.columns([2.3, 1.1, 0.9], gap="small")
        mode_badge = f" (تعديل #{editing_id})" if editing_id else ""
        h1.markdown(f'<div class="panel-hdr">بطاقة الفهرسة الببليوغرافية{mode_badge} <span class="um-tag" dir="ltr">UNIMARC</span></div>', unsafe_allow_html=True)

        templates = ["كتاب مطبوع", "كتاب تراثي محقق", "رسالة جامعية", "مخطوط", "دورية"]
        type_map = {"book": "كتاب مطبوع", "monograph": "كتاب مطبوع", "manuscript": "مخطوط", "thesis": "رسالة جامعية", "serial": "دورية"}
        raw_t = rec.get("doc_type", "كتاب مطبوع")
        cur_t = type_map.get(raw_t.lower(), raw_t)
        if cur_t not in templates:
            templates.insert(0, cur_t)
        rec["doc_type"] = h2.selectbox("نوع الوثيقة", templates, index=templates.index(cur_t), label_visibility="collapsed")

        if h3.button("اعتماد الكل", type="secondary", use_container_width=True, help="تأكيد مراجعة جميع الحقول المستخرجة دفعة واحدة", icon=":material/done_all:"):
            for k, v in rec.items():
                if isinstance(v, dict) and v.get("value", "").strip():
                    v["status"] = "reviewed"
            st.rerun()

        flat_data = {k: (v["value"] if isinstance(v, dict) else v) for k, v in rec.items()}

        dup_info = db.find_potential_duplicate(flat_data["isbn"], flat_data["main_title"], flat_data["main_author"], exclude_id=editing_id)
        if dup_info:
            ex_rec = dup_info["record"]
            if dup_info["type"] == "exact_isbn":
                msg = f"تطابق رقم ISBN مع التسجيلة #{ex_rec['id']} («{ex_rec['main_title']}»)."
            else:
                msg = f"يوجد عنوان مشابه في التسجيلة #{ex_rec['id']} (قد تكون طبعة أو تحقيقاً مختلفاً)."

            d_txt, d_b1, d_b2 = st.columns([2.6, 0.8, 1.1], gap="small")
            d_txt.markdown(f'<div class="unified-alert alert-warn" style="margin-bottom:0;">{msg}</div>', unsafe_allow_html=True)
            if d_b1.button("مقارنة", key="btn_comp_dup", use_container_width=True):
                compare_records_dialog(flat_data, ex_rec)
            if d_b2.button("تعديل الموجودة", key="btn_edit_dup", use_container_width=True):
                load_existing_into_editor(ex_rec, catalog_cls)

        t_miss = int(not rec["main_title"]["value"].strip())
        t_rev = sum(1 for k in ["main_title", "subtitle", "series", "series_number"] if rec[k]["status"] in ["ai_extracted", "review"])

        r_miss = int(not rec["main_author"]["value"].strip())
        r_rev = sum(1 for k in ["main_author", "author_dates", "editor_investigator", "hadith_verifier", "supervisor"] if rec[k]["status"] in ["ai_extracted", "review"])

        p_miss = int(not rec["language"]["value"].strip())
        p_rev = sum(1 for k in ["publisher", "pub_place", "pub_year", "isbn", "collation", "language", "indexing", "notes"] if rec[k]["status"] in ["ai_extracted", "review"])

        unimarc_out = db.format_unimarc_text(flat_data)

        if "active_f_tab" not in st.session_state:
            st.session_state.active_f_tab = 0

        def fmt_tab_label(title: str, miss_c: int, rev_c: int, has_data: bool) -> str:
            if miss_c == 0 and rev_c == 0 and has_data:
                return f"{title} (مكتمل)"
            tags = []
            if miss_c > 0:
                tags.append(f"مطلوب:{miss_c}")
            if rev_c > 0:
                tags.append(f"مراجعة:{rev_c}")
            return f"{title} ({' | '.join(tags)})" if tags else title

        t_has = any(rec[k]["value"].strip() for k in ["main_title", "subtitle", "series", "series_number"])
        r_has = any(rec[k]["value"].strip() for k in ["main_author", "author_dates", "editor_investigator", "hadith_verifier", "supervisor"])
        p_has = any(rec[k]["value"].strip() for k in ["publisher", "pub_place", "pub_year", "isbn", "collation", "indexing", "notes"])

        if view_mode == "عرض موحد":
            with st.expander(fmt_tab_label("1. العنوان والسلسلة", t_miss, t_rev, t_has), expanded=True):
                render_title_section(rec)
            with st.expander(fmt_tab_label("2. المسؤولية والاستناد", r_miss, r_rev, r_has), expanded=True):
                render_resp_section(rec)
            with st.expander(fmt_tab_label("3. النشر والوصف المادي", p_miss, p_rev, p_has), expanded=True):
                render_pub_section(rec)
            with st.expander("4. معاينة سجل UNIMARC", expanded=False):
                st.code(unimarc_out or "لا توجد بيانات مدخلة...", language="text")
        else:
            tab_titles = [
                fmt_tab_label("العنوان والسلسلة", t_miss, t_rev, t_has),
                fmt_tab_label("المسؤولية", r_miss, r_rev, r_has),
                fmt_tab_label("النشر والوصف", p_miss, p_rev, p_has),
                "سجل UNIMARC"
            ]
            t_cols = st.columns(4, gap="small")
            for idx, t_lbl in enumerate(tab_titles):
                is_active = (st.session_state.active_f_tab == idx)
                if t_cols[idx].button(t_lbl, key=f"ftab_btn_{idx}", type="primary" if is_active else "secondary", use_container_width=True):
                    st.session_state.active_f_tab = idx
                    st.rerun()

            active_idx = st.session_state.active_f_tab
            if active_idx == 0:
                render_title_section(rec)
            elif active_idx == 1:
                render_resp_section(rec)
            elif active_idx == 2:
                render_pub_section(rec)
            elif active_idx == 3:
                st.code(unimarc_out or "لا توجد بيانات مدخلة...", language="text")

        draft_time = db.save_draft(rec)
        val_errors = db.validate_unimarc(flat_data)
        total_unreviewed = t_rev + r_rev + p_rev

        st.markdown('<div class="footer-sep"></div>', unsafe_allow_html=True)
        if val_errors:
            st.markdown(f'<div class="unified-alert alert-err">حقول مطلوبة ناقصة: {" ، ".join(val_errors)} | بانتظار المراجعة: {total_unreviewed} | حفظ تلقائي: {draft_time}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="unified-alert alert-ok">التسجيلة مستوفية للحقول المطلوبة | بانتظار المراجعة: {total_unreviewed} | مسودة محفوظة: {draft_time}</div>', unsafe_allow_html=True)

        b_save, b_csv, b_marc, b_reset = st.columns([1.6, 1.1, 1.1, 0.8], gap="small")
        with b_save:
            save_lbl = f"تحديث التسجيلة #{editing_id} (Ctrl+S)" if editing_id else "حفظ التسجيلة (Ctrl+S)"
            if st.button(save_lbl, type="primary", use_container_width=True, icon=":material/save:"):
                if not flat_data["main_title"].strip():
                    st.error("العنوان الرئيسي (200$a) حقل مطلوب.")
                else:
                    if editing_id:
                        db.update_record(editing_id, flat_data)
                        st.session_state.editing_record_id = None
                        st.toast(f"تم تحديث التسجيلة #{editing_id} بنجاح.")
                    else:
                        db.save_record(flat_data)
                        st.toast("تم حفظ التسجيلة الجديدة في قاعدة البيانات.")
                    db.clear_draft()
                    st.rerun()
        with b_csv:
            st.download_button("تصدير PMB CSV", data=db.export_pmb_csv([flat_data]), file_name="pmb_record.csv", mime="text/csv", use_container_width=True, icon=":material/table_view:")
        with b_marc:
            st.download_button("تصدير UNIMARC", data=unimarc_out or "", file_name="unimarc.txt", mime="text/plain", use_container_width=True, icon=":material/description:")
        with b_reset:
            if st.button("تفريغ", type="secondary", use_container_width=True, icon=":material/restart_alt:"):
                confirm_reset_dialog(catalog_cls)

def render_archive_tab(records_list: list):
    with st.container(border=True):
        st.markdown('<div class="panel-hdr">أرشيف التسجيلات الببليوغرافية</div>', unsafe_allow_html=True)
        if not records_list:
            st.info("الأرشيف فارغ حالياً.")
            return
        s1, s2 = st.columns([3, 1], gap="small")
        q = s1.text_input("بحث في الأرشيف", placeholder="ابحث بالعنوان، المؤلف، المحقق، أو ISBN...", label_visibility="collapsed")
        s2.download_button("تصدير الأرشيف (PMB CSV)", data=db.export_pmb_csv(records_list), file_name="pmb_archive.csv", mime="text/csv", use_container_width=True, icon=":material/download:")
        filtered = [r for r in records_list if not q or q.lower() in str(r.values()).lower()]
        st.dataframe(filtered, use_container_width=True, hide_index=True)

        d1, d2 = st.columns([1, 4], gap="small")
        del_id = d1.number_input("رقم التسجيلة", min_value=1, step=1, label_visibility="collapsed")
        if d2.button("حذف التسجيلة المحددة", type="secondary", icon=":material/delete:"):
            db.delete_record(int(del_id))
            st.toast("تم حذف التسجيلة.")
            st.rerun()

def render_authority_tab():
    with st.container(border=True):
        st.markdown('<div class="panel-hdr">قوائم الضبط الاستنادي (Authority Control)</div>', unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3, gap="small")
        with c1:
            st.markdown("**المؤلفون المعتمدون (700)**")
            st.dataframe(db.get_authorities("main_author"), column_config={"value": "الاسم المعتمد"}, use_container_width=True, hide_index=True)
        with c2:
            st.markdown("**الناشرون المعتمدون (210$c)**")
            st.dataframe(db.get_authorities("publisher"), column_config={"value": "الناشر المعتمد"}, use_container_width=True, hide_index=True)
        with c3:
            st.markdown("**السلاسل المعتمدة (225$a)**")
            st.dataframe(db.get_authorities("series"), column_config={"value": "السلسلة المعتمدة"}, use_container_width=True, hide_index=True)
