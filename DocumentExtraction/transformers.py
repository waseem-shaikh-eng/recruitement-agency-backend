from sentence_transformers import SentenceTransformer, util
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import difflib
import re

model = SentenceTransformer("sentence-transformers/all-mpnet-base-v2")

def find_difference(doc1, doc2):
    emb1 = model.encode(doc1, convert_to_tensor=True)
    emb2 = model.encode(doc2, convert_to_tensor=True)
    score = cosine_similarity([emb1.cpu().numpy()], [emb2.cpu().numpy()])[0][0]
    return score


def split_into_sentences(text: str):
    """
    Very simple sentence splitter. Replace with spaCy/NLTK if you want better.
    """
    # Split on ., ?, ! followed by space/newline
    parts = re.split(r'(?<=[.!?])\s+', text.strip())
    return [p.strip() for p in parts if p.strip()]


def word_level_highlight(a: str, b: str):
    """
    Word-level diff with inline markers:
      - Removed: [- ... -]
      - Added:   [+ ... +]
    Returns a string combining both, leaning towards the 'b' version (new).
    """
    a_words = a.split()
    b_words = b.split()
    sm = difflib.SequenceMatcher(None, a_words, b_words)

    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            out.extend(b_words[j1:j2])
        elif tag == "delete":   # only in a
            out.append("[-" + " ".join(a_words[i1:i2]) + "-]")
        elif tag == "insert":   # only in b
            out.append("[+" + " ".join(b_words[j1:j2]) + "+]")
        elif tag == "replace":
            out.append("[-" + " ".join(a_words[i1:i2]) + "-]")
            out.append("[+" + " ".join(b_words[j1:j2]) + "+]")

    return " ".join(out)


def semantic_diff_v2(
    doc1: str,
    doc2: str,
    same_threshold: float = 0.85,
    modified_threshold: float = 0.60,
):
    """
    Returns only differences between doc1 and doc2.

    Output = list of dicts:
      {
        "type": "modified" | "removed" | "added",
        "doc1_sentence": str | None,
        "doc2_sentence": str | None,
        "similarity": float | None,
        "highlight": str | None  # for modified only
      }
    """

    sents1 = split_into_sentences(doc1)
    sents2 = split_into_sentences(doc2)

    if not sents1 and not sents2:
        return []

    emb1 = model.encode(sents1, convert_to_tensor=True) if sents1 else None
    emb2 = model.encode(sents2, convert_to_tensor=True) if sents2 else None

    diffs = []

    if emb1 is None:
        # All sentences are added
        for s in sents2:
            diffs.append({
                "type": "added",
                "doc1_sentence": None,
                "doc2_sentence": s,
                "similarity": None,
                "highlight": None,
            })
        return diffs

    if emb2 is None:
        # All sentences are removed
        for s in sents1:
            diffs.append({
                "type": "removed",
                "doc1_sentence": s,
                "doc2_sentence": None,
                "similarity": None,
                "highlight": None,
            })
        return diffs

    # Similarity matrix: shape (len(sents1), len(sents2))
    sim_matrix = util.cos_sim(emb1, emb2).cpu().numpy()

    matched_j = set()

    # Pass 1: go through doc1 sentences and classify
    for i, s1 in enumerate(sents1):
        row = sim_matrix[i]
        j_best = int(row.argmax())
        best_sim = float(row[j_best])

        if best_sim >= same_threshold:
            # Essentially same; skip – you said you only want diff
            matched_j.add(j_best)
            continue

        if best_sim >= modified_threshold:
            # Modified sentence; highlight word-level differences
            s2 = sents2[j_best]
            matched_j.add(j_best)
            highlight = word_level_highlight(s1, s2)
            diffs.append({
                "type": "modified",
                "doc1_sentence": s1,
                "doc2_sentence": s2,
                "similarity": best_sim,
                "highlight": highlight,
            })
        else:
            # No good match in doc2 -> removed
            diffs.append({
                "type": "removed",
                "doc1_sentence": s1,
                "doc2_sentence": None,
                "similarity": best_sim,
                "highlight": None,
            })

    # Pass 2: any sentence in doc2 not matched at all = added
    for j, s2 in enumerate(sents2):
        if j not in matched_j:
            diffs.append({
                "type": "added",
                "doc1_sentence": None,
                "doc2_sentence": s2,
                "similarity": None,
                "highlight": None,
            })

    return diffs
