# ui/components.py
import base64
from pathlib import Path
import streamlit as st


@st.cache_data
def _get_uni_logo_html() -> str:
    for candidate in ("assets/anu_logo.webp", "assets/anu_logo.png", "anu_logo.webp", "2522024.webp"):
        p = Path(candidate)
        if p.exists():
            ext = p.suffix.lower().replace(".", "")
            b64 = base64.b64encode(p.read_bytes()).decode()
            return f'<div class="uni-logo-wrap"><img src="data:image/{ext};base64,{b64}" alt="شعار جامعة عجلون الوطنية"></div>'
    return ""


def render_hero():
    st.markdown(
        """
        <div class="hero-box">
            <div class="hero-badge">✦ منصة الذكاء الاصطناعي للوثائق العربية • جامعة عجلون الوطنية</div>
            <div class="hero-title">📚 Document Copilot Pro</div>
            <p class="hero-sub">
                حوّل المستندات العربية الطويلة (<b>PDF</b>، <b>Word</b>، <b>PowerPoint</b>) إلى تقارير تنفيذية دقيقة،
                ودردشة موثّقة بأرقام الصفحات، وتقييم علمي ذكي خلال ثوانٍ.
            </p>
            <div class="hero-pills">
                <span class="hero-pill">⚡ معالجة 100+ صفحة</span>
                <span class="hero-pill">🛡️ كشف الهلوسة و G-EVAL</span>
                <span class="hero-pill">📐 مقياس ROUGE العربي</span>
                <span class="hero-pill">📘 تصدير Word عربي (RTL)</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_landing_cards():
    c1, c2, c3, c4 = st.columns(4)
    cards = [
        ("🧠", "#38bdf8", "تلخيص هرمي ذكي", "يغطي الكتب والتقارير الطويلة عبر فصول ووحدات مترابطة دون اختزال مخل."),
        ("💬", "#818cf8", "دردشة عربية موثّقة", "إجابات دقيقة من داخل المستند بذاكرة محادثة وشارات أرقام الصفحات."),
        ("🔬", "#34d399", "مختبر التقييم والهلوسة", "مقارنة مع Extractive Baseline، مقياس ROUGE، وبطاقة G-EVAL."),
        ("📄", "#fbbf24", "تصدير عربي احترافي", "توليد تقرير Word منسّق بالكامل (RTL) جاهز للطباعة والتسليم."),
    ]
    for col, (icon, accent, title, desc) in zip([c1, c2, c3, c4], cards):
        with col:
            st.markdown(
                f"""
                <div class="feature-card" style="--accent:{accent};">
                    <div class="feature-icon-wrap" style="border-color:{accent}55; background:{accent}1a;">{icon}</div>
                    <div class="feature-title">{title}</div>
                    <div class="feature-desc">{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_coverage_meter(selected_count: int, total_extracted: int, empty_count: int = 0):
    pct = round((selected_count / max(1, total_extracted)) * 100, 1)
    empty_note = f" • ({empty_count} صفحة فارغة/مصوّرة)" if empty_count > 0 else ""
    st.markdown(
        f"""
        <div class="coverage-box">
            <div style="display:flex; justify-content:space-between; align-items:center; font-weight:700;">
                <span>📊 مؤشر تغطية المستند: تمت معالجة {selected_count} من أصل {total_extracted} وحدة/صفحة{empty_note}</span>
                <span style="color:#38bdf8;">{pct}%</span>
            </div>
            <div class="bar-track">
                <div class="bar-fill" style="width:{min(100, pct)}%;"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_source_badges(sources: list[str]):
    if not sources:
        return
    badges_html = "".join(f'<span class="source-badge">📌 {s}</span>' for s in sources)
    st.markdown(f'<div style="margin-top:8px;">{badges_html}</div>', unsafe_allow_html=True)


def render_geval_scorecard(geval: dict):
    criteria = [
        ("التماسك (Coherence)", float(geval.get("coherence", 0))),
        ("المنطق (Logic)", float(geval.get("logic", 0))),
        ("الشمولية (Completeness)", float(geval.get("completeness", 0))),
        ("الوضوح (Clarity)", float(geval.get("clarity", 0))),
    ]
    overall = float(geval.get("overall", 0))
    faith = int(geval.get("faithfulness_percent", 0))
    verdict = geval.get("verdict", "")
    hallucinations = geval.get("hallucinations", [])

    rows_html = ""
    for label, score in criteria:
        pct = min(100, max(0, (score / 5.0) * 100))
        rows_html += f"""
        <div class="geval-row">
            <span style="min-width:170px; font-weight:700;">{label}</span>
            <div class="bar-track" style="flex:1; margin:0 14px;">
                <div class="bar-fill" style="width:{pct}%;"></div>
            </div>
            <span style="color:#7dd3fc; font-weight:800; min-width:52px; text-align:left;">{score:.1f} / 5</span>
        </div>
        """

    faith_color = "#22c55e" if faith >= 85 else ("#f59e0b" if faith >= 65 else "#ef4444")

    st.markdown(
        f"""
        <div class="geval-card">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; flex-wrap:wrap; gap:10px;">
                <div style="font-size:1.15rem; font-weight:800; color:#f8fafc;">🛡️ بطاقة التقييم الذكي (G-EVAL) وموثوقية المحتوى</div>
                <div style="display:flex; gap:10px;">
                    <span class="source-badge" style="font-size:0.9rem;">التقييم العام: {overall:.1f} / 5.0</span>
                    <span class="source-badge" style="font-size:0.9rem; border-color:{faith_color}; color:{faith_color};">الموثوقية: {faith}%</span>
                </div>
            </div>
            {rows_html}
            <div style="margin-top:14px; padding:12px; background:rgba(2,6,23,0.45); border-radius:10px; color:#cbd5e1; font-size:0.92rem;">
                <b>الخلاصة التقييمية:</b> {verdict}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if hallucinations:
        st.warning("⚠️ ملاحظات مدقق الهلوسة (معلومات تحتاج مراجعة في النص الأصلي):")
        for h in hallucinations:
            st.markdown(f"- {h}")
    elif faith >= 85:
        st.success("✅ لم يرصد مدقق الهلوسة أي معلومات مختلقة أو تناقضات مع النص الأصلي.")


@st.dialog("📖 كيف يعمل Document Copilot Pro؟", width="large")
def show_project_guide_dialog():
    st.markdown(
        """
        ### 🎯 فكرة المشروع
        منصة عربية متخصصة في **تحليل وتلخيص المستندات الطويلة** (`PDF`، `Word`، `PowerPoint`) بالاعتماد على مفاهيم **معالجة اللغات الطبيعية (NLP)** ومعمارية **التلخيص الهرمي**، لضمان تغطية شاملة بدون اختزال مخل أو هلوسة.

        ---

        ### ⚙️ كيف يعمل النظام خطوة بخطوة؟
        1. **الاستخراج والتنظيف الذكي:** قراءة الصفحات أو الشرائح، إزالة الترويسات المكررة والرموز المشوّهة، وحساب **مؤشر التغطية**.
        2. **التقسيم الهرمي (`Chunking & Map-Reduce`):** تقسيم المستندات الطويلة (100+ صفحة) إلى مقاطع ووحدات، تلخيص كل وحدة على حدة، ثم دمجها في تقرير تنفيذي متكامل.
        3. **الدردشة الموثّقة (`Arabic RAG`):** استرجاع المقاطع الأكثر صلة بسؤال المستخدم وصياغة إجابة دقيقة مرفقة بشارات أرقام الصفحات ودرجة التشابه.
        4. **مختبر التقييم العلمي وكشف الهلوسة:** مقارنة مع `Extractive Baseline`، حساب **ROUGE**، وبطاقة **G-EVAL**.
        5. **مختبر التحليل اللغوي العربي (`NLP Lab`):** التطبيع العربي، التنوع اللغوي (`TTR`)، الكلمات الأكثر تكراراً، `Bigrams + PPMI`، والبحث المصحّح إملائياً (`Minimum Edit Distance`).
        6. **التصدير الاحترافي:** توليد تقرير **Word عربي منسّق بالكامل (`DOCX RTL`)**.
        """
    )
    render_footer()


def render_footer():
    logo_html = _get_uni_logo_html()
    st.markdown(
        f"""
        <div class="credits-card">
            {logo_html}
            <div class="credits-header">
                <span class="uni-badge">🎓 جامعة عجلون الوطنية</span>
                <span class="sup-badge">👨‍🏫 إشراف الدكتور: أحمد أبو شريعة</span>
            </div>
            <div class="team-grid">
                <span class="member-chip">👤 مجدي طوالبة</span>
                <span class="member-chip">👤 إسلام عبيدات</span>
                <span class="member-chip">👤 أحمد عبيدات</span>
                <span class="member-chip">👤 بيلسان المومني</span>
                <span class="member-chip">👤 سلام أبو شريعة</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )