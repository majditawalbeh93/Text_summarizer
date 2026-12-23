# core/extractive.py
import re
from collections import Counter
from core.arabic_nlp import tokenize_arabic


def extractive_arabic_summary(text: str, ratio: float = 0.15, max_sentences: int = 8, max_words: int = 350) -> str:
    """ملخص استخراجي عربي سريع ونظيف (Baseline) معتمد على أوزان الكلمات."""
    if not text or not text.strip():
        return ""

    # إزالة رموز التلف وتقسيم الجمل
    clean_text = re.sub(r"\[صفحة\s*\d+\]", " ", text)
    raw_sentences = [s.strip() for s in re.split(r"(?<=[.!؟])\s+|\n+", clean_text) if len(s.strip()) >= 30]

    # استبعاد الجمل التي تحتوي على رموز تلف () أو نص غير عربي مشوّه
    sentences = [s for s in raw_sentences if "\ufffd" not in s and len(tokenize_arabic(s, min_len=2)) >= 6]
    if not sentences:
        sentences = [s.replace("\ufffd", "") for s in raw_sentences[:max_sentences]]

    all_tokens = tokenize_arabic(" ".join(sentences), remove_stopwords=True, min_len=3)
    if not all_tokens:
        return "\n".join(f"- {s}" for s in sentences[:max_sentences])

    freq = Counter(all_tokens)
    max_f = max(freq.values())

    scored = []
    for idx, sent in enumerate(sentences):
        s_tokens = tokenize_arabic(sent, remove_stopwords=True, min_len=3)
        if not s_tokens:
            continue
        score = sum(freq[w] / max_f for w in s_tokens) / (len(s_tokens) ** 0.5)
        scored.append((idx, score, sent))

    target_k = min(max_sentences, max(3, int(len(sentences) * ratio)))
    top_scored = sorted(scored, key=lambda x: x[1], reverse=True)[:target_k]
    top_ordered = sorted(top_scored, key=lambda x: x[0])

    selected_lines = []
    word_count = 0
    for _, _, sent in top_ordered:
        w_len = len(sent.split())
        if word_count + w_len > max_words and selected_lines:
            break
        selected_lines.append(f"- {sent}")
        word_count += w_len

    return "\n".join(selected_lines)