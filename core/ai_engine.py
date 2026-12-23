# core/ai_engine.py
import json
import re
import time
from config import FALLBACK_MODELS, GENERATION_MODES, SUMMARY_PERSONAS

try:
    from google import genai
    from google.genai import types
except Exception:
    genai = None
    types = None


def generate_text(
    api_key: str,
    prompt: str,
    mode_name: str = "متوازن",
    json_mode: bool = False,
    max_retries: int = 3,
) -> str:
    """توليد النص مع Fallback صامت وإعادة محاولة ذكية لكل الأخطاء المؤقتة."""
    if genai is None:
        raise RuntimeError("حزمة المحرك الذكي غير مثبتة في البيئة الحالية.")
    if not api_key or not api_key.strip():
        raise RuntimeError("يرجى تفعيل مفتاح الربط في الإعدادات لتشغيل التحليل الذكي.")

    client = genai.Client(api_key=api_key.strip())
    mode_cfg = GENERATION_MODES.get(mode_name, GENERATION_MODES["متوازن"])

    gen_config = None
    if types is not None:
        cfg_kwargs = {
            "temperature": mode_cfg["temperature"],
            "top_p": mode_cfg["top_p"],
        }
        if json_mode:
            cfg_kwargs["response_mime_type"] = "application/json"
        gen_config = types.GenerateContentConfig(**cfg_kwargs)

    last_err = None
    for model_id in FALLBACK_MODELS:
        for attempt in range(max_retries):
            try:
                if gen_config is not None:
                    resp = client.models.generate_content(
                        model=model_id, contents=prompt, config=gen_config
                    )
                else:
                    resp = client.models.generate_content(model=model_id, contents=prompt)
                txt = (getattr(resp, "text", None) or "").strip()
                if txt:
                    return txt
                # إذا رجع رد فارغ نعيد المحاولة
                time.sleep(3)
            except Exception as e:
                last_err = e
                err_str = str(e).lower()
                print(f"[AI Engine Log] model={model_id} attempt={attempt+1} error={e}")

                # خطأ مفتاح غير صالح: نوقف فوراً
                if any(k in err_str for k in ("api_key_invalid", "invalid api key", "permission_denied", "401", "403")):
                    raise RuntimeError("مفتاح الربط غير صالح أو لا يملك صلاحية الوصول.") from e

                # نموذج غير موجود: ننتقل فوراً للنموذج الاحتياطي التالي
                if any(k in err_str for k in ("404", "not_found", "no longer available", "not found")):
                    break

                # أي خطأ مؤقت (ضغط 429 / سيرفر 500-503 / انقطاع اتصال / timeout): ننتظر ونعيد
                wait_sec = 6 * (attempt + 1)
                time.sleep(wait_sec)
                continue

    raise RuntimeError(
        "الخدمة مشغولة مؤقتاً أو تم الوصول لحد الطلبات. تم حفظ الوحدات المنجزة، اضغط الزر مجدداً للاستكمال."
    ) from last_err


