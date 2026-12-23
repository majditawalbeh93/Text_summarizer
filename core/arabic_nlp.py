# core/arabic_nlp.py
import math
import re
from collections import Counter

ARABIC_STOPWORDS = {
    "في", "من", "على", "إلى", "الى", "عن", "مع", "هذا", "هذه", "ذلك", "تلك",
    "التي", "الذي", "الذين", "التى", "الذى", "أن", "ان", "إن", "كان", "كانت",
    "يكون", "تكون", "ما", "لا", "لم", "لن", "قد", "هو", "هي", "هم", "هن",
    "نحن", "أنت", "انت", "أنا", "انا", "كل", "بعض", "بين", "أو", "او", "ثم",
    "حتى", "حيث", "كما", "لكن", "ولكن", "أكثر", "اكثر", "أي", "اي", "بعد",
    "قبل", "عند", "منذ", "خلال", "ضد", "نحو", "فوق", "تحت", "أمام", "امام",
    "وراء", "حول", "دون", "غير", "سوى", "إلا", "الا", "فقط", "جدا", "جداً",
    "أيضا", "ايضا", "أيضاً", "عبر", "ضمن", "لدى", "لها", "له", "بها", "به",
    "فيها", "فيه", "منها", "منه", "عليها", "عليه", "إليها", "إليه", "التي",
    "وهي", "وهو", "التي", "عام", "سنة", "صفحة", "الفصل", "الوحدة", "الشكل",
    "مما", "فيما", "بما", "لما", "عما", "كما", "التي", "ال", "الح", "الم",
}

_DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u0640]")
_NON_ARABIC_RE = re.compile(r"[^\u0621-\u064A\s]")


def normalize_arabic(text: str) -> str:
    if not text:
        return ""
    text = text.replace("\ufffd", " ")
    text = _DIACRITICS_RE.sub("", text)
    text = re.sub(r"[إأآا]", "ا", text)
    text = text.replace("ى", "ي").replace("ة", "ه")
    return text


def tokenize_arabic(text: str, remove_stopwords: bool = False, min_len: int = 3) -> list[str]:
    norm = normalize_arabic(text)
    cleaned = _NON_ARABIC_RE.sub(" ", norm)
    tokens = [w for w in cleaned.split() if len(w) >= min_len]
    if remove_stopwords:
        tokens = [w for w in tokens if w not in ARABIC_STOPWORDS]
    return tokens


def compute_text_stats(text: str) -> dict:
    clean = text.replace("\ufffd", " ")
    words = tokenize_arabic(clean, remove_stopwords=False, min_len=2)
    total_tokens = len(words)
    unique_types = len(set(words))
    ttr = round((unique_types / max(1, total_tokens)) * 100, 1)
    sentences = [s.strip() for s in re.split(r"[.!؟\n]+", clean) if len(s.strip()) > 15]
    num_sentences = max(1, len(sentences))
    avg_len = round(total_tokens / num_sentences, 1)
    return {
        "tokens": total_tokens,
        "types": unique_types,
        "ttr": ttr,
        "sentences": num_sentences,
        "avg_sentence_len": avg_len,
    }


def extract_top_unigrams(text: str, top_n: int = 15) -> list[tuple[str, int]]:
    tokens = tokenize_arabic(text, remove_stopwords=True, min_len=3)
    return Counter(tokens).most_common(top_n)


def extract_top_bigrams_ppmi(text: str, top_n: int = 12, min_freq: int = 3) -> list[dict]:
    tokens = tokenize_arabic(text, remove_stopwords=True, min_len=3)
    n = len(tokens)
    if n < 2:
        return []
    uni_counts = Counter(tokens)
    bi_counts = Counter(zip(tokens, tokens[1:]))

    results = []
    for (w1, w2), c12 in bi_counts.items():
        if c12 < min_freq or w1 == w2:
            continue
        p12 = c12 / (n - 1)
        p1 = uni_counts[w1] / n
        p2 = uni_counts[w2] / n
        pmi = math.log2(p12 / (p1 * p2)) if (p1 * p2) > 0 else 0.0
        ppmi = max(0.0, round(pmi, 2))
        results.append({"phrase": f"{w1} {w2}", "count": c12, "ppmi": ppmi})

    results.sort(key=lambda x: (x["count"], x["ppmi"]), reverse=True)
    return results[:top_n]


def levenshtein_distance(s1: str, s2: str) -> int:
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if not s2:
        return len(s1)
    prev = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1, start=1):
        curr = [i]
        for j, c2 in enumerate(s2, start=1):
            cost = 0 if c1 == c2 else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def fuzzy_search_in_sections(query: str, sections: list[tuple[str, str]], max_dist: int = 2) -> dict:
    q_norm = normalize_arabic(query).strip()
    if not q_norm:
        return {"exact_matches": [], "suggestion": None}

    exact = []
    vocab = set()
    for src, txt in sections:
        clean_txt = txt.replace("\ufffd", " ")
        norm_txt = normalize_arabic(clean_txt)
        vocab.update(tokenize_arabic(clean_txt, remove_stopwords=False, min_len=3))
        if q_norm in norm_txt:
            idx = norm_txt.find(q_norm)
            start = max(0, idx - 60)
            end = min(len(clean_txt), idx + 140)
            exact.append({"source": src, "snippet": "..." + clean_txt[start:end].replace("\n", " ") + "..."})

    if exact:
        return {"exact_matches": exact, "suggestion": None}

    best_word = None
    best_d = max_dist + 1
    for w in vocab:
        if abs(len(w) - len(q_norm)) > max_dist:
            continue
        d = levenshtein_distance(q_norm, w)
        if d < best_d:
            best_d = d
            best_word = w

    return {"exact_matches": [], "suggestion": best_word}
def split_arabic_sentences(text: str) -> list[str]:
    if not text:
        return []
    clean = text.replace("\ufffd", " ")
    raw = re.split(r"(?<=[.!؟?])\s+|\n+", clean)
    return [s.strip() for s in raw if s.strip()]
