# SupportMate AI ⚡
### Supervity Forward Deployed Engineer (FDE) Assessment — Problem 3 Solution

> **Tier-1 Autonomous Customer Support AI Employee for TaskFlow (SaaS Project Management)**  
> Classifies incoming customer inquiries into `BILLING`, `TECHNICAL`, or `ACCOUNT_ACCESS`, retrieves grounded answers from a synthetic knowledge base via category-scoped RAG, and transparently escalates low-confidence or out-of-scope requests with an explicit rationale.

---

## 📋 Problem Statement & Overview

Customer support teams for SaaS applications spend significant time handling routine inquiries. **SupportMate AI** operates as a Tier-1 support employee that:
1. **Classifies Customer Intent**: Automatically categorizes inquiries into `BILLING`, `TECHNICAL`, `ACCOUNT_ACCESS`, or `AMBIGUOUS`.
2. **Retrieves Grounded Knowledge**: Searches TaskFlow's knowledge base (`knowledge_base.json`) using hybrid TF-IDF cosine similarity.
3. **Prevents Hallucinations & Escalates**: Compares similarity against a configurable threshold (`SIMILARITY_THRESHOLD = 0.65`). If similarity or confidence is insufficient, it intentionally refuses to answer and escalates to a human support agent with a visible reason.
4. **Provides Local Grounded Fallback**: Operates 100% offline with zero dependencies on external paid APIs if no API key is set, displaying professional grounded responses (`"Based on the TaskFlow knowledge base:"`).

---

## 🌟 Core Functional Features & Supervity Requirements

- **Strict 3-Category Classification**: Predicts `BILLING`, `TECHNICAL`, or `ACCOUNT_ACCESS` with displayable `Classification Confidence`.
- **Category-Scoped RAG Retrieval**: Limits retrieval search to the classified category, gracefully expanding to full-KB search if classification is uncertain (< 0.50).
- **Dual Confidence Engine**:
  - `Classification Confidence`: Classifier certainty (0.0 – 1.0).
  - `Retrieval Similarity`: TF-IDF cosine similarity of best match (0.0 – 1.0).
- **Configurable Retrieval Threshold**: Configurable threshold (default `0.65`). Answers when `Retrieval Similarity >= Threshold`; escalates when `< Threshold`.
- **Grounded Answer & Source Attribution**: Displays the exact knowledge base source (e.g., `Source: KB013 — How do I reset my password?`).
- **Professional Local Fallback**: When no LLM API key is present, displays `"Mode: Local Grounded Fallback"` and returns exact grounded KB text without broken debug labels.
- **Automated Verification Suite (`run_tests.py`)**: 15 pre-labeled test questions verified automatically with a tabular summary output and non-zero exit code on failure.

---

## 📐 Architecture & Data Flow

```
                     ┌──────────────────────────┐
                     │   Customer Inquiry       │
                     └─────────────┬────────────┘
                                   │
                                   ▼
                     ┌──────────────────────────┐
                     │ Intent Classifier (LLM)  │
                     └─────────────┬────────────┘
                                   │ (Category, Class Conf)
                                   ▼
                     ┌──────────────────────────┐
                     │ Category-Filtered RAG    │
                     │ TF-IDF Cosine Similarity │
                     └─────────────┬────────────┘
                                   │ (Best KB Entry, Retr Sim)
                                   ▼
               ┌─────────────────────────────────────────┐
               │      Decision & Escalation Engine       │
               └───────────────────┬─────────────────────┘
                                   │
        ┌──────────────────────────┴──────────────────────────┐
        │                                                     │
Retrieval Similarity < 0.65                           Retrieval Similarity >= 0.65
 or Class Conf < 0.50                                  & Class Conf >= 0.50
        │                                                     │
        ▼                                                     ▼
 [STATUS: ESCALATED]                                   [STATUS: ANSWERED]
(Reason: No relevant KB entry                         (Grounded LLM response or
  or Ambiguous request)                                Mode: Local Grounded Fallback)
```

---

## 📁 Repository Structure

```
supportmate-ai/
├── app.py                 # Streamlit UI + live metrics display & test runner integration
├── classifier.py          # Intent classifier (LLM + local keyword fallback)
├── retriever.py           # Category-filtered TF-IDF vectorizer & cosine similarity RAG
├── llm.py                 # Grounded response generator + professional local fallback
├── pipeline.py            # Main orchestrator implementing standard Response Contract
├── knowledge_base.json    # 18 synthetic TaskFlow FAQs (Billing, Technical, Account Access)
├── test_questions.json    # 15 labeled test questions covering all Supervity test scenarios
├── run_tests.py           # Automated test suite script (exits non-zero on failure)
├── requirements.txt       # Python dependencies
├── README.md              # Documentation & interview guide
├── .env.example           # Environment variable template
└── .gitignore             # Git ignore file (protects secrets & .env)
```

