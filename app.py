# app.py
import os
import time
import pandas as pd
import streamlit as st

from config import APP_TITLE, GENERATION_MODES, SUMMARY_PERSONAS
from core.ai_engine import (
    compare_two_documents,
    extract_key_facts_table,
    generate_interactive_quiz,
    run_hierarchical_summary,
)
from core.arabic_nlp import (
    compute_text_stats,
    extract_top_bigrams_ppmi,
    extract_top_unigrams,
    fuzzy_search_in_sections,
)
from core.chunker import build_smart_chunks, filter_sections_by_range, group_chunks_into_units
from core.evaluator import (
    compute_arabic_rouge,
    compute_compression_and_coverage,
    run_geval_and_hallucination_check,
)
from core.extractive import extractive_arabic_summary
from core.extractor import (
    clean_sections,
    extract_from_docx,
    extract_from_pdf,
    extract_from_pptx,
    get_demo_arabic_sections,
)
from core.rag_engine import answer_with_rag, retrieve_relevant_chunks
from core.storage import load_recent_sessions, save_session_report
from export.report_builder import build_docx_rtl_report, build_markdown_report
from ui.components import (
    render_coverage_meter,
    render_footer,
    render_geval_scorecard,
    render_hero,
    render_landing_cards,
    render_source_badges,
    show_project_guide_dialog,
)
from ui.styles import inject_custom_css

# ------------------ Page Config & Styles ------------------
st.set_page_config(
    page_title=APP_TITLE,
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="collapsed",
)
inject_custom_css()

# قراءة المفتاح بالخلفية فقط (يعمل مع Render و Streamlit Cloud ومحلياً)
api_key = os.getenv("GEMINI_API_KEY", "")
if not api_key:
    try:
        if "GEMINI_API_KEY" in st.secrets:
            api_key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        api_key = ""


@st.cache_data(show_spinner=False)
def _extract_bytes_cached(raw: bytes, ext: str):
    if ext == "pdf":
        return extract_from_pdf(raw)
    if ext == "docx":
        return extract_from_docx(raw)
    if ext == "pptx":
        return extract_from_pptx(raw)
    return [], {"total_units": 0, "extracted_units": 0, "empty_units": 0}


def _extract_uploaded(uploaded_file):
    ext = uploaded_file.name.split(".")[-1].lower()
    return _extract_bytes_cached(uploaded_file.getvalue(), ext)


@st.cache_data(show_spinner=False)
def _run_nlp_analytics_cached(full_text: str, base_ratio: float):
    t0 = time.perf_counter()
    stats = compute_text_stats(full_text)
    base_summary = extractive_arabic_summary(full_text, ratio=base_ratio, max_sentences=8, max_words=350)
    unigrams = extract_top_unigrams(full_text, top_n=15)
    bigrams = extract_top_bigrams_ppmi(full_text, top_n=12, min_freq=3)
    elapsed_base = time.perf_counter() - t0
    return stats, base_summary, unigrams, bigrams, elapsed_base


# ------------------ Top Navigation Bar (بديل الشريط الجانبي) ------------------
nav_status, nav_spacer, nav_settings, nav_guide = st.columns([1.4, 2.6, 1.1, 1.2])
with nav_status:
    if api_key.strip():
        st.markdown('<span class="source-badge" style="border-color:#22c55e; color:#4ade80; padding:6px 14px;">🟢 المحرك الذكي: مفعّل</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="source-badge" style="border-color:#ef4444; color:#f87171; padding:6px 14px;">🔴 المحرك الذكي: غير مفعّل</span>', unsafe_allow_html=True)

