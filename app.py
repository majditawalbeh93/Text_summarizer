import io
import os
import re
import time
from collections import Counter
import numpy as np
import streamlit as st
from docx import Document
from pptx import Presentation
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer

try:
    from google import genai
except Exception:
    genai = None

st.set_page_config(page_title="Text Summarizer Pro", layout="wide")
st.title("Text Summarizer Pro — NLP Cloud Demo")
st.caption("تلخيص عربي ذكي واستخراج نقاط رئيسية من PDF وWord وPowerPoint مع مقارنة Extractive Baseline.")

# ------------------ Extraction ------------------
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
    all_lines = []
    for _, txt in sections:
        for line in txt.splitlines():
            s = re.sub(r"\s+", " ", line).strip()
            if len(s) > 3:
                seen_lines[s] += 1
        all_lines.append(txt)

    for src, txt in sections:
        lines = []
        for line in txt.splitlines():
            s = re.sub(r"\s+", " ", line).strip()
            if not s:
                continue
            # إزالة الترويسات/التذييلات المكررة جداً
            if seen_lines[s] >= 5 and len(s) < 90:
                continue
            if drop_abbrev_lists and re.search(r"\b(LIST OF ABBREVIATIONS|Acronym\s+Meaning\s+Context)\b", s, re.I):
                continue
            lines.append(s)
        merged = "\n".join(lines)
        merged = re.sub(r"\n{3,}", "\n\n", merged).strip()
        if merged:
            cleaned.append((src, merged))
    return cleaned

def build_chunks(cleaned_sections, chunk_words: int = 1100, overlap_words: int = 120):
    chunks = []
    cur_words = []
    cur_sources = []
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

# ------------------ Extractive Baseline ------------------
def split_sentences(text: str):
    parts = re.split(r"(?<=[.!?؟۔\n])\s+", text)
    return [s.strip() for s in parts if len(s.strip()) > 25]

def extractive_summary(text: str, ratio: float = 0.15, max_sentences: int = 12):
    sentences = split_sentences(text)
    if not sentences:
        return ""
    if len(sentences) <= 3:
        return " ".join(sentences)
    vectorizer = TfidfVectorizer(stop_words=None)
    X = vectorizer.fit_transform(sentences)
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

# ------------------ Abstractive Map-Reduce (Arabic) ------------------
@st.cache_data(show_spinner=False)
def map_reduce_arabic_summary(api_key: str, model_name: str, chunks_payload: list, detail_level: str):
    if genai is None:
        raise RuntimeError("مكتبة google-genai غير مثبتة.")
    client = genai.Client(api_key=api_key)

    # MAP
    map_notes = []
    for ch in chunks_payload:
        prompt = (
            "أنت محلل نصوص أكاديمي وتقني. لخّص المقطع التالي باللغة العربية الفصحى الواضحة "
            "مع الإبقاء على المصطلحات التقنية المهمة بالإنجليزية بين قوسين عند الحاجة.\n"
            "استخرج:\n"
            "1) ملخصاً مركزاً (3-5 أسطر).\n"
            "2) أهم 3 نقاط أو قرارات/نتائج.\n"
            f"المصدر: {ch['source']}\n"
            f"النص:\n{ch['text'][:7500]}"
        )
        resp = client.models.generate_content(model=model_name, contents=prompt)
        map_notes.append(f"### [{ch['source']}]\n{(resp.text or '').strip()}")

    combined_notes = "\n\n".join(map_notes)

    # REDUCE
    reduce_prompt = (
        "بناءً على ملخصات المقاطع التالية، أنشئ تقريراً عربياً منظماً واحترافياً "
        f"بمستوى تفصيل ({detail_level})، دون اختلاق أي معلومة غير موجودة في النص:\n"
        "1. **الملخص التنفيذي** (6-10 أسطر).\n"
        "2. **أهم النقاط والاستنتاجات** (مع ذكر المصدر مثل [Page X] أو [Slide Y]).\n"
        "3. **أهم المصطلحات والمفاهيم** (تعريف مختصر لكل مصطلح).\n"
        "4. **5 أسئلة مراجعة/مناقشة** مبنية على المحتوى فقط.\n\n"
        f"{combined_notes[:32000]}"
    )
    final_resp = client.models.generate_content(model=model_name, contents=reduce_prompt)
    return (final_resp.text or "").strip(), map_notes

