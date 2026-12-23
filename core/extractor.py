# core/extractor.py
import io
import re
from collections import Counter
from docx import Document
from pptx import Presentation
from pypdf import PdfReader


def extract_from_pdf(file_bytes: bytes) -> tuple[list[tuple[str, str]], dict]:
    reader = PdfReader(io.BytesIO(file_bytes))
    total_pages = len(reader.pages)
    pages = []
    empty_pages = 0
    for i, page in enumerate(reader.pages, start=1):
        txt = (page.extract_text() or "").strip()
        if txt:
            pages.append((f"صفحة {i}", txt))
        else:
            empty_pages += 1
    meta = {"total_units": total_pages, "extracted_units": len(pages), "empty_units": empty_pages}
    return pages, meta


def extract_from_docx(file_bytes: bytes) -> tuple[list[tuple[str, str]], dict]:
    doc = Document(io.BytesIO(file_bytes))
    sections = []
    current_title = "المقدمة"
    current_lines = []

    for p in doc.paragraphs:
        txt = p.text.strip()
        if not txt:
            continue
        style_name = (p.style.name or "").lower() if p.style else ""
        if "heading" in style_name or "عنوان" in style_name:
            if current_lines:
                sections.append((current_title, "\n".join(current_lines)))
                current_lines = []
            current_title = txt[:60]
        else:
            current_lines.append(txt)

    if current_lines:
        sections.append((current_title, "\n".join(current_lines)))

    # استخراج الجداول كقسم مستقل
    table_lines = []
    for t in doc.tables:
        for row in t.rows:
            row_txt = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
            if row_txt:
                table_lines.append(row_txt)
    if table_lines:
        sections.append(("الجداول والبيانات", "\n".join(table_lines)))

    meta = {"total_units": len(sections), "extracted_units": len(sections), "empty_units": 0}
    return sections, meta


def extract_from_pptx(file_bytes: bytes) -> tuple[list[tuple[str, str]], dict]:
    prs = Presentation(io.BytesIO(file_bytes))
    total_slides = len(prs.slides)
    slides = []
    empty_slides = 0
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
                texts.append(f"[ملاحظات المحاضر: {notes}]")
        if texts:
            slides.append((f"شريحة {i}", "\n".join(texts)))
        else:
            empty_slides += 1
    meta = {"total_units": total_slides, "extracted_units": len(slides), "empty_units": empty_slides}
    return slides, meta


def clean_sections(sections: list[tuple[str, str]], drop_repeated: bool = True) -> list[tuple[str, str]]:
    """تنظيف الترويسات والتذييلات المكررة وأرقام الصفحات المنفردة."""
    seen_lines = Counter()
    for _, txt in sections:
        for line in txt.splitlines():
            s = re.sub(r"\s+", " ", line).strip()
            if len(s) > 3:
                seen_lines[s] += 1

    cleaned = []
    for src, txt in sections:
        lines = []
        for line in txt.splitlines():
            s = re.sub(r"\s+", " ", line).strip()
            if not s:
                continue
            # حذف أرقام الصفحات المنفردة
            if re.fullmatch(r"[-–—\s]*\d+[-–—\s]*", s):
                continue
            # حذف الترويسات والتذييلات المكررة في 4 صفحات فأكثر
            if drop_repeated and seen_lines[s] >= 4 and len(s) < 90:
                continue
            lines.append(s)
        merged = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
        if merged:
            cleaned.append((src, merged))
    return cleaned


def get_demo_arabic_sections() -> tuple[list[tuple[str, str]], dict]:
    """مستند عربي تجريبي مدمج لزر التجربة الفورية (One-Click Demo)."""
    sections = [
        (
            "صفحة 1",
            "تقرير التحول الرقمي وتطبيقات الذكاء الاصطناعي في التعليم العالي الأردني لعام 2026.\n"
            "شهدت الجامعات الأردنية خلال السنوات الثلاث الماضية نقلة نوعية في تبني أنظمة معالجة اللغات الطبيعية "
            "والتعلم الذكي. بلغت نسبة الاعتماد على المنصات الرقمية في إدارة المساقات 87% مقارنة بـ 54% في عام 2022. "
            "وتهدف الاستراتيجية الوطنية للذكاء الاصطناعي إلى رفع كفاءة البحث العلمي وتقليص الوقت المستغرق في تحليل "
            "الوثائق والتقارير الأكاديمية بنسبة 45% بحلول عام 2028."
        ),
        (
            "صفحة 2",
            "تحديات معالجة اللغة العربية في الأنظمة الذكية:\n"
            "تواجه أنظمة التلخيص الآلي للمستندات العربية تحديات فريدة مقارنة باللغة الإنجليزية، أبرزها التعقيد الصرفي "
            "واشتقاق الجذور، وتعدد اللهجات المحلية، وغياب التشكيل الذي قد يؤدي إلى التباس دلالي. كما تعاني النماذج "
            "التقليدية من مشكلة فقدان السياق في الوثائق الطويلة التي تتجاوز 50 صفحة، مما يستدعي استخدام معماريات "
            "التلخيص الهرمي (Hierarchical Summarization) وأنظمة الاسترجاع المعزز بالتوليد (RAG) لضمان الدقة وتقليل الهلوسة."
        ),
        (
            "صفحة 3",
            "التوصيات والنتائج التنفيذية:\n"
            "1. اعتماد مقاييس تقييم مزدوجة تجمع بين التداخل اللفظي (ROUGE) والتقييم الدلالي الذكي (G-EVAL) لقياس التماسك والوضوح.\n"
            "2. إلزام الأنظمة الأكاديمية بإسناد كل إجابة إلى رقم الصفحة أو القسم المرجعي لمنع الهلوسة العلمية.\n"
            "3. تخصيص ميزانية قدرها 2.4 مليون دينار أردني لدعم مشاريع التخرج في علوم البيانات والذكاء الاصطناعي في الجامعات."
        ),
    ]
    meta = {"total_units": 3, "extracted_units": 3, "empty_units": 0}
    return sections, meta