with nav_settings:
    with st.popover("⚙️ إعدادات التحليل", width="stretch"):
        mode_name = st.selectbox(
            "أسلوب الصياغة (Temperature)",
            options=list(GENERATION_MODES.keys()),
            index=1,
            help="يتحكم بدرجة الدقة مقابل مرونة إعادة الصياغة.",
        )
        st.caption(GENERATION_MODES[mode_name]["desc"])
        persona = st.selectbox("الجمهور المستهدف (Persona)", options=list(SUMMARY_PERSONAS.keys()), index=0)
        detail_level = st.select_slider("مستوى التفصيل", options=["مختصر", "متوسط", "مفصّل"], value="متوسط")
        drop_repeated = st.checkbox("تنظيف الترويسات والتكرار تلقائياً", value=True)
        st.markdown("---")
        chunk_words = st.slider("حجم المقطع (كلمة)", 400, 1200, 1000, 50)
        chunks_per_unit = st.slider("مقاطع لكل وحدة/فصل (Map)", 1, 6, 5)
        base_ratio = st.slider("نسبة التلخيص الاستخراجي", 0.05, 0.35, 0.15, 0.05)

with nav_guide:
    if st.button("📖 كيف يعمل المشروع؟", width="stretch"):
        show_project_guide_dialog()

# ------------------ Hero Section ------------------
render_hero()

# ------------------ Upload & Demo ------------------
uploaded = st.file_uploader("📂 ارفع مستنداً عربياً (PDF, DOCX, PPTX)", type=["pdf", "docx", "pptx"])

_, b_col1, _ = st.columns([1.6, 1.6, 1.6])
with b_col1:
    if st.button("⚡ جرّب مستنداً عربياً جاهزاً", type="primary", width="stretch"):
        st.session_state["use_demo"] = True

if uploaded is not None:
    st.session_state["use_demo"] = False

use_demo = st.session_state.get("use_demo", False)

if not uploaded and not use_demo:
    st.markdown("<br>", unsafe_allow_html=True)
    render_landing_cards()
    render_footer()
    st.stop()

# ------------------ Load & Reset State on New Doc ------------------
if use_demo:
    doc_name = "تقرير_التحول_الرقمي_الأردني_2026.pdf (تجريبي)"
    file_sig = "DEMO_ARABIC_2026"
    raw_sections, extract_meta = get_demo_arabic_sections()
else:
    doc_name = uploaded.name
    file_sig = f"{uploaded.name}_{uploaded.size}"
    raw_sections, extract_meta = _extract_uploaded(uploaded)

if st.session_state.get("active_file") != file_sig:
    st.session_state["active_file"] = file_sig
    st.session_state["chat_history"] = []
    st.session_state["hier_result"] = None
    st.session_state["geval_result"] = None
    st.session_state["facts_table"] = None
    st.session_state["quiz_data"] = None
    st.session_state["doc_compare_result"] = None
    st.session_state["unit_cache"] = {}

if not raw_sections:
    st.warning("لم يتم استخراج نص عربي واضح من الملف (قد يكون ملف PDF مصوّراً / Scanned).")
    render_footer()
    st.stop()

cleaned_all = clean_sections(raw_sections, drop_repeated=drop_repeated)
total_cleaned = len(cleaned_all)

if total_cleaned > 1:
    with st.expander(f"🎯 تحديد نطاق الصفحات/الأقسام للتحليل (الكل: 1 إلى {total_cleaned})", expanded=False):
        r_start, r_end = st.slider(
            "اختر النطاق المطلوب تحليله",
            min_value=1,
            max_value=total_cleaned,
            value=(1, total_cleaned),
        )
else:
    r_start, r_end = 1, 1

selected_sections = filter_sections_by_range(cleaned_all, r_start, r_end)
chunks = build_smart_chunks(selected_sections, chunk_words=chunk_words, overlap_words=100)
units = group_chunks_into_units(chunks, chunks_per_unit=chunks_per_unit)
full_text = "\n\n".join(f"[{src}]\n{txt}" for src, txt in selected_sections)

stats, base_summary, unigrams, bigrams, elapsed_base = _run_nlp_analytics_cached(full_text, base_ratio)

# ------------------ Top Metrics & Coverage Meter ------------------
m1, m2, m3, m4 = st.columns(4)
m1.metric("الصفحات / الأقسام", f"{len(selected_sections)} / {total_cleaned}")
m2.metric("الكلمات (Tokens)", f"{stats['tokens']:,}")
m3.metric("المفردات الفريدة (Types)", f"{stats['types']:,}")
m4.metric("الوحدات الهرمية", f"{len(units)} وحدة")