# ------------------ Sidebar ------------------
with st.sidebar:
    st.header("إعدادات المحرك")
    engine = st.radio(
        "وضع التلخيص",
        ["Hybrid Map-Reduce (عربي ذكي)", "Extractive Baseline (مجاني/سريع)"],
    )
    detail_level = st.select_slider("مستوى التفصيل", options=["مختصر", "متوسط", "مفصّل"], value="متوسط")
    drop_abbrev = st.checkbox("تنظيف قوائم الاختصارات والتكرار", value=True)
    max_chunks = st.slider("الحد الأقصى للمقاطع (Map)", 3, 25, 10)

    st.divider()
    st.subheader("إعدادات Gemini API")
    default_key = st.secrets.get("GEMINI_API_KEY", "") if hasattr(st, "secrets") else os.getenv("GEMINI_API_KEY", "")
    api_key = st.text_input("GEMINI_API_KEY", value=default_key, type="password")
    model_name = st.text_input("اسم النموذج", value="gemini-2.5-flash")

    st.divider()
    ratio = st.slider("نسبة التلخيص (Baseline)", 0.05, 0.35, 0.12, 0.05)
    max_sentences = st.slider("حد الجمل (Baseline)", 5, 25, 12)

# ------------------ Main UI ------------------
uploaded = st.file_uploader("ارفع ملفاً (PDF, DOCX, PPTX)", type=["pdf", "docx", "pptx"])

if uploaded:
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
        st.warning("لم يتم استخراج نص واضح (قد يكون PDF مصوراً/Scanned).")
    else:
        cleaned = clean_sections(sections, drop_abbrev_lists=drop_abbrev)
        chunks = build_chunks(cleaned, chunk_words=1100, overlap_words=120)
        selected_chunks = chunks[:max_chunks]

        full_text = "\n\n".join(f"[{src}]\n{txt}" for src, txt in cleaned)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("الصفحات/الشرائح", len(cleaned))
        c2.metric("إجمالي الكلمات", len(full_text.split()))
        c3.metric("عدد المقاطع (Chunks)", len(chunks))
        c4.metric("المستخدمة في Map", len(selected_chunks))

        t0 = time.perf_counter()
        base_summary = extractive_summary(full_text, ratio=ratio, max_sentences=max_sentences)
        keywords = top_keywords(full_text, top_n=15)

        ai_report = ""
        map_notes = []
        if engine.startswith("Hybrid"):
            if not api_key.strip():
                st.info("أدخل GEMINI_API_KEY في الشريط الجانبي لتشغيل التلخيص العربي الذكي، أو اختر Extractive Baseline.")
            else:
                try:
                    with st.spinner("جاري تنفيذ Map-Reduce واستخراج التقرير العربي..."):
                        payload = tuple({"source": c["source"], "text": c["text"]} for c in selected_chunks)
                        # تحويل بسيط ليتوافق مع @st.cache_data
                        chunks_list = [{"source": c["source"], "text": c["text"]} for c in selected_chunks]
                        ai_report, map_notes = map_reduce_arabic_summary(
                            api_key.strip(), model_name.strip(), chunks_list, detail_level
                        )
                except Exception as e:
                    st.error(f"حدث خطأ أثناء التلخيص الذكي: {e}")

        elapsed = time.perf_counter() - t0

        tab1, tab2, tab3, tab4 = st.tabs([
            "التقرير العربي الذكي",
            "Extractive Baseline",
            "أهم الكلمات",
            "ملخصات المقاطع (Map)",
        ])

        with tab1:
            if ai_report:
                st.markdown(ai_report)
            else:
                st.write("لا يوجد تقرير ذكي بعد. فعّل المفتاح أو راجع تبويب Extractive Baseline.")

        with tab2:
            st.caption(f"زمن المعالجة: {elapsed:.2f} ثانية")
            st.markdown(base_summary if base_summary else "لا يوجد ملخص.")

        with tab3:
            st.write(", ".join(f"{w} ({n})" for w, n in keywords))

        with tab4:
            if map_notes:
                for note in map_notes:
                    with st.expander(note.splitlines()[0][:80]):
                        st.markdown(note)
            else:
                for c in selected_chunks:
                    with st.expander(c["source"]):
                        st.write(c["text"][:1500])

        final_md = (
            f"# Summary Report: {uploaded.name}\n\n"
            f"## Arabic Smart Report (Map-Reduce)\n{ai_report or 'N/A'}\n\n"
            f"## Extractive Baseline\n{base_summary}\n\n"
            f"## Top Keywords\n" + ", ".join(f"{w} ({n})" for w, n in keywords)
        )
        st.download_button(
            "تحميل التقرير الكامل (MD)",
            data=final_md.encode("utf-8"),
            file_name=f"{uploaded.name}_summary.md",
        )