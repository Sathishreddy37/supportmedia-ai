import os
from typing import Dict, Any
from dotenv import load_dotenv

from classifier import classify_intent
from retriever import retrieve_knowledge, DEFAULT_THRESHOLD
from llm import generate_grounded_answer

load_dotenv()

def process_support_request(
    question: str,
    threshold: float = DEFAULT_THRESHOLD,
    kb_path: str = "knowledge_base.json"
) -> Dict[str, Any]:
    """
    Main orchestration pipeline for SupportMate AI Agent.
    
    Architecture Flow:
    Customer Question
    ↓
    SupportMate AI Request Handler
    ↓
    Intent Classifier -> (category, classification_confidence)
    ↓
    Category Filter
    ↓
    RAG Retriever -> (best_kb_entry, retrieval_confidence)
    ↓
    Relevance Score & Threshold Check
    ↓
    PASS -> Grounded SupportMate AI Agent Response (or Local Fallback)
    FAIL -> Human Escalation
    """
    # 1. Input Validation
    if not question or not question.strip():
        return {
            "question": question,
            "category": "AMBIGUOUS",
            "classification_confidence": 0.0,
            "retrieval_confidence": 0.0,
            "active_threshold": threshold,
            "status": "escalated",
            "source": None,
            "source_id": None,
            "source_topic": None,
            "answer": None,
            "escalation_reason": "Please enter a question.",
            "mode": "LOCAL"
        }

    # Truncate inputs longer than 500 characters
    clean_question = question.strip()
    if len(clean_question) > 500:
        clean_question = clean_question[:500]

    # Greeting Handler
    clean_lower = clean_question.lower().strip("!.,? ")
    if clean_lower in {"hello", "hi", "hey", "good morning", "good afternoon", "greetings"}:
        return {
            "question": clean_question,
            "category": "ACCOUNT_ACCESS",
            "classification_confidence": 1.0,
            "retrieval_confidence": 1.0,
            "active_threshold": threshold,
            "status": "answered",
            "source": "SupportMate AI — Greeting",
            "source_id": "WELCOME",
            "source_topic": "GREETING",
            "answer": "Hello! 👋 I am SupportMate AI, TaskFlow's Tier-1 customer support assistant. How can I help you today? You can ask me about account login, password resets, billing plans, or technical upload limits.",
            "escalation_reason": None,
            "mode": "AI_AGENT"
        }

    # 2. Intent Classification
    cls_result = classify_intent(clean_question)
    category = cls_result["category"]
    class_conf = cls_result["confidence"]

    # 3. RAG Retrieval (Filtered search with unfiltered fallback)
    best_kb, ret_conf, searched_filtered = retrieve_knowledge(
        query=clean_question,
        predicted_category=category,
        classification_confidence=class_conf,
        threshold=threshold,
        kb_path=kb_path
    )

    # Source descriptors
    source_label = f"{best_kb.get('id')} — {best_kb.get('question')}" if best_kb and "id" in best_kb else None
    source_id = best_kb.get("id") if best_kb else None
    source_topic = best_kb.get("topic") if best_kb else None

    # 4. Decision Engine (§6 & §8 Spec)
    # Trigger 1: Low classification confidence (< 0.5) -> Ambiguous request escalation
    if class_conf < 0.5:
        return {
            "question": clean_question,
            "category": "AMBIGUOUS",
            "classification_confidence": class_conf,
            "retrieval_confidence": ret_conf,
            "active_threshold": threshold,
            "status": "escalated",
            "source": source_label,
            "source_id": source_id,
            "source_topic": source_topic,
            "answer": None,
            "escalation_reason": "The request is ambiguous and does not contain enough information to determine the appropriate support category.",
            "mode": "LOCAL"
        }

    # Trigger 2: Low retrieval similarity (< threshold) -> No relevant KB content escalation
    if ret_conf < threshold:
        return {
            "question": clean_question,
            "category": category,
            "classification_confidence": class_conf,
            "retrieval_confidence": ret_conf,
            "active_threshold": threshold,
            "status": "escalated",
            "source": source_label,
            "source_id": source_id,
            "source_topic": source_topic,
            "answer": None,
            "escalation_reason": "No sufficiently relevant information was found in the TaskFlow knowledge base. The AI intentionally did not generate an unsupported answer.",
            "mode": "LOCAL"
        }

    # 5. Success Path: Grounded Agent Answer Generation
    answer, mode = generate_grounded_answer(
        question=clean_question,
        kb_entry=best_kb,
        retrieval_confidence=ret_conf,
        threshold=threshold
    )

    return {
        "question": clean_question,
        "category": category,
        "classification_confidence": class_conf,
        "retrieval_confidence": ret_conf,
        "active_threshold": threshold,
        "status": "answered",
        "source": source_label,
        "source_id": source_id,
        "source_topic": source_topic,
        "answer": answer,
        "escalation_reason": None,
        "mode": mode
    }
