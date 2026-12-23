# core/evaluator.py
import json
import re
from collections import Counter
from core.arabic_nlp import tokenize_arabic
from core.ai_engine import generate_text


def _ngram_list(tokens: list[str], n: int) -> list[tuple]:
    return [tuple(tokens[i: i + n]) for i in range(len(tokens) - n + 1)]


def _lcs_length(a: list[str], b: list[str]) -> int:
    """حساب أطول تسلسل مشترك (LCS) لـ ROUGE-L."""
    # تحديد سقف للسرعة في النصوص الطويلة
    a, b = a[:400], b[:400]
    n, m = len(a), len(b)
    prev = [0] * (m + 1)
    for i in range(1, n + 1):
        curr = [0] * (m + 1)
        for j in range(1, m + 1):
            if a[i - 1] == b[j - 1]:
                curr[j] = prev[j - 1] + 1
            else:
                curr[j] = max(prev[j], curr[j - 1])
        prev = curr
    return prev[m]


def compute_arabic_rouge(candidate_text: str, reference_text: str) -> dict:
    """حساب ROUGE-1 و ROUGE-2 و ROUGE-L للغة العربية بعد التوحيد."""
    cand = tokenize_arabic(candidate_text, remove_stopwords=False)
    ref = tokenize_arabic(reference_text, remove_stopwords=False)
    if not cand or not ref:
        return {"rouge1": 0.0, "rouge2": 0.0, "rougeL": 0.0}

    def f1_ngram(n: int) -> float:
        c_ng = Counter(_ngram_list(cand, n))
        r_ng = Counter(_ngram_list(ref, n))
        overlap = sum((c_ng & r_ng).values())
        prec = overlap / max(1, sum(c_ng.values()))
        rec = overlap / max(1, sum(r_ng.values()))
        return round((2 * prec * rec / (prec + rec)) * 100, 1) if (prec + rec) > 0 else 0.0

    lcs = _lcs_length(cand, ref)
    p_l = lcs / max(1, min(len(cand), 400))
    r_l = lcs / max(1, min(len(ref), 400))
    rouge_l = round((2 * p_l * r_l / (p_l + r_l)) * 100, 1) if (p_l + r_l) > 0 else 0.0

    return {
        "rouge1": f1_ngram(1),
        "rouge2": f1_ngram(2),
        "rougeL": rouge_l,
    }


def compute_compression_and_coverage(original_text: str, summary_text: str, top_keywords: list[tuple[str, int]]) -> dict:
    """مؤشرات المقارنة الكمية: نسبة الضغط وتغطية الكلمات المفتاحية."""
    orig_words = max(1, len(original_text.split()))
    sum_words = len(summary_text.split())
    compression = round((1 - (sum_words / orig_words)) * 100, 1)

    sum_tokens = set(tokenize_arabic(summary_text, remove_stopwords=True))
    kw_words = [w for w, _ in top_keywords]
    covered = sum(1 for w in kw_words if w in sum_tokens)
    kw_coverage = round((covered / max(1, len(kw_words))) * 100, 1)

    return {
        "summary_words": sum_words,
        "compression_ratio": max(0.0, compression),
        "keyword_coverage": kw_coverage,
    }


def run_geval_and_hallucination_check(api_key: str, source_text: str, summary_text: str) -> dict:
    """
    تطبيق عملي لـ G-EVAL (AI Judging AI) + مدقق الهلوسة والموثوقية (Hallucination Check).
    """
    prompt = (
        "أنت مقيم علمي متخصص في جودة التلخيص العربي وكشف الهلوسة (G-EVAL & Faithfulness Judge).\n"
        "قارن بين النص الأصلي والملخص التوليدي، وأرجع تقييماً دقيقاً بصيغة JSON فقط يحتوي على:\n"
        "{\n"
        '  "coherence": 4.5,\n'
        '  "logic": 4.5,\n'
        '  "completeness": 4.0,\n'
        '  "clarity": 4.8,\n'
        '  "overall": 4.5,\n'
        '  "faithfulness_percent": 95,\n'
        '  "hallucinations": ["اذكر أي معلومة غير موجودة في النص الأصلي أو تناقض إن وجد، وإلا قائمة فارغة"],\n'
        '  "verdict": "تقييم موجز من سطرين بالعربية يوضح نقاط القوة وأي ملاحظة."\n'
        "}\n"
        "الدرجات من 1.0 إلى 5.0، ونسبة الموثوقية من 0 إلى 100.\n\n"
        f"--- النص الأصلي (عينة) ---\n{source_text[:15000]}\n\n"
        f"--- الملخص التوليدي ---\n{summary_text[:6000]}"
    )
    raw = generate_text(api_key, prompt, mode_name="دقيق ورسمي", json_mode=True)
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.I)
    try:
        return json.loads(cleaned)
    except Exception:
        return {
            "coherence": 0, "logic": 0, "completeness": 0, "clarity": 0,
            "overall": 0, "faithfulness_percent": 0,
            "hallucinations": [], "verdict": "تعذر تحليل نتيجة التقييم حالياً."
        }