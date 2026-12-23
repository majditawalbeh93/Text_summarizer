# core/chunker.py
from core.arabic_nlp import split_arabic_sentences


def filter_sections_by_range(
    sections: list[tuple[str, str]], start_idx: int, end_idx: int
) -> list[tuple[str, str]]:
    """تصفية الصفحات/الأقسام حسب النطاق الذي يختاره المستخدم (1-based)."""
    s = max(0, start_idx - 1)
    e = min(len(sections), end_idx)
    return sections[s:e]


def build_smart_chunks(
    cleaned_sections: list[tuple[str, str]],
    chunk_words: int = 750,
    overlap_words: int = 100,
) -> list[dict]:
    """تقسيم المستند إلى مقاطع متداخلة مع احترام حدود الجمل والفقرات."""
    chunks = []
    cur_sentences = []
    cur_sources = []
    cur_word_count = 0

    for src, txt in cleaned_sections:
        sentences = split_arabic_sentences(txt)
        if not sentences:
            sentences = [txt]

        for sent in sentences:
            w_len = len(sent.split())
            cur_sentences.append(sent)
            if not cur_sources or cur_sources[-1] != src:
                cur_sources.append(src)
            cur_word_count += w_len

            if cur_word_count >= chunk_words:
                src_label = (
                    f"{cur_sources[0]} .. {cur_sources[-1]}"
                    if len(cur_sources) > 1
                    else cur_sources[0]
                )
                chunks.append({
                    "id": len(chunks) + 1,
                    "source": src_label,
                    "sources_list": list(dict.fromkeys(cur_sources)),
                    "text": " ".join(cur_sentences),
                })

                # الاحتفاظ بتداخل (Overlap) من نهاية الجمل السابقة
                overlap_sents = []
                ov_words = 0
                for prev_s in reversed(cur_sentences):
                    overlap_sents.insert(0, prev_s)
                    ov_words += len(prev_s.split())
                    if ov_words >= overlap_words:
                        break
                cur_sentences = overlap_sents
                cur_word_count = ov_words
                cur_sources = [src]

    if cur_sentences:
        src_label = (
            f"{cur_sources[0]} .. {cur_sources[-1]}"
            if len(cur_sources) > 1
            else cur_sources[0]
        )
        chunks.append({
            "id": len(chunks) + 1,
            "source": src_label,
            "sources_list": list(dict.fromkeys(cur_sources)),
            "text": " ".join(cur_sentences),
        })

    return chunks


def group_chunks_into_units(chunks: list[dict], chunks_per_unit: int = 3) -> list[dict]:
    """تجميع المقاطع في وحدات/فصول منطقية لتشغيل التلخيص الهرمي على الملفات الطويلة."""
    units = []
    for i in range(0, len(chunks), chunks_per_unit):
        batch = chunks[i: i + chunks_per_unit]
        all_srcs = []
        for c in batch:
            all_srcs.extend(c.get("sources_list", [c["source"]]))
        unique_srcs = list(dict.fromkeys(all_srcs))
        range_label = (
            f"{unique_srcs[0]} — {unique_srcs[-1]}"
            if len(unique_srcs) > 1
            else unique_srcs[0]
        )
        units.append({
            "unit_num": len(units) + 1,
            "range_label": range_label,
            "text": "\n\n".join(f"[{c['source']}]\n{c['text']}" for c in batch),
        })
    return units