render_coverage_meter(len(selected_sections), total_cleaned, extract_meta.get("empty_units", 0))

# ------------------ Main 6 Tabs ------------------
tab_report, tab_chat, tab_eval, tab_nlp, tab_bonus, tab_export = st.tabs([
    "📄 التقرير الهرمي",
    "💬 الدردشة الموثّقة",
    "⚖️ المقارنة والتقييم",
    "🔬 التحليل اللغوي",
    "🎯 الاختبار والمقارنة",
    "📦 المصادر والتصدير",
])

# ==================== TAB 1: Hierarchical Report ====================
with tab_report:
    c_btn1, c_btn2 = st.columns([2, 1])
    with c_btn1:
        gen_clicked = st.button("🚀 توليد التقرير العربي الهرمي الكامل", type="primary", width="stretch")
    with c_btn2:
        facts_clicked = st.button("📋 استخراج جدول الحقائق والأرقام", width="stretch")

    if gen_clicked:
        if not api_key.strip():
            st.warning("المحرك الذكي غير مفعّل حالياً.")
        else:
            prog = st.progress(0, text="⏳ جاري تجهيز الوحدات الهرمية...")

            def _on_prog(idx, total, label):
                prog.progress(int((idx / max(1, total)) * 85), text=f"⏳ جاري تحليل الوحدة {idx} من {total} ({label})...")

            try:
                res = run_hierarchical_summary(
                    api_key=api_key,
                    units=units,
                    detail_level=detail_level,
                    mode_name=mode_name,
                    persona=persona,
                    progress_callback=_on_prog,
                    cached_units=st.session_state.setdefault("unit_cache", {}),
                )
                prog.progress(100, text="✅ اكتمل بناء التقرير الهرمي بنجاح!")
                st.session_state["hier_result"] = res
                save_session_report(doc_name, stats["tokens"], res["executive_report"])
            except Exception as e:
                st.error(str(e))

    if facts_clicked:
        if not api_key.strip():
            st.warning("المحرك الذكي غير مفعّل حالياً.")
        else:
            with st.spinner("⏳ جاري استخراج الحقائق والأرقام والتواريخ..."):
                try:
                    st.session_state["facts_table"] = extract_key_facts_table(api_key, full_text)
                except Exception as e:
                    st.error(str(e))

    hier = st.session_state.get("hier_result")
    if hier:
        with st.container(border=True):
            st.markdown(hier["executive_report"])

        st.markdown("#### 📑 فهرس ملخصات الوحدات والفصول")
        for u in hier["unit_summaries"]:
            with st.expander(f"الوحدة {u['unit_num']} — النطاق: {u['range_label']}", expanded=False):
                st.markdown(u["summary"])
    else:
        st.info("اضغط على زر **(توليد التقرير العربي الهرمي الكامل)** لبناء النبذة التنفيذية وملخصات الفصول وخلاصة الأرقام.")

    if st.session_state.get("facts_table"):
        st.markdown("#### 📋 جدول الحقائق والكيانات المستخرجة")
        df_facts = pd.DataFrame(st.session_state["facts_table"])
        df_facts.columns = ["التصنيف", "الحقيقة / البيان", "المصدر"][: len(df_facts.columns)]
        st.dataframe(df_facts, width="stretch", hide_index=True)

