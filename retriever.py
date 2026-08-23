import json
import os
import re
from typing import List, Dict, Any, Tuple
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from dotenv import load_dotenv

load_dotenv()

DEFAULT_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.25"))

STOP_WORDS = {
    "a", "an", "the", "is", "are", "do", "does", "how", "what", "which", "where",
    "can", "i", "my", "to", "in", "for", "on", "of", "and", "or", "it", "this",
    "that", "should", "you", "your", "if", "be", "with"
}

def normalize_text(text: str) -> str:
    """Cleans text for TF-IDF vectorization."""
    if not text:
        return ""
    t = text.lower()
    words = re.findall(r'\b[a-zA-Z0-9]+\b', t)
    filtered = [w for w in words if w not in STOP_WORDS]
    return " ".join(filtered)

class TaskFlowRetriever:
    """
    RAG Retriever for TaskFlow Knowledge Base using Pure TF-IDF Cosine Similarity.
    Searches canonical questions, aliases, topics, problem statements, and answers.
    Supports category-filtered retrieval with graceful full-KB fallback.
    """
    def __init__(self, kb_path: str = "knowledge_base.json", threshold: float = DEFAULT_THRESHOLD):
        self.kb_path = kb_path
        self.threshold = threshold
        self.kb_entries: List[Dict[str, Any]] = []
        self.load_kb()

    def load_kb(self) -> None:
        """Loads knowledge base entries from JSON file."""
        if not os.path.exists(self.kb_path):
            raise FileNotFoundError(f"Knowledge base file not found at {self.kb_path}")
        
        with open(self.kb_path, "r", encoding="utf-8") as f:
            self.kb_entries = json.load(f)

    def _compute_best_match(self, query: str, entries: List[Dict[str, Any]]) -> Tuple[Dict[str, Any], float]:
        """
        Computes pure TF-IDF cosine similarity between query and candidate KB entries.
        Evaluates canonical questions, individual aliases, topics, problems, and full document text.
        """
        if not entries:
            return {}, 0.0

        q_norm = normalize_text(query)
        if not q_norm:
            return entries[0], 0.0

        # Construct corpus list for questions, aliases, and full texts
        all_candidate_phrases = []
        entry_mapping = []

        for idx, e in enumerate(entries):
            # Canonical question
            all_candidate_phrases.append(normalize_text(e['question']))
            entry_mapping.append(idx)

            # Topic
            if e.get("topic"):
                all_candidate_phrases.append(normalize_text(e['topic']))
                entry_mapping.append(idx)

            # Problem
            if e.get("problem"):
                all_candidate_phrases.append(normalize_text(e['problem']))
                entry_mapping.append(idx)

            # Individual aliases
            for alias in e.get("aliases", []):
                all_candidate_phrases.append(normalize_text(alias))
                entry_mapping.append(idx)

            # Full text
            full_text = f"{e['question']} {' '.join(e.get('aliases', []))} {e.get('topic', '')} {e.get('problem', '')} {e['answer']}"
            all_candidate_phrases.append(normalize_text(full_text))
            entry_mapping.append(idx)

        try:
            vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
            tfidf_matrix = vec.fit_transform(all_candidate_phrases + [q_norm])
            similarities = cosine_similarity(tfidf_matrix[-1], tfidf_matrix[:-1]).flatten()

            # Aggregate maximum similarity per KB entry index
            entry_scores = {i: 0.0 for i in range(len(entries))}
            for phrase_idx, score in enumerate(similarities):
                mapped_e_idx = entry_mapping[phrase_idx]
                if score > entry_scores[mapped_e_idx]:
                    entry_scores[mapped_e_idx] = score

        except ValueError:
            return entries[0], 0.0

        best_idx = max(entry_scores, key=entry_scores.get)
        best_score = float(entry_scores[best_idx])

        return entries[best_idx], round(best_score, 4)

    def retrieve(
        self,
        query: str,
        predicted_category: str,
        classification_confidence: float
    ) -> Tuple[Dict[str, Any], float, bool]:
        """
        Retrieves best matching KB entry.
        
        Logic:
        1. If category is known (not AMBIGUOUS) and class confidence >= 0.5:
           - Perform filtered retrieval within predicted_category.
           - If best filtered score < threshold, check unfiltered KB as fallback
             to catch potential misclassifications.
        2. Else (AMBIGUOUS or confidence < 0.5):
           - Search full KB unfiltered directly.

        Returns: (best_kb_entry, retrieval_confidence, searched_filtered)
        """
        if not query or not query.strip() or not self.kb_entries:
            return {}, 0.0, False

        category_upper = predicted_category.upper()
        
        # 1. Primary Filtered Search
        if category_upper != "AMBIGUOUS" and classification_confidence >= 0.5:
            filtered_entries = [
                e for e in self.kb_entries
                if e.get("category", "").upper() == category_upper
            ]
            
            if filtered_entries:
                best_filtered, filtered_score = self._compute_best_match(query, filtered_entries)
                
                # If filtered match meets threshold, return immediately
                if filtered_score >= self.threshold:
                    return best_filtered, filtered_score, True
                
                # Fallback to unfiltered search if filtered search fell below threshold
                best_unfiltered, unfiltered_score = self._compute_best_match(query, self.kb_entries)
                if unfiltered_score > filtered_score:
                    return best_unfiltered, unfiltered_score, False
                return best_filtered, filtered_score, True

        # 2. Unfiltered Search (Ambiguous or Low Classification Confidence)
        best_unfiltered, unfiltered_score = self._compute_best_match(query, self.kb_entries)
        return best_unfiltered, unfiltered_score, False

def retrieve_knowledge(
    query: str,
    predicted_category: str,
    classification_confidence: float,
    threshold: float = DEFAULT_THRESHOLD,
    kb_path: str = "knowledge_base.json"
) -> Tuple[Dict[str, Any], float, bool]:
    """Helper function to perform retrieval with default retriever."""
    retriever = TaskFlowRetriever(kb_path=kb_path, threshold=threshold)
    return retriever.retrieve(query, predicted_category, classification_confidence)
