import random
import re
from typing import Dict, List


def _split_sentences(text: str) -> List[str]:
    cleaned = re.sub(r"\s+", " ", (text or "")).strip()
    if not cleaned:
        return []
    parts = re.split(r"(?<=[.!?])\s+", cleaned)
    sentences = [p.strip() for p in parts if p and len(p.strip()) >= 40]
    return sentences


def _extract_candidate_words(text: str) -> List[str]:
    words = re.findall(r"[A-Za-z][A-Za-z\-]{3,}", text or "")
    filtered = [w for w in words if len(w) >= 5]
    seen = set()
    uniq = []
    for w in filtered:
        key = w.lower()
        if key in seen:
            continue
        seen.add(key)
        uniq.append(w)
    return uniq


def generate_mcqs(text: str, min_questions: int = 30) -> List[Dict]:
    sentences = _split_sentences(text)
    candidates = _extract_candidate_words(text)

    if not candidates:
        candidates = ["concept", "process", "system", "method", "model", "data", "algorithm", "network"]

    mcqs: List[Dict] = []
    idx = 0

    while len(mcqs) < max(1, int(min_questions)):
        sentence = sentences[idx % len(sentences)] if sentences else ""
        keyword_pool = _extract_candidate_words(sentence) if sentence else []
        keyword = keyword_pool[0] if keyword_pool else candidates[(idx * 7) % len(candidates)]

        if sentence and re.search(rf"\b{re.escape(keyword)}\b", sentence):
            question_text = re.sub(rf"\b{re.escape(keyword)}\b", "____", sentence, count=1)
            question = question_text
        elif sentence:
            question = f"Which term best matches this statement? {sentence}"
        else:
            question = f"Which option best defines: {keyword}?"

        distractors = [w for w in candidates if w.lower() != keyword.lower()]
        if len(distractors) >= 3:
            sampled = random.sample(distractors, 3)
        else:
            sampled = (distractors * 3)[:3]

        options = [keyword] + sampled
        random.shuffle(options)
        letters = ["A", "B", "C", "D"]
        options_map = {letters[i]: options[i] for i in range(4)}
        correct_letter = letters[options.index(keyword)]

        mcqs.append(
            {
                "question": question,
                "options": options_map,
                "correct_answer": correct_letter,
            }
        )
        idx += 1

    return mcqs