# ==================== TAB 2: Verified Arabic RAG Chat ====================
with tab_chat:
    st.markdown("##### أزرار ذكية سريعة:")
    q1, q2, q3, q4 = st.columns(4)
    quick_q = None
    if q1.button("📝 ملخص تنفيذي سريع", width="stretch"):
        quick_q = "أعطني ملخصاً تنفيذياً مركزاً لأهم ما ورد في المستند مع ذكر أرقام الصفحات."
    if q2.button("🔑 أهم المصطلحات وتعريفها", width="stretch"):
        quick_q = "استخرج أهم 5 مصطلحات وردت في المستند مع تعريف مختصر وواضح لكل مصطلح."
    if q3.button("📌 التوصيات والقرارات", width="stretch"):
        quick_q = "ما هي أبرز التوصيات والقرارات أو النتائج العملية المذكورة في المستند؟"
    if q4.button("🧹 مسح المحادثة", width="stretch"):
        st.session_state["chat_history"] = []
        st.rerun()

    for idx, msg in enumerate(st.session_state.get("chat_history", [])):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                render_source_badges(msg.get("sources", []))
                if msg.get("chunks"):
                    with st.expander("🔍 عرض المقاطع الأصلية للتحقق (مع درجة التشابه)", expanded=False):
                        for ch in msg["chunks"]:
                            st.markdown(f"**[{ch['source']}]** — درجة التشابه: `{ch.get('score', 0)}%`")
                            st.caption(ch["text"][:600] + "...")

    user_input = st.chat_input("اسأل أي سؤال بالعربية من داخل المستند...")
    active_q = quick_q or user_input

    if active_q:
        if not api_key.strip():
            st.warning("المحرك الذكي غير مفعّل حالياً.")
        else:
            st.session_state["chat_history"].append({"role": "user", "content": active_q})
            with st.chat_message("user"):
                st.markdown(active_q)

            rel_chunks = retrieve_relevant_chunks(active_q, chunks, top_k=4)
            with st.chat_message("assistant"):
                with st.spinner("⏳ جاري البحث في مقاطع المستند وصياغة إجابة موثّقة..."):
                    try:
                        rag_res = answer_with_rag(
                            api_key=api_key,
                            question=active_q,
                            relevant_chunks=rel_chunks,
                            chat_history=st.session_state["chat_history"][:-1],
                            mode_name=mode_name,
                        )
                        st.markdown(rag_res["answer"])
                        render_source_badges(rag_res["sources"])
                        st.session_state["chat_history"].append({
                            "role": "assistant",
                            "content": rag_res["answer"],
                            "sources": rag_res["sources"],
                            "chunks": rag_res["chunks"],
                        })
                    except Exception as e:
                        st.error(str(e))

# ==================== TAB 3: Evaluation Lab ====================
with tab_eval:
    st.markdown("#### ⚖️ مقارنة التلخيص التوليدي (Abstractive) مقابل الاستخراجي (Extractive Baseline)")
    hier = st.session_state.get("hier_result")
    ai_text = hier["executive_report"] if hier else ""

    col_ai, col_base = st.columns(2)
    with col_ai:
        st.markdown("##### 🧠 التلخيص التوليدي الذكي")
        if ai_text:
            ai_metrics = compute_compression_and_coverage(full_text, ai_text, unigrams)
            st.caption(
                f"عدد الكلمات: {ai_metrics['summary_words']} | "
                f"نسبة الضغط: {ai_metrics['compression_ratio']}% | "
                f"تغطية المصطلحات: {ai_metrics['keyword_coverage']}%"
            )
            with st.container(border=True):
                st.markdown(ai_text)
        else:
            st.info("قم بتوليد التقرير الهرمي من التبويب الأول لعرض المقارنة والتقييم هنا.")

    with col_base:
        st.markdown(f"##### ⚡ الملخص الاستخراجي المرجعي (`{elapsed_base:.2f}s`)")
        base_metrics = compute_compression_and_coverage(full_text, base_summary, unigrams)
        st.caption(
            f"عدد الكلمات: {base_metrics['summary_words']} | "
            f"نسبة الضغط: {base_metrics['compression_ratio']}% | "
            f"تغطية المصطلحات: {base_metrics['keyword_coverage']}%"
        )
        with st.container(border=True):
            st.markdown(base_summary)

    st.markdown("---")
    st.markdown("#### 📐 مقياس ROUGE العربي (التداخل اللفظي)")
    human_ref = st.text_area(
        "ملخص بشري مرجعي (اختياري — اتركه فارغاً للمقارنة تلقائياً مع الملخص الاستخراجي):",
        height=90,
        placeholder="الصق هنا ملخصاً بشرياً مرجعياً لحساب دقة ROUGE-1 / ROUGE-2 / ROUGE-L...",
    )
    ref_for_rouge = human_ref.strip() if human_ref.strip() else base_summary
    rouge_scores = compute_arabic_rouge(ai_text, ref_for_rouge) if ai_text else {"rouge1": 0.0, "rouge2": 0.0, "rougeL": 0.0}

    r1, r2, r3 = st.columns(3)
    r1.metric("ROUGE-1 (Unigram)", f"{rouge_scores['rouge1']}%")
    r2.metric("ROUGE-2 (Bigram)", f"{rouge_scores['rouge2']}%")
    r3.metric("ROUGE-L (التسلسل)", f"{rouge_scores['rougeL']}%")

    st.markdown("---")
    if st.button("🛡️ تشغيل التقييم الذكي (G-EVAL) ومدقق الهلوسة", type="primary", width="stretch"):
        if not ai_text:
            st.warning("يرجى توليد التقرير الهرمي أولاً قبل تشغيل التقييم.")
        elif not api_key.strip():
            st.warning("المحرك الذكي غير مفعّل حالياً.")
        else:
            with st.spinner("⏳ جاري فحص التماسك والمنطق وكشف أي هلوسة مقابل النص الأصلي..."):
                try:
                    st.session_state["geval_result"] = run_geval_and_hallucination_check(api_key, full_text, ai_text)
                except Exception as e:
                    st.error(str(e))

    if st.session_state.get("geval_result"):
        render_geval_scorecard(st.session_state["geval_result"])

