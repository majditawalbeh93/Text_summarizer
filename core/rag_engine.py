# core/rag_engine.py
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from config import ARABIC_STOPWORDS
from core.arabic_nlp import normalize_arabic
from core.ai_engine import generate_text


def retrieve_relevant_chunks(question: str, chunks: list[dict], top_k: int = 4) -> list[dict]:
    """استرجاع المقاطع الأكثر صلة بالسؤال العربي مع حساب درجة التشابه (Cosine Similarity)."""
    if not chunks:
        return []

    norm_docs = [normalize_arabic(c["text"]) for c in chunks]
    norm_q = normalize_arabic(question)
    norm_stops = list({normalize_arabic(w) for w in ARABIC_STOPWORDS})

    try:
        vec = TfidfVectorizer(stop_words=norm_stops, ngram_range=(1, 2), min_df=1)
        X = vec.fit_transform(norm_docs + [norm_q])
        sims = cosine_similarity(X[-1], X[:-1]).ravel()
        top_idx = np.argsort(sims)[::-1][:top_k]

        results = []
        for i in top_idx:
            item = dict(chunks[i])
            item["score"] = round(float(sims[i]) * 100, 1)
            results.append(item)
        return results
    except Exception:
        return [dict(c, score=0.0) for c in chunks[:top_k]]


def answer_with_rag(
    api_key: str,
    question: str,
    relevant_chunks: list[dict],
    chat_history: list[dict],
    mode_name: str = "دقيق ورسمي",
) -> dict:
    """توليد إجابة عربية موثّقة مع ذاكرة محادثة وإسناد نظيف غير مكرر."""
    # تمرير آخر رسالتين كذاكرة محادثة لفهم أسئلة المتابعة
    recent_history = chat_history[-4:] if chat_history else []
    history_block = ""
    if recent_history:
        lines = []
        for m in recent_history:
            role_ar = "المستخدم" if m["role"] == "user" else "المساعد"
            lines.append(f"{role_ar}: {m['content'][:400]}")
        history_block = "سجل المحادثة السابقة:\n" + "\n".join(lines) + "\n\n"

    context_block = "\n\n".join(
        f"[{c['source']}]\n{c['text'][:3500]}" for c in relevant_chunks
    )

    prompt = (
        "أنت مساعد ذكي متخصص في تحليل المستندات العربية (Document Copilot Pro).\n"
        "أجب عن سؤال المستخدم باللغة العربية الفصحى الواضحة اعتماداً **فقط** على المقاطع المسترجعة أدناه.\n"
        "قواعد صارمة:\n"
        "1. اذكر المصدر بين قوسين مربعين مثل [صفحة X] أو [شريحة Y] بجانب المعلومة المهمة.\n"
        "2. لا تكرر قائمة المصادر في نهاية الإجابة (النظام يعرضها تلقائياً كشارات).\n"
        "3. إذا لم تجد الإجابة في المقاطع، قل بوضوح: (هذه المعلومة غير موجودة في المقاطع المستخرجة من المستند).\n\n"
        f"{history_block}"
        f"سؤال المستخدم الحالي:\n{question}\n\n"
        f"المقاطع المسترجعة من المستند:\n{context_block}"
    )

    answer_text = generate_text(api_key, prompt, mode_name=mode_name)

    # تجميع شارات المصادر بدون تكرار
    unique_sources = list(dict.fromkeys(c["source"] for c in relevant_chunks))
    return {
        "answer": answer_text,
        "sources": unique_sources,
        "chunks": relevant_chunks,
    }