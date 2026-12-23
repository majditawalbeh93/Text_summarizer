# ui/components.py
import streamlit as st


def render_hero():
    st.markdown(
        """
        <div class="hero-box">
            <div class="hero-badge">✦ النسخة العربية المتخصصة • جامعة عجلون الوطنية</div>
            <div class="hero-title">📚 Document Copilot Pro</div>
            <p class="hero-sub">
                منصة متكاملة لتحليل وتلخيص المستندات العربية الطويلة (<b>PDF</b>، <b>Word</b>، <b>PowerPoint</b>)
                بمعمارية <b>التلخيص الهرمي</b>، مع دردشة موثّقة بالمصادر، ومختبر تقييم علمي (<b>ROUGE</b> و<b>G-EVAL</b> وكشف الهلوسة)، وتصدير عربي احترافي.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_landing_cards():
    c1, c2, c3, c4 = st.columns(4)
    cards = [
        ("🧠", "تلخيص هرمي ذكي", "يغطي الملفات الطويلة (100+ صفحة) عبر فصول ونطاقات دون اختزال مخل."),
        ("💬", "دردشة عربية موثّقة", "إجابات من داخل المستند بذاكرة محادثة وشارات مصادر قابلة للتحقق."),
        ("🔬", "مختبر التقييم والهلوسة", "مقارنة مع Extractive Baseline، مقياس ROUGE، وبطاقة G-EVAL."),
        ("📄", "تصدير عربي جاهز", "توليد تقرير Word منسّق بالكامل (RTL) مع الإحصائيات والنتائج."),
    ]
    for col, (icon, title, desc) in zip([c1, c2, c3, c4], cards):
        with col:
            st.markdown(
                f"""
                <div class="feature-card">
                    <div class="feature-icon">{icon}</div>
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
    """عرض بطاقة G-EVAL + نسبة الموثوقية وكشف الهلوسة بأسلوب بصري جذاب."""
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
        4. **مختبر التقييم العلمي وكشف الهلوسة:**
           * مقارنة التلخيص التوليدي مع **الملخص الاستخراجي المرجعي (`TF-IDF Baseline`)**.
           * حساب مقاييس **ROUGE-1 / ROUGE-2 / ROUGE-L** العربية.
           * تقييم الجودة عبر بطاقة **G-EVAL** وفحص الموثوقية وكشف الهلوسة.
        5. **مختبر التحليل اللغوي العربي (`NLP Lab`):**
           * التطبيع العربي (`Normalization`)، حساب التنوع اللغوي (`TTR`)، الكلمات الأكثر تكراراً، العبارات الثنائية (`Bigrams + PPMI`)، والبحث المصحّح إملائياً (`Minimum Edit Distance`).
        6. **التصدير الاحترافي:** توليد تقرير **Word عربي منسّق بالكامل (`DOCX RTL`)** جاهز للطباعة والتسليم.

        ---

        ### 🚀 طريقة التجربة السريعة
        ارفع أي ملف عربي من جهازك، أو اضغط زر **«⚡ جرّب مستنداً جاهزاً»** لاستعراض كافة التبويبات فوراً.
        """
    )

    st.markdown(
        """
        <div class="team-box">
            <div style="font-size:1.05rem; font-weight:800; color:#7dd3fc; margin-bottom:8px;">
                🎓 جامعة عجلون الوطنية — فريق العمل والإشراف
            </div>
            <div style="margin-bottom:10px; color:#e2e8f0; font-weight:700;">
                👨‍🏫 إشراف الدكتور: <span style="color:#38bdf8;">د. أحمد أبو شريعة</span>
            </div>
            <div style="margin-bottom:6px; color:#cbd5e1; font-size:0.9rem; font-weight:700;">👥 إعداد الطلبة:</div>
            <div>
                <span class="team-pill">مجدي طوالبة</span>
                <span class="team-pill">إسلام عبيدات</span>
                <span class="team-pill">أحمد عبيدات</span>
                <span class="team-pill">بيلسان المومني</span>
                <span class="team-pill">سلام أبو شريعة</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer():
    st.markdown(
        """
        <div class="app-footer">
            <b>Document Copilot Pro</b> • جامعة عجلون الوطنية • إشراف: <b>د. أحمد أبو شريعة</b><br>
            إعداد الفريق: مجدي طوالبة • إسلام عبيدات • أحمد عبيدات • بيلسان المومني • سلام أبو شريعة
        </div>
        """,
        unsafe_allow_html=True,
    )