# ==================== TAB 4: Arabic NLP Analytics Lab ====================
with tab_nlp:
    s1, s2, s3 = st.columns(3)
    s1.metric("التنوع اللغوي (TTR)", f"{stats['ttr']}%")
    s2.metric("عدد الجمل", f"{stats['sentences']:,}")
    s3.metric("متوسط طول الجملة", f"{stats['avg_sentence_len']} كلمة")

    c_uni, c_bi = st.columns(2)
    with c_uni:
        st.markdown("#### 🔑 أبرز الكلمات العربية المفردة")
        if unigrams:
            df_uni = pd.DataFrame(unigrams, columns=["الكلمة", "التكرار"]).sort_values("التكرار", ascending=True)
            st.bar_chart(df_uni.set_index("الكلمة"), horizontal=True, color="#38bdf8")
        else:
            st.info("لا توجد كلمات كافية للعرض.")

    with c_bi:
        st.markdown("#### 🔗 أبرز العبارات الثنائية (Bigrams + PPMI)")
        if bigrams:
            df_bi = pd.DataFrame(bigrams)
            df_bi.columns = ["العبارة الثنائية", "التكرار", "ترابط PPMI"]
            st.dataframe(df_bi, width="stretch", hide_index=True)
        else:
            st.info("لم تتكرر عبارات ثنائية بشكل كافٍ في هذا النطاق.")

    st.markdown("---")
    st.markdown("#### 🔎 البحث الذكي داخل المستند (يدعم تصحيح الأخطاء الإملائية — Minimum Edit Distance)")
    search_q = st.text_input("ابحث عن كلمة أو مصطلح عربي داخل المستند:", placeholder="مثال: الذكاء أو التحول...")
    if search_q.strip():
        f_res = fuzzy_search_in_sections(search_q, selected_sections, max_dist=2)
        if f_res["exact_matches"]:
            st.success(f"تم العثور على {len(f_res['exact_matches'])} نتيجة مطابقة:")
            for m in f_res["exact_matches"][:8]:
                st.markdown(f"- **[{m['source']}]**: {m['snippet']}")
        elif f_res["suggestion"]:
            st.warning(f"لم يتم العثور على تطابق حرفي لـ **{search_q}** — هل تقصد: **{f_res['suggestion']}**؟")
        else:
            st.info("لم يتم العثور على نتائج قريبة في المستند.")

