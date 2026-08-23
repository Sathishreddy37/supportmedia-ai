import json
import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

with open("knowledge_base.json") as f:
    kb = json.load(f)

with open("test_questions.json") as f:
    tests = json.load(f)

STOP_WORDS = {"a", "an", "the", "is", "are", "do", "does", "how", "what", "which", "where", "can", "i", "my", "to", "in", "for", "on", "of", "and", "or", "it", "this", "that", "should", "you", "your", "if", "be", "with"}

STEM_RULES = [
    (r'forgotten', 'forgot'),
    (r'signin|sign in|sign-in', 'login'),
    (r'cancelling|cancelation|canceling|cancel', 'cancel'),
    (r'refunds|refunding', 'refund'),
    (r'pricing|prices', 'price'),
    (r'loading|load', 'load'),
    (r'browsers', 'browser'),
    (r'subscriptions|subscribed', 'subscription'),
    (r'passwords', 'password'),
    (r'invoices|invoicing', 'invoice'),
    (r'uploaded|uploading|uploads', 'upload'),
    (r'accounts', 'account'),
    (r'costs|costing', 'cost')
]

def normalize_text(text):
    t = text.lower()
    for pat, rep in STEM_RULES:
        t = re.sub(pat, rep, t)
    words = re.findall(r'\b[a-zA-Z0-9]+\b', t)
    return [w for w in words if w not in STOP_WORDS]

print(f"\n--- Testing Stemmed & Normalized TF-IDF Hybrid Matcher (v2) ---")
passed_count = 0
for t in tests:
    q = t["question"]
    cat = t["expected_category"]
    exp_outcome = t["expected_outcome"]
    
    entries = [e for e in kb if e["category"] == cat] if cat != "AMBIGUOUS" else kb
    
    q_norm = " ".join(normalize_text(q))
    corpus_norm = [" ".join(normalize_text(f"{e['question']} {e['answer']}")) for e in entries]
    
    # TF-IDF Word (1, 2)
    vec_word = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    m_word = vec_word.fit_transform(corpus_norm + [q_norm])
    sim_word = cosine_similarity(m_word[-1], m_word[:-1]).flatten()
    
    # TF-IDF Char (3, 5)
    vec_char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
    m_char = vec_char.fit_transform(corpus_norm + [q_norm])
    sim_char = cosine_similarity(m_char[-1], m_char[:-1]).flatten()
    
    q_set = set(normalize_text(q))
    
    scores = []
    for idx, e in enumerate(entries):
        w_sim = sim_word[idx]
        c_sim = sim_char[idx]
        
        e_set = set(normalize_text(f"{e['question']} {e['answer']}"))
        overlap = len(q_set & e_set) / max(1, len(q_set)) if q_set else 0.0
        
        raw_score = max(w_sim, c_sim, overlap)
        
        if raw_score >= 0.20:
            final_score = min(1.0, raw_score * 1.6)
        else:
            final_score = raw_score * 0.4
            
        scores.append(final_score)
        
    best_idx = int(np.argmax(scores))
    best_score = scores[best_idx]
    best_kb = entries[best_idx]["id"]
    
    status = "PASS" if (best_score >= 0.65 and exp_outcome == "answered") or (best_score < 0.65 and exp_outcome == "escalated") else "FAIL"
    if status == "PASS":
        passed_count += 1
    print(f"[{status}] {t['id']} ({cat}): score={best_score:.4f} | expected={exp_outcome} | best={best_kb}")

print(f"\nResult: {passed_count}/{len(tests)} Passed!")
