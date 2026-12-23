import base64
import io
import os
import re
import time
from collections import Counter
from pathlib import Path

import numpy as np
import streamlit as st
from docx import Document
from pptx import Presentation
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

try:
    from google import genai
except Exception:
    genai = None

# ------------------ Page Config ------------------
st.set_page_config(
    page_title="Document Copilot Pro",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------ Background Loader ------------------
def get_bg_css(image_path: str) -> str:
    p = Path(image_path)
    if not p.exists():
        return """
        .stApp {
            background: linear-gradient(135deg, #0b1120 0%, #111827 50%, #0f172a 100%);
        }
        """
    ext = p.suffix.lower().replace(".", "")
    if ext == "jpg":
        ext = "jpeg"
    b64 = base64.b64encode(p.read_bytes()).decode()
    return f"""
    .stApp {{
        background-image:
            linear-gradient(rgba(11, 17, 32, 0.80), rgba(15, 23, 42, 0.88)),
            url("data:image/{ext};base64,{b64}");
        background-size: cover;
        background-position: center;
        background-attachment: fixed;
    }}
    """

# ------------------ Custom CSS (RTL + Modern UI) ------------------
st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');

    {get_bg_css("assetsbg.jpeg")}

    html, body, [class*="css"] {{
        font-family: 'Cairo', sans-serif !important;
        direction: rtl;
        text-align: right;
    }}
    .block-container {{
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }}
    .hero-box {{
        background: rgba(15, 23, 42, 0.75);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-radius: 16px;
        padding: 24px 28px;
        margin-bottom: 20px;
        direction: rtl;
        text-align: right;
    }}
    .hero-title {{
        font-size: 1.9rem;
        font-weight: 800;
        color: #f8fafc;
        margin: 0 0 6px 0;
    }}
    .hero-sub {{
        font-size: 1rem;
        color: #cbd5e1;
        margin: 0;
        line-height: 1.7;
    }}
    .step-card {{
        background: rgba(30, 41, 59, 0.70);
        backdrop-filter: blur(8px);
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-radius: 14px;
        padding: 18px;
        text-align: center;
        direction: rtl;
        height: 100%;
    }}
    .step-num {{
        font-size: 1.4rem;
        font-weight: 800;
        color: #38bdf8;
        margin-bottom: 6px;
    }}
    .step-title {{
        font-size: 1rem;
        font-weight: 700;
        color: #f1f5f9;
        margin-bottom: 4px;
    }}
    .step-desc {{
        font-size: 0.88rem;
        color: #94a3b8;
    }}
    section[data-testid="stSidebar"] {{
        background-color: rgba(11, 17, 32, 0.95) !important;
        direction: rtl;
        text-align: right;
    }}
    div[data-testid="stMetric"] {{
        background: rgba(30, 41, 59, 0.72);
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-radius: 12px;
        padding: 12px 16px;
    }}
    .stTabs [data-baseweb="tab-list"] {{
        gap: 8px;
        direction: rtl;
    }}
    .stTabs [data-baseweb="tab"] {{
        background-color: rgba(30, 41, 59, 0.78);
        border-radius: 8px 8px 0 0;
        padding: 8px 18px;
        font-weight: 600;
    }}
    div[data-testid="stChatMessage"] {{
        background: rgba(15, 23, 42, 0.75);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 12px;
        padding: 10px 14px;
        direction: rtl;
        text-align: right;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------ Hero Header ------------------
st.markdown(
    """
    <div class="hero-box">
        <div class="hero-title">📚 Document Copilot Pro</div>
        <p class="hero-sub">ارفع أي ملف <b>PDF</b> أو <b>Word</b> أو <b>PowerPoint</b>، واحصل على ملخص عربي منظم، ومقارنة مع <b>Extractive Baseline</b>، ودردشة تفاعلية تجاوبك من داخل الملف مع إسناد الصفحات.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ------------------ Document Extraction ------------------
def extract_from_pdf(file_bytes: bytes):
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        txt = (page.extract_text() or "").strip()
        if txt:
            pages.append((f"Page {i}", txt))
    return pages

def extract_from_docx(file_bytes: bytes):
    doc = Document(io.BytesIO(file_bytes))
    parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    for t in doc.tables:
        for row in t.rows:
            row_txt = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
            if row_txt:
                parts.append(row_txt)
    full = "\n".join(parts)
    return [("Document", full)] if full else []

def extract_from_pptx(file_bytes: bytes):
    prs = Presentation(io.BytesIO(file_bytes))
    slides = []
    for i, slide in enumerate(prs.slides, start=1):
        texts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                t = shape.text_frame.text.strip()
                if t:
                    texts.append(t)
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                texts.append(f"[Notes: {notes}]")
        if texts:
            slides.append((f"Slide {i}", "\n".join(texts)))
    return slides

# ------------------ Cleaning & Chunking ------------------
def clean_sections(sections, drop_abbrev_lists: bool = True):
    cleaned = []
    seen_lines = Counter()
    for _, txt in sections:
        for line in txt.splitlines():
            s = re.sub(r"\s+", " ", line).strip()
            if len(s) > 3:
                seen_lines[s] += 1

    for src, txt in sections:
        lines = []
        for line in txt.splitlines():
            s = re.sub(r"\s+", " ", line).strip()
            if not s:
                continue
            if seen_lines[s] >= 5 and len(s) < 90:
                continue
            if drop_abbrev_lists and re.search(
                r"\b(LIST OF ABBREVIATIONS|Acronym\s+Meaning\s+Context)\b", s, re.I
            ):
                continue
            lines.append(s)
        merged = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
        if merged:
            cleaned.append((src, merged))
    return cleaned

def build_chunks(cleaned_sections, chunk_words: int = 900, overlap_words: int = 120):
    chunks, cur_words, cur_sources = [], [], []
    for src, txt in cleaned_sections:
        words = txt.split()
        if not words:
            continue
        cur_sources.append(src)
        cur_words.extend(words)
        while len(cur_words) >= chunk_words:
            part = " ".join(cur_words[:chunk_words])
            src_label = f"{cur_sources[0]} .. {cur_sources[-1]}" if len(cur_sources) > 1 else cur_sources[0]
            chunks.append({"source": src_label, "text": part})
            cur_words = cur_words[max(1, chunk_words - overlap_words):]
            cur_sources = [src]
    if cur_words:
        part = " ".join(cur_words)
        src_label = f"{cur_sources[0]} .. {cur_sources[-1]}" if len(cur_sources) > 1 else cur_sources[0]
        chunks.append({"source": src_label, "text": part})
    return chunks

# ------------------ Extractive Baseline & Retrieval ------------------
def split_sentences(text: str):
    parts = re.split(r"(?<=[.!?؟۔\n])\s+", text)
    return [s.strip() for s in parts if len(s.strip()) > 25]

def extractive_summary(text: str, ratio: float = 0.12, max_sentences: int = 12):
    sentences = split_sentences(text)
    if not sentences:
        return ""
    if len(sentences) <= 3:
        return " ".join(sentences)
    X = TfidfVectorizer(stop_words=None).fit_transform(sentences)
    scores = np.asarray(X.sum(axis=1)).ravel()
    k = max(1, min(max_sentences, int(np.ceil(len(sentences) * ratio))))
    top_idx = sorted(np.argsort(scores)[-k:].tolist())
    return "\n".join(f"- {sentences[i]}" for i in top_idx)

def top_keywords(text: str, top_n: int = 15):
    tokens = re.findall(r"[\u0600-\u06FFA-Za-z0-9_]{3,}", text.lower())
    stop = {
        "the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "have", "has", "page", "slide",
        "من", "في", "على", "الى", "إلى", "عن", "مع", "هذا", "هذه", "ذلك", "التي", "الذي", "كان", "ان", "أن", "او", "أو"
    }
    filtered = [t for t in tokens if t not in stop and not t.isdigit()]
    return Counter(filtered).most_common(top_n)

def retrieve_relevant_chunks(question: str, chunks: list, top_k: int = 4):
    if not chunks:
        return []
    docs = [c["text"] for c in chunks]
    try:
        vec = TfidfVectorizer(stop_words=None)
        X = vec.fit_transform(docs + [question])
        sims = cosine_similarity(X[-1], X[:-1]).ravel()
        top_idx = np.argsort(sims)[::-1][:top_k]
        return [chunks[i] for i in top_idx]
    except Exception:
        return chunks[:top_k]

# ------------------ AI Engine with Automatic Fallback ------------------
def generate_with_fallback(client, preferred_model: str, prompt: str) -> str:
    candidates = []
    for m in [preferred_model, "gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-2.5-flash"]:
        m_clean = (m or "").strip()
        if m_clean and m_clean not in candidates:
            candidates.append(m_clean)

    last_err = None
    for model_id in candidates:
        try:
            resp = client.models.generate_content(model=model_id, contents=prompt)
            txt = (resp.text or "").strip()
            if txt:
                return txt
        except Exception as e:
            last_err = e
            err_str = str(e)
            if "404" in err_str or "NOT_FOUND" in err_str or "no longer available" in err_str:
                continue
            raise RuntimeError("تعذر الاتصال بالمحرك الذكي حالياً. تحقق من المفتاح أو حصة الاستخدام.") from e

    raise RuntimeError("النموذج المحدد غير متاح حالياً لحسابك. جرّب تحديث اسم النموذج في الإعدادات.") from last_err

@st.cache_data(show_spinner=False)
def map_reduce_arabic_summary(api_key: str, model_name: str, chunks_tuple: tuple, detail_level: str):
    if genai is None:
        raise RuntimeError("حزمة المحرك الذكي غير مثبتة.")
    client = genai.Client(api_key=api_key)

    map_notes = []
    for src, text in chunks_tuple:
        prompt = (
            "أنت محلل نصوص أكاديمي وتقني. لخّص المقطع التالي باللغة العربية الفصحى الواضحة "
            "مع الإبقاء على المصطلحات التقنية المهمة بالإنجليزية بين قوسين عند الحاجة.\n"
            "استخرج:\n1) ملخصاً مركزاً (3-4 أسطر).\n2) أهم 3 نقاط أو نتائج.\n"
            f"المصدر: {src}\nالنص:\n{text[:7000]}"
        )
        note_txt = generate_with_fallback(client, model_name, prompt)
        map_notes.append(f"### [{src}]\n{note_txt}")

    combined_notes = "\n\n".join(map_notes)
    reduce_prompt = (
        "بناءً على ملخصات المقاطع التالية، أنشئ تقريراً عربياً منظماً واحترافياً "
        f"بمستوى تفصيل ({detail_level})، دون اختلاق أي معلومة غير موجودة في النص:\n"
        "1. **الملخص التنفيذي** (6-8 أسطر).\n"
        "2. **أهم النقاط والاستنتاجات** (مع ذكر المصدر مثل [Page X] أو [Slide Y]).\n"
        "3. **أهم المصطلحات والمفاهيم**.\n"
        "4. **5 أسئلة مراجعة** مبنية على المحتوى فقط.\n\n"
        f"{combined_notes[:30000]}"
    )
    final_txt = generate_with_fallback(client, model_name, reduce_prompt)
    return final_txt, map_notes

def answer_from_document(api_key: str, model_name: str, question: str, relevant_chunks: list):
    if genai is None:
        raise RuntimeError("حزمة المحرك الذكي غير مثبتة.")
    client = genai.Client(api_key=api_key)
    context = "\n\n".join(f"[{c['source']}]\n{c['text'][:4000]}" for c in relevant_chunks)
    prompt = (
        "أنت مساعد ذكي للدراسة وتحليل المستندات (Document Copilot).\n"
        "أجب عن سؤال المستخدم باللغة العربية الواضحة اعتماداً **فقط** على المقاطع المرفقة أدناه.\n"
        "اذكر المصدر بين أقواس مربعة مثل [Page X] أو [Slide Y] بجانب كل معلومة مهمة.\n"
        "إذا لم تجد الإجابة داخل المقاطع المرفقة، قل بوضوح: (هذه المعلومة غير موجودة في المقاطع المستخرجة من الملف).\n\n"
        f"سؤال المستخدم:\n{question}\n\n"
        f"المقاطع ذات الصلة:\n{context}"
    )
    return generate_with_fallback(client, model_name, prompt)

# ------------------ Sidebar (Clean & Collapsed) ------------------
with st.sidebar:
    st.markdown("### ⚙️ إعدادات التحليل")
    detail_level = st.select_slider("مستوى التفصيل", options=["مختصر", "متوسط", "مفصّل"], value="متوسط")
    drop_abbrev = st.checkbox("تنظيف قوائم الاختصارات والتكرار", value=True)

    with st.expander("🛠️ إعدادات متقدمة", expanded=False):
        max_chunks = st.slider("الحد الأقصى للمقاطع (Map)", 3, 25, 10)
        ratio = st.slider("نسبة التلخيص (Baseline)", 0.05, 0.35, 0.12, 0.05)
        max_sentences = st.slider("حد الجمل (Baseline)", 5, 25, 12)

    default_key = ""
    if hasattr(st, "secrets") and "GEMINI_API_KEY" in st.secrets:
        default_key = st.secrets["GEMINI_API_KEY"]
    else:
        default_key = os.getenv("GEMINI_API_KEY", "")

    with st.expander("🔑 إعدادات المحرك", expanded=False):
        api_key = st.text_input("مفتاح الربط (API Key)", value=default_key, type="password")
        model_name = st.text_input("معرّف النموذج", value="gemini-3.5-flash-lite")
        if default_key:
            st.success("المفتاح مفعّل تلقائياً ✓")

# ------------------ Main Workspace ------------------
uploaded = st.file_uploader("ارفع ملفاً للبدء (PDF, DOCX, PPTX)", type=["pdf", "docx", "pptx"])

if not uploaded:
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            '<div class="step-card"><div class="step-num">1</div><div class="step-title">ارفع المستند</div><div class="step-desc">يدعم الكتب، التقارير، والسلايدات بصيغ PDF و Word و PowerPoint</div></div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            '<div class="step-card"><div class="step-num">2</div><div class="step-title">معالجة وهيكلة</div><div class="step-desc">تنظيف التكرار وتقسيم النص إلى مقاطع مترابطة مع إسناد الصفحات</div></div>',
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            '<div class="step-card"><div class="step-num">3</div><div class="step-title">ملخص ودردشة ذكية</div><div class="step-desc">تقرير عربي، مقارنة مع Baseline، وأسئلة حرة من داخل الملف</div></div>',
            unsafe_allow_html=True,
        )
else:
    file_sig = f"{uploaded.name}_{uploaded.size}"
    if st.session_state.get("active_file") != file_sig:
        st.session_state["active_file"] = file_sig
        st.session_state["chat_history"] = []
        st.session_state["ai_report"] = ""
        st.session_state["map_notes"] = []

    raw = uploaded.read()
    ext = uploaded.name.split(".")[-1].lower()
    if ext == "pdf":
        sections = extract_from_pdf(raw)
    elif ext == "docx":
        sections = extract_from_docx(raw)
    elif ext == "pptx":
        sections = extract_from_pptx(raw)
    else:
        sections = []

    if not sections:
        st.warning("لم يتم استخراج نص واضح (قد يكون ملف PDF مصوراً / Scanned).")
    else:
        cleaned = clean_sections(sections, drop_abbrev_lists=drop_abbrev)
        chunks = build_chunks(cleaned, chunk_words=900, overlap_words=120)
        selected_chunks = chunks[:max_chunks]
        full_text = "\n\n".join(f"[{src}]\n{txt}" for src, txt in cleaned)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("الصفحات / الشرائح", len(cleaned))
        m2.metric("إجمالي الكلمات", f"{len(full_text.split()):,}")
        m3.metric("عدد المقاطع", len(chunks))
        m4.metric("المستخدمة في Map", len(selected_chunks))

        t0 = time.perf_counter()
        base_summary = extractive_summary(full_text, ratio=ratio, max_sentences=max_sentences)
        keywords = top_keywords(full_text, top_n=15)
        elapsed_base = time.perf_counter() - t0

        tab_chat, tab_compare, tab_keys, tab_sources = st.tabs([
            "💬 دردشة مع الملف (Copilot)",
            "⚖️ مقارنة (AI مقابل Baseline)",
            "🔑 أهم الكلمات",
            "🧩 المقاطع والمصادر",
        ])

        with tab_chat:
            st.markdown("##### أزرار سريعة:")
            qb1, qb2, qb3, qb4 = st.columns(4)
            clicked_prompt = None
            if qb1.button("📝 ملخص تنفيذي سريع", use_container_width=True):
                clicked_prompt = "أعطني ملخصاً تنفيذياً شاملاً ومركزاً لهذا الملف في نقاط واضحة مع إسناد الصفحات."
            if qb2.button("🎯 أهم 5 نقاط + مصطلحات", use_container_width=True):
                clicked_prompt = "استخرج أهم 5 نقاط رئيسية في الملف، ثم اذكر أهم المصطلحات التقنية مع تعريف مختصر لكل مصطلح."
            if qb3.button("❓ 5 أسئلة مراجعة (MCQ)", use_container_width=True):
                clicked_prompt = "أنشئ 5 أسئلة اختيار من متعدد (MCQ) مبنية على محتوى الملف فقط مع وضع الإجابة الصحيحة أسفل كل سؤال."
            if qb4.button("⚡ مقارنة بالـ Baseline", use_container_width=True):
                clicked_prompt = f"قارن بين هذا الملخص الاستخراجي:\n{base_summary[:2000]}\nوبين أهم الأفكار الفعلية في الملف، وما الذي فاته الملخص الاستخراجي؟"

            for idx, msg in enumerate(st.session_state.get("chat_history", [])):
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])
                    if msg["role"] == "assistant":
                        st.download_button(
                            "⬇️ تحميل هذا الرد (MD)",
                            data=msg["content"].encode("utf-8"),
                            file_name=f"reply_{idx+1}.md",
                            key=f"dl_reply_{idx}",
                        )

            user_q = st.chat_input("اسأل أي سؤال من داخل الملف المرفوع...")
            active_q = clicked_prompt or user_q

            if active_q:
                if not api_key.strip():
                    st.info("يرجى تفعيل مفتاح الربط في الإعدادات لتشغيل الدردشة.")
                else:
                    st.session_state["chat_history"].append({"role": "user", "content": active_q})
                    with st.chat_message("user"):
                        st.markdown(active_q)

                    relevant = retrieve_relevant_chunks(active_q, chunks, top_k=4)
                    with st.chat_message("assistant"):
                        with st.spinner("⏳ جاري البحث في مقاطع الملف وصياغة الإجابة..."):
                            try:
                                ans = answer_from_document(api_key.strip(), model_name.strip(), active_q, relevant)
                                srcs = " ، ".join(dict.fromkeys(c["source"] for c in relevant))
                                full_ans = f"{ans}\n\n---\n*المصادر المسترجعة:* `{srcs}`"
                                st.markdown(full_ans)
                                st.session_state["chat_history"].append({"role": "assistant", "content": full_ans})
                            except Exception as e:
                                st.error(str(e))

        with tab_compare:
            if st.button("🚀 توليد التقرير العربي الكامل", use_container_width=True):
                if not api_key.strip():
                    st.info("يرجى تفعيل مفتاح الربط لتوليد التقرير الذكي.")
                else:
                    try:
                        with st.spinner("⏳ جاري تحليل المقاطع وبناء التقرير..."):
                            chunks_tuple = tuple((c["source"], c["text"]) for c in selected_chunks)
                            ai_rep, m_notes = map_reduce_arabic_summary(
                                api_key.strip(), model_name.strip(), chunks_tuple, detail_level
                            )
                            st.session_state["ai_report"] = ai_rep
                            st.session_state["map_notes"] = m_notes
                    except Exception as e:
                        st.error(str(e))

            col_ai, col_base = st.columns(2)
            with col_ai:
                st.markdown("#### 🧠 التقرير العربي الذكي")
                if st.session_state.get("ai_report"):
                    st.markdown(st.session_state["ai_report"])
                else:
                    st.info("اضغط زر (توليد التقرير العربي الكامل) بالأعلى لعرض المقارنة هنا.")
            with col_base:
                st.markdown(f"#### ⚡ Extractive Baseline (`{elapsed_base:.2f}s`)")
                st.markdown(base_summary if base_summary else "لا يوجد ملخص.")

        with tab_keys:
            st.markdown("#### أبرز الكلمات المفتاحية تكراراً في الملف:")
            st.write(" • ".join(f"**{w}** ({n})" for w, n in keywords))

        with tab_sources:
            notes = st.session_state.get("map_notes", [])
            if notes:
                st.markdown("#### ملخصات المقاطع:")
                for note in notes:
                    with st.expander(note.splitlines()[0][:80]):
                        st.markdown(note)
            else:
                st.markdown("#### المقاطع المستخرجة من الملف:")
                for c in selected_chunks:
                    with st.expander(c["source"]):
                        st.write(c["text"][:1500])

        chat_export = "\n\n".join(
            f"**{'المستخدم' if m['role']=='user' else 'المساعد'}:**\n{m['content']}"
            for m in st.session_state.get("chat_history", [])
        )
        final_md = (
            f"# Summary Report: {uploaded.name}\n\n"
            f"## Smart Report\n{st.session_state.get('ai_report') or 'Not generated yet'}\n\n"
            f"## Extractive Baseline\n{base_summary}\n\n"
            f"## Chat Log\n{chat_export or 'No messages'}\n\n"
            f"## Top Keywords\n" + ", ".join(f"{w} ({n})" for w, n in keywords)
        )

        d1, d2 = st.columns(2)
        d1.download_button(
            "⬇️ تحميل التقرير الكامل (Markdown)",
            data=final_md.encode("utf-8"),
            file_name=f"{uploaded.name}_summary.md",
            use_container_width=True,
        )
        d2.download_button(
            "⬇️ تحميل التقرير الكامل (TXT)",
            data=final_md.encode("utf-8"),
            file_name=f"{uploaded.name}_summary.txt",
            use_container_width=True,
        )