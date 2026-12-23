# export/report_builder.py
import io
from datetime import datetime
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def _set_rtl_paragraph(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pPr = paragraph._p.get_or_add_pPr()
    bidi = OxmlElement("w:bidi")
    bidi.set(qn("w:val"), "1")
    pPr.append(bidi)


def build_markdown_report(
    doc_name: str,
    stats: dict,
    executive_report: str,
    unit_summaries: list[dict],
    baseline_summary: str,
    unigrams: list[tuple[str, int]],
    bigrams: list[dict],
    geval: dict | None,
    rouge: dict | None,
    chat_history: list[dict],
) -> str:
    lines = [
        f"# تقرير التحليل والتلخيص العربي: {doc_name}",
        f"- **تاريخ التوليد:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"- **الكلمات (Tokens):** {stats.get('tokens', 0):,} | **المفردات الفريدة (Types):** {stats.get('types', 0):,} | **التنوع اللغوي:** {stats.get('ttr', 0)}%",
        "",
        "---",
        "## التقرير التنفيذي الهرمي",
        executive_report or "لم يتم توليد التقرير التنفيذي بعد.",
        "",
    ]

    if unit_summaries:
        lines.append("## ملخصات الفصول والنطاقات")
        for u in unit_summaries:
            lines.append(f"### الوحدة {u['unit_num']} ({u['range_label']})")
            lines.append(u["summary"])
            lines.append("")

    if geval:
        lines.append("## بطاقة التقييم الذكي (G-EVAL)")
        lines.append(
            f"- التقييم العام: **{geval.get('overall', 0)} / 5** | الموثوقية: **{geval.get('faithfulness_percent', 0)}%**"
        )
        lines.append(f"- الخلاصة: {geval.get('verdict', '')}")
        lines.append("")

    if rouge:
        lines.append("## مقياس ROUGE العربي")
        lines.append(
            f"- ROUGE-1: `{rouge.get('rouge1', 0)}%` | ROUGE-2: `{rouge.get('rouge2', 0)}%` | ROUGE-L: `{rouge.get('rougeL', 0)}%`"
        )
        lines.append("")

    lines.append("## الملخص الاستخراجي المرجعي (Extractive Baseline)")
    lines.append(baseline_summary or "غير متاح.")
    lines.append("")

    lines.append("## أبرز المصطلحات والعبارات الثنائية")
    lines.append("- **الكلمات المفردة:** " + "، ".join(f"{w} ({n})" for w, n in unigrams))
    if bigrams:
        lines.append("- **العبارات الثنائية (Bigrams):** " + "، ".join(f"{b['phrase']} ({b['count']})" for b in bigrams))
    lines.append("")

    if chat_history:
        lines.append("## سجل الدردشة الموثّقة")
        for m in chat_history:
            role_ar = "المستخدم" if m["role"] == "user" else "المساعد"
            lines.append(f"**{role_ar}:**\n{m['content']}\n")

    return "\n".join(lines)


def build_docx_rtl_report(
    doc_name: str,
    stats: dict,
    executive_report: str,
    unit_summaries: list[dict],
    baseline_summary: str,
    unigrams: list[tuple[str, int]],
    bigrams: list[dict],
    geval: dict | None,
    rouge: dict | None,
    chat_history: list[dict],
) -> bytes:
    """بناء ملف Word عربي منسّق بالكامل (RTL) جاهز للتسليم."""
    doc = Document()

    def add_rtl_heading(text: str, level: int = 1):
        h = doc.add_heading(text, level=level)
        _set_rtl_paragraph(h)
        return h

    def add_rtl_para(text: str, bold: bool = False):
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.bold = bold
        _set_rtl_paragraph(p)
        return p

    add_rtl_heading(f"تقرير Document Copilot Pro: {doc_name}", level=0)
    add_rtl_para(f"تاريخ الإنشاء: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    add_rtl_para(
        f"إحصائيات المستند: {stats.get('tokens', 0):,} كلمة | "
        f"{stats.get('types', 0):,} مفردة فريدة | التنوع اللغوي: {stats.get('ttr', 0)}%",
        bold=True,
    )

    add_rtl_heading("1. التقرير التنفيذي الهرمي", level=1)
    for line in (executive_report or "لم يتم توليد التقرير بعد.").splitlines():
        if line.strip():
            add_rtl_para(line.replace("##", "").replace("**", "").strip())

    if unit_summaries:
        add_rtl_heading("2. ملخصات الوحدات والفصول", level=1)
        for u in unit_summaries:
            add_rtl_heading(f"الوحدة {u['unit_num']} ({u['range_label']})", level=2)
            for line in u["summary"].splitlines():
                if line.strip():
                    add_rtl_para(line.replace("**", "").strip())

    if geval or rouge:
        add_rtl_heading("3. نتائج التقييم العلمي وكشف الهلوسة", level=1)
        if geval:
            add_rtl_para(
                f"التقييم العام (G-EVAL): {geval.get('overall', 0)} / 5.0 | "
                f"نسبة الموثوقية: {geval.get('faithfulness_percent', 0)}%",
                bold=True,
            )
            add_rtl_para(f"الخلاصة: {geval.get('verdict', '')}")
        if rouge:
            add_rtl_para(
                f"مقاييس ROUGE العربية: ROUGE-1 = {rouge.get('rouge1', 0)}% | "
                f"ROUGE-2 = {rouge.get('rouge2', 0)}% | ROUGE-L = {rouge.get('rougeL', 0)}%"
            )

    add_rtl_heading("4. الملخص الاستخراجي المرجعي (Extractive Baseline)", level=1)
    for line in (baseline_summary or "غير متاح.").splitlines():
        if line.strip():
            add_rtl_para(line.strip())

    add_rtl_heading("5. أبرز المصطلحات والعبارات الثنائية", level=1)
    add_rtl_para("أبرز الكلمات: " + "، ".join(f"{w} ({n})" for w, n in unigrams))
    if bigrams:
        add_rtl_para("أبرز العبارات الثنائية: " + "، ".join(f"{b['phrase']} ({b['count']})" for b in bigrams))

    if chat_history:
        add_rtl_heading("6. سجل الدردشة الموثّقة", level=1)
        for m in chat_history:
            role_ar = "سؤال المستخدم" if m["role"] == "user" else "إجابة المساعد"
            add_rtl_para(f"{role_ar}:", bold=True)
            add_rtl_para(m["content"])

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()