# ==================== TAB 5: Interactive Quiz & Doc Comparison ====================
with tab_bonus:
    st.markdown("#### 🎯 وضع الاختبار التفاعلي (Interactive MCQ Quiz)")
    if st.button("✨ توليد اختبار تفاعلي من 5 أسئلة", type="primary"):
        if not api_key.strip():
            st.warning("المحرك الذكي غير مفعّل حالياً.")
        else:
            with st.spinner("⏳ جاري إعداد الأسئلة من محتوى المستند..."):
                try:
                    st.session_state["quiz_data"] = generate_interactive_quiz(api_key, full_text, num_q=5)
                except Exception as e:
                    st.error(str(e))

    quiz = st.session_state.get("quiz_data")
    if quiz:
        user_answers = {}
        for idx, q in enumerate(quiz):
            st.markdown(f"**س{idx+1}: {q['question']}**")
            user_answers[idx] = st.radio(
                "اختر الإجابة الصحيحة:",
                options=range(len(q["options"])),
                format_func=lambda i, opts=q["options"]: opts[i],
                key=f"quiz_q_{idx}",
                index=None,
            )
        if st.button("✅ تصحيح الاختبار وعرض النتيجة"):
            score = 0
            for idx, q in enumerate(quiz):
                ans_idx = q.get("answer_index", 0)
                if user_answers.get(idx) == ans_idx:
                    score += 1
                    st.success(f"س{idx+1}: إجابة صحيحة ✓ — {q.get('explanation', '')}")
                else:
                    correct_txt = q["options"][ans_idx] if ans_idx < len(q["options"]) else ""
                    st.error(f"س{idx+1}: الإجابة الصحيحة هي ({correct_txt}) — {q.get('explanation', '')}")
            st.info(f"🏆 نتيجتك النهائية: **{score} من {len(quiz)}**")

    st.markdown("---")
    st.markdown("#### 🆚 مقارنة مع مستند عربي ثانٍ (Document Comparison)")
    second_file = st.file_uploader("ارفع مستنداً ثانياً للمقارنة مع المستند الحالي", type=["pdf", "docx", "pptx"], key="doc2_up")
    if second_file and st.button("🔍 إجراء المقارنة بين المستندين", width="stretch"):
        if not api_key.strip():
            st.warning("المحرك الذكي غير مفعّل حالياً.")
        else:
            with st.spinner("⏳ جاري تحليل الفروقات والتعديلات الجوهرية..."):
                try:
                    sec2, _ = _extract_uploaded(second_file)
                    text2 = "\n\n".join(t for _, t in clean_sections(sec2))
                    st.session_state["doc_compare_result"] = compare_two_documents(
                        api_key, doc_name, full_text, second_file.name, text2
                    )
                except Exception as e:
                    st.error(str(e))

    if st.session_state.get("doc_compare_result"):
        with st.container(border=True):
            st.markdown(st.session_state["doc_compare_result"])

# ==================== TAB 6: Sources & Professional Export ====================
with tab_export:
    st.markdown("#### 📥 التصدير الاحترافي للتقرير الكامل")
    hier = st.session_state.get("hier_result")
    exec_rep = hier["executive_report"] if hier else ""
    u_sums = hier["unit_summaries"] if hier else []

    md_data = build_markdown_report(
        doc_name, stats, exec_rep, u_sums, base_summary, unigrams, bigrams,
        st.session_state.get("geval_result"), rouge_scores, st.session_state.get("chat_history", []),
    )
    docx_bytes = build_docx_rtl_report(
        doc_name, stats, exec_rep, u_sums, base_summary, unigrams, bigrams,
        st.session_state.get("geval_result"), rouge_scores, st.session_state.get("chat_history", []),
    )

    e1, e2, e3 = st.columns(3)
    e1.download_button(
        "📘 تحميل تقرير Word منسّق (DOCX RTL)",
        data=docx_bytes,
        file_name=f"{doc_name}_report.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        type="primary",
        width="stretch",
    )
    e2.download_button(
        "⬇️ تحميل التقرير (Markdown)",
        data=md_data.encode("utf-8"),
        file_name=f"{doc_name}_report.md",
        width="stretch",
    )
    e3.download_button(
        "⬇️ تحميل التقرير (TXT)",
        data=md_data.encode("utf-8"),
        file_name=f"{doc_name}_report.txt",
        width="stretch",
    )

    st.markdown("---")
    st.markdown("#### 🧩 المقاطع المستخرجة من المستند")
    for ch in chunks:
        with st.expander(f"مقطع {ch['id']} — [{ch['source']}]"):
            st.write(ch["text"][:1500])

render_footer()