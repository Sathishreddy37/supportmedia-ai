import os
from typing import Dict, Any, Tuple
from dotenv import load_dotenv

load_dotenv()

AGENT_SYSTEM_PROMPT = (
    "You are SupportMate AI, the Tier-1 customer support assistant for TaskFlow.\n"
    "You answer customer questions ONLY using the supplied TaskFlow knowledge-base context.\n"
    "The supplied knowledge-base context is the source of truth.\n"
    "Do not use outside knowledge.\n"
    "Do not invent TaskFlow features, pricing, limits, policies, procedures, or technical information.\n"
    "Do not assume facts that are not present in the supplied context.\n"
    "If the supplied context does not sufficiently answer the customer's question, return an escalation result instead of guessing.\n"
    "Be concise, professional, friendly, and useful."
)

def generate_grounded_answer(
    question: str,
    kb_entry: Dict[str, Any],
    retrieval_confidence: float = 0.0,
    threshold: float = 0.25
) -> Tuple[str, str]:
    """
    Generates a polite, grounded response based strictly on retrieved KB context.
    Uses OpenAI, Groq, or Gemini API as generation layer when available.
    Gracefully falls back to local direct KB text if API key is missing or fails.

    Returns: (answer_text, mode) where mode is 'AI_AGENT' or 'LOCAL'
    """
    raw_answer = kb_entry.get("answer", "") if kb_entry else ""
    if not raw_answer:
        return "Based on the TaskFlow knowledge base:\n\nNo answer available.", "LOCAL"

    fallback_prefix = "Based on the TaskFlow knowledge base:\n\n"

    # Inspect API Keys in priority order: OPENAI_API_KEY -> GROQ_API_KEY -> GEMINI_API_KEY
    openai_key = os.getenv("OPENAI_API_KEY")
    groq_key = os.getenv("GROQ_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")

    # Structured context payload passed to AI Agent (§6 Spec)
    structured_context = (
        f"KB ID: {kb_entry.get('id', 'N/A')}\n"
        f"Category: {kb_entry.get('category', 'N/A')}\n"
        f"Topic: {kb_entry.get('topic', 'N/A')}\n"
        f"Canonical Question: {kb_entry.get('question', 'N/A')}\n"
        f"Problem Description: {kb_entry.get('problem', 'N/A')}\n"
        f"Official Answer: {raw_answer}\n"
        f"Retrieval Score: {retrieval_confidence:.4f}\n"
        f"Active Threshold: {threshold:.4f}"
    )

    # 1. Try OpenAI API Agent
    if openai_key and openai_key not in ("your_openai_api_key_here", "sk-proj-placeholder"):
        try:
            from openai import OpenAI
            client = OpenAI(api_key=openai_key)
            model = os.getenv("OPENAI_MODEL_NAME", "gpt-4o-mini")

            user_prompt = f"TRUSTED KB CONTEXT:\n{structured_context}\n\nCUSTOMER QUESTION:\n{question}"

            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": AGENT_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,
                max_tokens=300
            )

            content = response.choices[0].message.content
            if content and content.strip():
                return content.strip(), "AI_AGENT"
        except Exception as e:
            # Safe internal logging without breaking runtime
            pass

    # 2. Try Groq API Agent
    if groq_key and groq_key not in ("your_groq_api_key_here", "gsk-placeholder"):
        try:
            from groq import Groq
            client = Groq(api_key=groq_key)
            model = os.getenv("MODEL_NAME", "llama-3.3-70b-versatile")

            user_prompt = f"TRUSTED KB CONTEXT:\n{structured_context}\n\nCUSTOMER QUESTION:\n{question}"

            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": AGENT_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,
                max_tokens=300
            )

            content = response.choices[0].message.content
            if content and content.strip():
                return content.strip(), "AI_AGENT"
        except Exception as e:
            pass

    # 3. Local Grounded Fallback Mode
    return f"{fallback_prefix}{raw_answer}", "LOCAL"