def _extract_json_block(raw_text: str):
    """استخراج JSON بأمان حتى لو أحيط بعلامات Markdown."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text.strip(), flags=re.I)
    return json.loads(cleaned)


def run_hierarchical_summary(
    api_key: str,
    units: list[dict],
    detail_level: str = "متوسط",
    mode_name: str = "متوازن",
    persona: str = "عام / متوازن",
    progress_callback=None,
    cached_units: dict | None = None,
) -> dict:
    """
    معمارية التلخيص الهرمي (Map-Reduce) مع حفظ التقدم (Checkpoint/Resume):
    إذا توقفت وحدة في المنتصف، تُحفظ الوحدات السابقة ويُستكمل من نقطة التوقف مباشرة.
    """
    persona_desc = SUMMARY_PERSONAS.get(persona, SUMMARY_PERSONAS["عام / متوازن"])
    if cached_units is None:
        cached_units = {}

    unit_summaries = []
    total_units = len(units)

    for idx, u in enumerate(units, start=1):
        u_key = f"{u['unit_num']}_{u['range_label']}_{detail_level}_{persona}"
        if progress_callback:
            progress_callback(idx, total_units, u["range_label"])

        if u_key in cached_units:
            summary_txt = cached_units[u_key]
        else:
            map_prompt = (
                "أنت محلل وثائق عربي محترف. لخّص الوحدة التالية باللغة العربية الفصحى فقط، "
                "دون اختلاق أي معلومة غير موجودة في النص.\n"
                f"أسلوب الجمهور المستهدف: {persona_desc}\n"
                f"مستوى التفصيل المطلوب: {detail_level}\n"
                "قدّم المخرجات بصيغة منظمة:\n"
                "- **الفكرة المحورية** (سطران).\n"
                "- **أهم النقاط والتفاصيل** (3 إلى 5 نقاط مركزة مع ذكر رقم الصفحة/الشريحة إن وجد).\n"
                "- **الأرقام والتواريخ أو المصطلحات البارزة** (إن وجدت).\n\n"
                f"النطاق: {u['range_label']}\n"
                f"النص:\n{u['text'][:9000]}"
            )
            summary_txt = generate_text(api_key, map_prompt, mode_name=mode_name)
            cached_units[u_key] = summary_txt
            if idx < total_units:
                time.sleep(2.5)

        unit_summaries.append({
            "unit_num": u["unit_num"],
            "range_label": u["range_label"],
            "summary": summary_txt,
        })

    combined_notes = "\n\n".join(
        f"### الوحدة {item['unit_num']} ({item['range_label']})\n{item['summary']}"
        for item in unit_summaries
    )

    reduce_prompt = (
        "أنت محرر تقارير تنفيذية وأكاديمية باللغة العربية الفصحى فقط.\n"
        f"أسلوب الجمهور المستهدف: {persona_desc}\n"
        f"مستوى التفصيل: {detail_level}\n"
        "اعتماداً على ملخصات الوحدات التالية فقط (دون إضافة أي معلومة خارجية)، أنشئ تقريراً عربياً متكاملاً يتضمن الأقسام التالية بالترتيب:\n"
        "## 1. النبذة التنفيذية\n"
        "(فقرة مركزة من 6 إلى 8 أسطر تلخص جوهر المستند بالكامل).\n"
        "## 2. المحاور والاستنتاجات الرئيسية\n"
        "(نقاط منظمة تغطي كافة الوحدات دون اختزال مخل، مع ذكر النطاق/الصفحة بين قوسين مربعين).\n"
        "## 3. خلاصة الأرقام والتواريخ والقرارات\n"
        "(جدول أو نقاط مركزة للأرقام والنسب والتوصيات المذكورة في المستند).\n"
        "## 4. أبرز المصطلحات والمفاهيم\n"
        "(تعريف موجز لأهم 5 مصطلحات وردت في المستند).\n\n"
        f"ملخصات الوحدات:\n{combined_notes[:32000]}"
    )

    executive_report = generate_text(api_key, reduce_prompt, mode_name=mode_name)
    return {
        "executive_report": executive_report,
        "unit_summaries": unit_summaries,
    }


def extract_key_facts_table(api_key: str, full_text: str, mode_name: str = "دقيق ورسمي") -> list[dict]:
    """استخراج جدول الحقائق والكيانات (تواريخ، أرقام، جهات، قرارات) بصيغة JSON."""
    prompt = (
        "استخرج أهم الحقائق والكيانات المذكورة في النص العربي التالي (تواريخ، أرقام/نسب/مبالغ، جهات/أشخاص، قرارات/توصيات).\n"
        "أرجع النتيجة بصيغة JSON Array فقط، كل عنصر يحتوي على المفاتيح:\n"
        '{"category": "رقم/تاريخ/جهة/قرار", "fact": "نص الحقيقة باختصار", "source": "رقم الصفحة أو القسم"}\n'
        "استخرج من 6 إلى 12 حقيقة كحد أقصى دون اختلاق.\n\n"
        f"النص:\n{full_text[:18000]}"
    )
    raw = generate_text(api_key, prompt, mode_name=mode_name, json_mode=True)
    try:
        data = _extract_json_block(raw)
        if isinstance(data, list):
            return data
    except Exception:
        pass
    return []


def generate_interactive_quiz(api_key: str, full_text: str, num_q: int = 5) -> list[dict]:
    """توليد اختبار تفاعلي (MCQ) باللغة العربية بصيغة JSON."""
    prompt = (
        f"أنشئ {num_q} أسئلة اختيار من متعدد (MCQ) باللغة العربية الفصحى مبنية **فقط** على النص التالي.\n"
        "أرجع النتيجة بصيغة JSON Array فقط، كل عنصر يحتوي على:\n"
        '{"question": "نص السؤال", "options": ["أ", "ب", "ج", "د"], "answer_index": 0, "explanation": "تبرير مختصر مع رقم الصفحة"}\n'
        "تأكد أن answer_index رقم صحيح بين 0 و 3.\n\n"
        f"النص:\n{full_text[:18000]}"
    )
    raw = generate_text(api_key, prompt, mode_name="دقيق ورسمي", json_mode=True)
    try:
        data = _extract_json_block(raw)
        if isinstance(data, list):
            return data
    except Exception:
        pass
    return []


def compare_two_documents(api_key: str, doc1_name: str, doc1_text: str, doc2_name: str, doc2_text: str) -> str:
    """مقارنة مستندين عربيين واستخراج أوجه التشابه والاختلاف والتعديلات الجوهرية."""
    prompt = (
        "أنت مدقق وثائق عربي خبير. قارن بين المستندين التاليين باللغة العربية الفصحى:\n"
        f"- **المستند الأول:** {doc1_name}\n"
        f"- **المستند الثاني:** {doc2_name}\n\n"
        "قدّم المقارنة في الأقسام التالية:\n"
        "1. **أوجه التشابه الرئيسية.**\n"
        "2. **الفروقات والتعديلات الجوهرية** (في جدول منظم: المحور | المستند الأول | المستند الثاني).\n"
        "3. **ما أُضيف أو حُذف** في المستند الثاني.\n"
        "4. **الخلاصة التنفيذية للمقارنة.**\n\n"
        f"--- المستند الأول ---\n{doc1_text[:14000]}\n\n"
        f"--- المستند الثاني ---\n{doc2_text[:14000]}"
    )
    return generate_text(api_key, prompt, mode_name="دقيق ورسمي")