---

## 🛠️ Quick Start & Setup Guide

### 1. Prerequisites
- Python 3.9 or higher
- Windows PowerShell, macOS, or Linux terminal

### 2. Setup Virtual Environment & Install Dependencies
```bash
# Initialize virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows PowerShell:
.venv\Scripts\activate

# On Linux/macOS:
source .venv/bin/activate

# Install requirements
pip install -r requirements.txt
```

### 3. Environment Configuration (Optional)
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
*(Optionally add `GROQ_API_KEY` or `GEMINI_API_KEY`. If left blank, the application automatically runs in **Mode: Local Grounded Fallback**.)*

### 4. Run Automated Verification Suite
```bash
python run_tests.py
```

### 5. Launch Streamlit Web UI
```bash
streamlit run app.py
```
Open **[http://localhost:8501](http://localhost:8501)** in your browser.

---

## 🧪 Supervity Assessment Test Scenarios (§15 & §28)

Run these representative test cases in the UI or check `run_tests.py` output:

| Demo # | Category | Question | Expected Status | Source / Reason |
| :--- | :--- | :--- | :--- | :--- |
| **Demo 1** | `ACCOUNT_ACCESS` | *"How do I reset my password?"* | `ANSWERED` | `KB013 — How do I reset my password?` |
| **Demo 2** | `TECHNICAL` | *"What browsers does TaskFlow support?"* | `ANSWERED` | `KB008 — Which web browsers are supported?` |
| **Demo 3** | `BILLING` | *"How much does TaskFlow Pro cost?"* | `ANSWERED` | `KB001 — How much does Pro plan cost?` |
| **Demo 4** | `AMBIGUOUS` | *"Can TaskFlow repair my laptop motherboard?"* | `ESCALATED` | *"No sufficiently relevant information was found in the TaskFlow knowledge base."* |
| **Demo 5** | `AMBIGUOUS` | *"Can TaskFlow predict the stock market?"* | `ESCALATED` | *"No sufficiently relevant information was found in the TaskFlow knowledge base."* |
| **Demo 6** | `AMBIGUOUS` | *"I have a problem with my account."* | `ESCALATED` | *"The request is ambiguous and does not contain enough information..."* |

---

## 📄 Response Payload Contract (§9 Supervity Spec)

Every pipeline invocation returns a single structured dictionary payload:

```json
{
  "category": "ACCOUNT_ACCESS",
  "classification_confidence": 0.95,
  "retrieval_confidence": 1.00,
  "active_threshold": 0.65,
  "status": "answered",
  "answer": "On the login page, click 'Forgot Password?', enter your registered email address, and follow the instructions sent to your inbox to set a new password.",
  "source": "KB013 — How do I reset my forgotten password?",
  "source_id": "KB013",
  "escalation_reason": null
}
```

If escalated due to low similarity / out-of-scope:

```json
{
  "category": "AMBIGUOUS",
  "classification_confidence": 0.20,
  "retrieval_confidence": 0.01,
  "active_threshold": 0.65,
  "status": "escalated",
  "answer": null,
  "source": "KB015 — How do I set up 2FA?",
  "source_id": "KB015",
  "escalation_reason": "No sufficiently relevant information was found in the TaskFlow knowledge base. The AI intentionally did not generate an unsupported answer."
}
```

---

## ⚖️ Design Tradeoffs & Interview Discussion Points (§29 & §30)

### 1. TF-IDF + Cosine Similarity vs. Embedding-Based Vector Database (Chroma/FAISS)
- **Tradeoff**: Used a hybrid word/character n-gram TF-IDF retriever rather than a heavy vector database like ChromaDB or FAISS.
- **Rationale**: For a small, structured FAQ knowledge base (15–50 entries), TF-IDF is zero-latency, local, deterministic, and requires no external API keys or heavy binary dependencies. It provides transparent cosine similarity scores that map cleanly to threshold decisions. For production scaling to 100,000+ unstructured documents, an embedding model (e.g. `text-embedding-3-small`) + vector DB is the recommended upgrade path.

### 2. Dual Confidence Scores vs. Single Combined Score
- **Tradeoff**: Maintained separate `Classification Confidence` and `Retrieval Similarity` scores, driving escalation strictly via `Retrieval Similarity`.
- **Rationale**: A model can be 99% confident an inquiry is about billing, but if TaskFlow has no KB entry for that specific billing query, generating an answer causes hallucination. Grounding similarity matters more than classification certainty for safety.

---

## 💡 Assumptions

- TaskFlow is a fictional SaaS project management software. All customer data and knowledge base entries are 100% synthetic.
- Environment variables (`GROQ_API_KEY`, `GEMINI_API_KEY`) are optional; local fallback ensures full offline functionality.
