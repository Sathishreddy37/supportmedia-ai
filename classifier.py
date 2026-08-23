import json
import os
import re
from typing import Dict, Any
from dotenv import load_dotenv

load_dotenv()

# Predefined categories
VALID_CATEGORIES = {"BILLING", "TECHNICAL", "ACCOUNT_ACCESS", "AMBIGUOUS"}

KEYWORD_MAP = {
    "BILLING": [
        "cost", "price", "pro plan", "pro", "billing", "invoice", "invoices", "receipt", "receipts",
        "refund", "refunds", "upgrade", "downgrade", "subscription", "subscriptions", "charge", "charged",
        "payment", "payments", "credit card", "pay", "plan", "plans"
    ],
    "TECHNICAL": [
        "file", "files", "upload", "uploads", "size", "limit", "mb", "gb", "browser", "browsers",
        "chrome", "firefox", "safari", "edge", "screen", "stuck", "loading", "load", "preview",
        "api", "rate limit", "system", "requirements", "ram", "cpu", "error", "format", "formats", "pdf",
        "slow", "slowly", "performance", "mobile", "phone", "smartphone", "smartphones", "computer"
    ],
    "ACCOUNT_ACCESS": [
        "password", "passwords", "reset", "forgot", "link", "expires", "2fa", "authentication",
        "locked", "unlock", "email", "change email", "account", "accounts", "login", "log in", "loggin", "loging", "log-in", "signin", "sign in",
        "recover", "recovery", "remember"
    ]
}

TECH_ACTION_KEYWORDS = {"upload", "uploads", "loading", "load", "stuck", "slow", "error", "performance"}

def fallback_keyword_classifier(question: str) -> Dict[str, Any]:
    """
    Local heuristic classifier used when LLM API is unavailable or unconfigured.
    Returns standard category + confidence dict.
    """
    text = question.lower()
    scores = {"BILLING": 0, "TECHNICAL": 0, "ACCOUNT_ACCESS": 0}
    
    for category, keywords in KEYWORD_MAP.items():
        for kw in keywords:
            if re.search(r'\b' + re.escape(kw) + r'\b', text):
                # Weight technical action verbs higher to correctly resolve confusion queries (e.g., upload invoice -> TECHNICAL)
                weight = 3 if category == "TECHNICAL" and kw in TECH_ACTION_KEYWORDS else 1
                scores[category] += weight
                
    max_score = max(scores.values())
    total_score = sum(scores.values())
    
    if max_score == 0:
        return {
            "category": "AMBIGUOUS",
            "confidence": 0.20,
            "reasoning": "No relevant domain keywords detected (local fallback)."
        }
    
    # Check if top score is distinct
    best_cat = max(scores, key=scores.get)
    confidence = min(0.95, 0.50 + (max_score / max(1, total_score)) * 0.45)
    
    # If tie or weak match
    if list(scores.values()).count(max_score) > 1 and max_score == 1:
        return {
            "category": "AMBIGUOUS",
            "confidence": 0.40,
            "reasoning": "Keyword overlap across multiple categories (local fallback)."
        }
        
    return {
        "category": best_cat,
        "confidence": round(confidence, 2),
        "reasoning": f"Matched domain keywords for {best_cat} (local fallback)."
    }

def classify_intent(question: str) -> Dict[str, Any]:
    """
    Classifies customer request into BILLING, TECHNICAL, ACCOUNT_ACCESS, or AMBIGUOUS.
    Forces JSON output from Groq LLM; falls back cleanly to local heuristics if API unavailable.
    """
    if not question or not question.strip():
        return {
            "category": "AMBIGUOUS",
            "confidence": 0.0,
            "reasoning": "Empty input provided."
        }

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "your_groq_api_key_here":
        return fallback_keyword_classifier(question)

    try:
        from groq import Groq
        client = Groq(api_key=api_key)
        model = os.getenv("MODEL_NAME", "llama-3.3-70b-versatile")
        
        system_prompt = (
            "You are a Tier-1 customer support intent classifier for TaskFlow (a SaaS project management app).\n"
            "Classify the user's inquiry into EXACTLY ONE of these categories:\n"
            "- BILLING (pricing, plan upgrades/downgrades, refunds, invoices, billing dates)\n"
            "- TECHNICAL (file uploads, web browsers, app loading errors, system specs, API rate limits)\n"
            "- ACCOUNT_ACCESS (password reset, 2FA, locked account, email change, login, account recovery)\n"
            "- AMBIGUOUS (nonsensical, vague, general greetings, or completely unrelated out-of-scope questions like weather, food, general knowledge)\n\n"
            "Return strictly a JSON object with this format:\n"
            '{"category": "ACCOUNT_ACCESS", "confidence": 0.95, "reasoning": "User asks for password reset instructions"}\n'
            "If confidence is less than 0.50 or question is out-of-scope/vague, set category to 'AMBIGUOUS'."
        )

        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Inquiry: {question}"}
            ],
            temperature=0.0,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content
        data = json.loads(content)

        category = str(data.get("category", "AMBIGUOUS")).upper()
        confidence = float(data.get("confidence", 0.0))
        reasoning = str(data.get("reasoning", ""))

        if category not in VALID_CATEGORIES or confidence < 0.5:
            category = "AMBIGUOUS"

        return {
            "category": category,
            "confidence": round(confidence, 2),
            "reasoning": reasoning
        }

    except Exception:
        # Fallback cleanly on network errors, rate limits, invalid API keys, etc.
        return fallback_keyword_classifier(question)
