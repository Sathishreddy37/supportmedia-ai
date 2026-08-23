import streamlit as st
import json
import os
import sys
from dotenv import load_dotenv

from pipeline import process_support_request
from retriever import DEFAULT_THRESHOLD
from run_tests import run_all_tests

load_dotenv()

# Page Configuration
st.set_page_config(
    page_title="TaskFlow — Work Smarter. Flow Better.",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom High-Contrast Executive Dark Theme CSS
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Base App Canvas */
.stApp {
    background-color: #0f172a;
    color: #f8fafc;
}

/* Sidebar styling */
section[data-testid="stSidebar"] {
    background-color: #0b0f19 !important;
    border-right: 1px solid rgba(255, 255, 255, 0.08);
}

section[data-testid="stSidebar"] * {
    color: #f8fafc !important;
}

/* Top Tab Bar Navigation */
button[data-baseweb="tab"] {
    background-color: transparent !important;
    color: #cbd5e1 !important;
    font-size: 1rem !important;
    font-weight: 600 !important;
    padding: 12px 20px !important;
    border-radius: 8px 8px 0 0 !important;
}

button[data-baseweb="tab"]:hover {
    color: #ffffff !important;
    background-color: rgba(255, 255, 255, 0.05) !important;
}

button[data-baseweb="tab"][aria-selected="true"] {
    color: #60a5fa !important;
    border-bottom: 3px solid #3b82f6 !important;
    background-color: rgba(59, 130, 246, 0.1) !important;
}

/* Text Inputs & Textareas */
textarea, input[type="text"] {
    background-color: #1e293b !important;
    color: #f8fafc !important;
    border: 1px solid #334155 !important;
    border-radius: 8px !important;
}

textarea:focus, input[type="text"]:focus {
    border-color: #3b82f6 !important;
    box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.2) !important;
}

/* Hero Header Banner */
.taskflow-header {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 60%, #1e1b4b 100%);
    padding: 36px 40px;
    border-radius: 16px;
    border: 1px solid rgba(255, 255, 255, 0.1);
    color: #ffffff;
    margin-bottom: 28px;
    box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.4);
}

.hero-title {
    font-size: 2.75rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    background: linear-gradient(90deg, #ffffff 0%, #e2e8f0 50%, #38bdf8 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 12px;
}

.hero-subtitle {
    font-size: 1.15rem;
    color: #cbd5e1;
    max-width: 780px;
    line-height: 1.65;
    margin-bottom: 20px;
}

/* SaaS Cards */
.saas-card {
    background: #1e293b;
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 12px;
    padding: 24px;
    margin-bottom: 16px;
    color: #f8fafc;
    box-shadow: 0 4px 10px rgba(0, 0, 0, 0.2);
    transition: all 0.2s ease-in-out;
}

.saas-card:hover {
    border-color: #3b82f6;
    transform: translateY(-2px);
    box-shadow: 0 10px 20px rgba(0, 0, 0, 0.3);
}

.card-icon {
    font-size: 1.75rem;
    margin-bottom: 12px;
}

.card-title {
    font-size: 1.2rem;
    font-weight: 700;
    color: #ffffff;
    margin-bottom: 8px;
}

.card-desc {
    font-size: 0.95rem;
    color: #cbd5e1;
    line-height: 1.55;
}

/* Metrics Box */
.metric-box {
    background: #1e293b;
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 10px;
    padding: 14px;
    text-align: center;
    box-shadow: 0 2px 5px rgba(0,0,0,0.2);
}

.metric-label {
    font-size: 0.75rem;
    font-weight: 700;
    text-transform: uppercase;
    color: #94a3b8;
    letter-spacing: 0.5px;
}

.metric-val {
    font-size: 1.15rem;
    font-weight: 800;
    color: #ffffff;
    margin-top: 4px;
}

/* Badges */
.badge {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 0.8rem;
    font-weight: 700;
    letter-spacing: 0.5px;
    text-transform: uppercase;
}

.badge-billing { background: rgba(16, 185, 129, 0.2); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.4); }
.badge-technical { background: rgba(59, 130, 246, 0.2); color: #60a5fa; border: 1px solid rgba(59, 130, 246, 0.4); }
.badge-account { background: rgba(245, 158, 11, 0.2); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.4); }
.badge-ambiguous { background: rgba(239, 68, 68, 0.2); color: #f87171; border: 1px solid rgba(239, 68, 68, 0.4); }

/* Response Box */
.answer-box {
    background: rgba(16, 185, 129, 0.12);
    border: 1px solid rgba(16, 185, 129, 0.3);
    border-left: 5px solid #10b981;
    border-radius: 10px;
    padding: 20px;
    margin-top: 16px;
    color: #f8fafc;
}

.escalation-box {
    background: rgba(239, 68, 68, 0.12);
    border: 1px solid rgba(239, 68, 68, 0.3);
    border-left: 5px solid #ef4444;
    border-radius: 10px;
    padding: 20px;
    margin-top: 16px;
    color: #f8fafc;
}

.source-tag {
    display: inline-block;
    font-size: 0.82rem;
    font-weight: 600;
    color: #cbd5e1;
    background: rgba(255, 255, 255, 0.08);
    padding: 4px 10px;
    border-radius: 6px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    margin-right: 8px;
    margin-top: 8px;
}

/* Footer */
.footer-container {
    background: #0b0f19;
    color: #94a3b8;
    padding: 32px 40px;
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.08);
    margin-top: 40px;
    font-size: 0.9rem;
}
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# Session State Initializers
if "sample_q" not in st.session_state:
    st.session_state.sample_q = ""
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

def load_sample(question: str):
    st.session_state.sample_q = question

# Check API key mode
api_key = os.getenv("GROQ_API_KEY") or os.getenv("GEMINI_API_KEY")
is_llm_active = bool(api_key and api_key not in ("your_groq_api_key_here", "your_gemini_api_key_here"))

# Sidebar Configuration
with st.sidebar:
    st.image("https://img.icons8.com/?size=100&id=102715&format=png", width=50)
    st.title("TaskFlow SaaS")
    st.caption("Productivity & Support Platform")
    st.divider()

    st.subheader("⚙️ Support Engine Settings")
    threshold = st.slider(
        "Retrieval Similarity Threshold",
        min_value=0.10,
        max_value=0.90,
        value=DEFAULT_THRESHOLD,
        step=0.05,
        help="Minimum similarity score required to answer directly. Lower scores escalate to human support."
    )
    st.caption(f"Active Threshold: **{threshold:.2f}**")

    if is_llm_active:
        st.success("🟢 Mode: AI Generated (Grounded)", icon="✅")
    else:
        st.info("💡 Mode: Local Grounded Fallback", icon="ℹ️")

    st.divider()
    st.subheader("💡 Demo Quick Loaders (§28 Spec)")
    st.button("1. Reset password? (Account)", on_click=load_sample, args=("How do I reset my password?",), use_container_width=True)
    st.button("2. Browsers supported? (Tech)", on_click=load_sample, args=("What browsers does TaskFlow support?",), use_container_width=True)
    st.button("3. Pro Plan Cost? (Billing)", on_click=load_sample, args=("How much is TaskFlow Pro?",), use_container_width=True)
    st.button("4. Laptop motherboard? (Out of Scope)", on_click=load_sample, args=("Can TaskFlow repair my laptop motherboard?",), use_container_width=True)

    st.divider()
    st.subheader("🧪 Quality Assurance")
    if st.button("Run Automated 37-Test Suite", type="primary", use_container_width=True):
        with st.spinner("Executing run_tests.py test matrix..."):
            success = run_all_tests()
            if success:
                st.sidebar.success("37/37 Test Matrix Passed! 🎯")
            else:
                st.sidebar.error("Test Failures Detected ❌")

# Top Navigation Tabs
nav_tab1, nav_tab2, nav_tab3, nav_tab4, nav_tab5 = st.tabs([
    "🏠 Product Home",
    "⚡ SupportMate AI",
    "💳 Pricing & Plans",
    "📚 Knowledge Base FAQs",
    "🧪 Test Matrix Audit"
])

# ----------------------------------------------------
# TAB 1: PRODUCT LANDING PAGE
# ----------------------------------------------------
with nav_tab1:
    st.markdown(
        """
        <div class='taskflow-header'>
            <div class='hero-title'>Work Smarter. Flow Better.</div>
            <div class='hero-subtitle'>
                TaskFlow helps teams organize work, collaborate efficiently, manage project files, and stay productive from one unified workspace — powered by autonomous Tier-1 AI Customer Support.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    col_hero_a, col_hero_b = st.columns([3, 2])
    with col_hero_a:
        st.subheader("⚡ Integrated Product Capabilities")
        st.markdown(
            "TaskFlow combines intuitive task management, secure file storage, and instant customer support so your teams never slow down."
        )
    with col_hero_b:
        st.markdown(
            """
            <div class='saas-card' style='border-left: 4px solid #3b82f6;'>
                <div style='font-size: 0.85rem; font-weight:700; color:#60a5fa; text-transform:uppercase;'>Workspace Dashboard Mock</div>
                <div style='font-size: 1.15rem; font-weight:700; color:#ffffff; margin-top:6px;'>Team Productivity Hub</div>
                <div style='font-size: 0.9rem; color:#cbd5e1; margin-top:6px;'>Active Projects: 12 • File Upload Limit: 100 MB • Support Status: Online ⚡</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.divider()
    st.subheader("🚀 Core Platform Features")
    
    f_col1, f_col2, f_col3 = st.columns(3)
    with f_col1:
        st.markdown(
            """
            <div class='saas-card'>
                <div class='card-icon'>📋</div>
                <div class='card-title'>Task Management</div>
                <div class='card-desc'>Organize, assign, and track team tasks with custom project workflows and clear deadlines.</div>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.markdown(
            """
            <div class='saas-card'>
                <div class='card-icon'>📁</div>
                <div class='card-title'>File Management</div>
                <div class='card-desc'>Upload project attachments up to 100 MB in PDF, DOCX, XLSX, CSV, PNG, and JPG formats.</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with f_col2:
        st.markdown(
            """
            <div class='saas-card'>
                <div class='card-icon'>🤝</div>
                <div class='card-title'>Team Collaboration</div>
                <div class='card-desc'>Keep cross-functional teams aligned with real-time updates, comments, and project notifications.</div>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.markdown(
            """
            <div class='saas-card'>
                <div class='card-icon'>🔐</div>
                <div class='card-title'>Secure Account Access</div>
                <div class='card-desc'>Enterprise-grade security with Two-Factor Authentication (2FA) and 15-minute lockout protection.</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with f_col3:
        st.markdown(
            """
            <div class='saas-card'>
                <div class='card-icon'>🌐</div>
                <div class='card-title'>Cross-Browser & Mobile</div>
                <div class='card-desc'>Access TaskFlow seamlessly on Chrome, Firefox, Edge, Safari, and mobile web browsers.</div>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.markdown(
            """
            <div class='saas-card' style='border-color:#3b82f6; background: rgba(59, 130, 246, 0.1);'>
                <div class='card-icon'>⚡</div>
                <div class='card-title' style='color:#60a5fa;'>SupportMate AI Integration</div>
                <div class='card-desc' style='color:#cbd5e1;'>Tier-1 autonomous support assistant grounded strictly in TaskFlow's official FAQs.</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.divider()
    st.markdown(
        """
        <div class='saas-card' style='background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%); border-color: #38bdf8;'>
            <h3 style='color: #ffffff; margin-bottom: 8px;'>Meet SupportMate AI</h3>
            <p style='color: #cbd5e1; font-size: 1.05rem;'>
                Your intelligent TaskFlow support employee. SupportMate AI classifies customer inquiries, retrieves grounded answers from the knowledge base, and escalates out-of-scope requests to human support without hallucinating.
            </p>
            <div style='font-family: monospace; background: rgba(0,0,0,0.4); padding: 14px 18px; border-radius: 8px; font-size: 0.9rem; color: #38bdf8; border: 1px solid rgba(56, 189, 248, 0.3);'>
                Customer Inquiry ➔ Intent Classifier ➔ Category-Filtered RAG ➔ Relevance Check (Threshold: 0.25) ➔ Grounded Answer / Human Escalation
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

# ----------------------------------------------------
# TAB 2: SUPPORTMATE AI CHAT INTERFACE
# ----------------------------------------------------
with nav_tab2:
    st.subheader("⚡ SupportMate AI Assistant")
    st.caption("TaskFlow's Autonomous Tier-1 Customer Support Employee")

    # Q&A Input Form
    default_in = st.session_state.sample_q if st.session_state.sample_q else ""
    user_query = st.text_area(
        "Ask a TaskFlow customer support question:",
        value=default_in,
        placeholder="e.g., How do I reset my password? or What browsers does TaskFlow support?",
        height=95
    )

    if st.session_state.sample_q:
        st.session_state.sample_q = ""

    col_btn_submit, col_btn_clear = st.columns([1, 4])
    with col_btn_submit:
        submitted = st.button("Send Inquiry", type="primary", use_container_width=True)
    with col_btn_clear:
        if st.button("Clear Conversation", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()

    if submitted or user_query.strip():
        if not user_query or not user_query.strip():
            st.warning("⚠️ Please enter a question.")
        else:
            with st.spinner("Processing request through intent classification & RAG retrieval..."):
                response = process_support_request(user_query, threshold=threshold)
                st.session_state.chat_history.append((user_query, response))

    # Render Active Response / Conversation History
    if st.session_state.chat_history:
        st.divider()
        for q_text, resp in reversed(st.session_state.chat_history[-5:]):
            st.markdown(f"**👤 Customer Inquiry:** {q_text}")
            
            cat = resp["category"]
            cls_conf = resp["classification_confidence"]
            ret_conf = resp["retrieval_confidence"]
            active_thresh = resp.get("active_threshold", threshold)
            status = resp["status"]

            # Display 5 Analysis & Retrieval Metrics (§9 & §10 Spec)
            m_col1, m_col2, m_col3, m_col4, m_col5 = st.columns(5)
            with m_col1:
                st.markdown(f"<div class='metric-box'><div class='metric-label'>Category</div><div class='metric-val'>{cat}</div></div>", unsafe_allow_html=True)
            with m_col2:
                st.markdown(f"<div class='metric-box'><div class='metric-label'>Classification Conf.</div><div class='metric-val'>{cls_conf * 100:.0f}%</div></div>", unsafe_allow_html=True)
            with m_col3:
                ret_str = f"{ret_conf:.4f}" if (cat != "AMBIGUOUS" or ret_conf > 0) else "N/A"
                st.markdown(f"<div class='metric-box'><div class='metric-label'>Retrieval Similarity</div><div class='metric-val'>{ret_str}</div></div>", unsafe_allow_html=True)
            with m_col4:
                st.markdown(f"<div class='metric-box'><div class='metric-label'>Active Threshold</div><div class='metric-val'>{active_thresh:.4f}</div></div>", unsafe_allow_html=True)
            with m_col5:
                status_html = "<span style='color:#34d399; font-weight:800;'>ANSWERED</span>" if status == "answered" else "<span style='color:#f87171; font-weight:800;'>ESCALATED</span>"
                st.markdown(f"<div class='metric-box'><div class='metric-label'>Status</div><div class='metric-val'>{status_html}</div></div>", unsafe_allow_html=True)

            # Display Grounded Answer or Escalation Box
            if status == "answered":
                mode_text = "Mode: AI Generated — Grounded in TaskFlow KB" if is_llm_active else "Mode: Local Grounded Fallback"
                st.caption(mode_text)
                st.markdown(
                    f"""
                    <div class='answer-box'>
                        <div style='font-size: 1.05rem; color: #f8fafc; font-weight:500;'>{resp['answer']}</div>
                        <div style='margin-top: 12px;'>
                            <span class='source-tag'>📚 Source: {resp['source']}</span>
                            <span class='source-tag'>🎯 RAG Similarity: {ret_conf:.4f}</span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    f"""
                    <div class='escalation-box'>
                        <h4 style='color: #f87171; margin-top:0;'>🚨 Human Support Required</h4>
                        <p style='color: #f8fafc; font-size: 1rem; margin-bottom: 6px;'><strong>Reason:</strong> {resp['escalation_reason']}</p>
                        <p style='font-size: 0.85rem; color: #cbd5e1; margin-bottom: 0;'>The assistant intentionally did not generate an answer to prevent hallucination.</p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with st.expander("📄 View API Response Contract Payload (JSON)"):
                st.json(resp)
            st.divider()

# ----------------------------------------------------
# TAB 3: PRICING PAGE
# ----------------------------------------------------
with nav_tab3:
    st.subheader("💳 TaskFlow Pricing & Subscription Plans")
    st.caption("Transparent pricing aligned with official TaskFlow knowledge base facts (KB007 & KB008)")

    p_col1, p_col2, p_col3 = st.columns(3)
    with p_col1:
        st.markdown(
            """
            <div class='saas-card'>
                <div style='font-size: 1.25rem; font-weight:700; color:#ffffff;'>Free Plan</div>
                <div style='font-size: 2.25rem; font-weight:800; color:#ffffff; margin: 12px 0;'>$0 <span style='font-size:0.9rem; font-weight:400; color:#cbd5e1;'>/ mo</span></div>
                <div style='font-size: 0.9rem; color:#cbd5e1; margin-bottom: 16px;'>For basic individual task management.</div>
                <ul style='font-size: 0.9rem; color:#f8fafc; padding-left: 20px; line-height: 1.8;'>
                    <li>Basic task tracking</li>
                    <li>100 MB file upload limit</li>
                    <li>Standard browser support</li>
                    <li>Community support</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True
        )

    with p_col2:
        st.markdown(
            """
            <div class='saas-card' style='border-color:#3b82f6; background: rgba(59, 130, 246, 0.15);'>
                <div style='font-size: 0.8rem; font-weight:700; color:#60a5fa; text-transform:uppercase;'>Most Popular</div>
                <div style='font-size: 1.25rem; font-weight:700; color:#ffffff;'>Pro Plan (KB008)</div>
                <div style='font-size: 2.25rem; font-weight:800; color:#ffffff; margin: 12px 0;'>$19 <span style='font-size:0.9rem; font-weight:400; color:#cbd5e1;'>/ user / mo</span></div>
                <div style='font-size: 0.9rem; color:#cbd5e1; margin-bottom: 16px;'>For growing teams needing higher capacity.</div>
                <ul style='font-size: 0.9rem; color:#f8fafc; padding-left: 20px; line-height: 1.8;'>
                    <li>Full project management</li>
                    <li>100 MB file upload limit</li>
                    <li>Two-Factor Authentication (2FA)</li>
                    <li>SupportMate AI Tier-1 Support</li>
                    <li>Monthly billing cycle</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True
        )

    with p_col3:
        st.markdown(
            """
            <div class='saas-card'>
                <div style='font-size: 1.25rem; font-weight:700; color:#ffffff;'>Business Plan</div>
                <div style='font-size: 2.25rem; font-weight:800; color:#ffffff; margin: 12px 0;'>Custom</div>
                <div style='font-size: 0.9rem; color:#cbd5e1; margin-bottom: 16px;'>For larger organizations requiring priority support.</div>
                <ul style='font-size: 0.9rem; color:#f8fafc; padding-left: 20px; line-height: 1.8;'>
                    <li>Custom seat allocations</li>
                    <li>Dedicated account recovery</li>
                    <li>Downloadable PDF invoices</li>
                    <li>Priority human escalation</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True
        )

# ----------------------------------------------------
# TAB 4: KNOWLEDGE BASE FAQS
# ----------------------------------------------------
with nav_tab4:
    st.subheader("📚 TaskFlow Knowledge Base Index")
    st.caption("Official FAQs across Account Access, Billing, and Technical support domains (KB001 – KB022)")

    if os.path.exists("knowledge_base.json"):
        with open("knowledge_base.json", "r", encoding="utf-8") as f:
            kb_data = json.load(f)

        acc_entries = [e for e in kb_data if e["category"] == "ACCOUNT_ACCESS"]
        bill_entries = [e for e in kb_data if e["category"] == "BILLING"]
        tech_entries = [e for e in kb_data if e["category"] == "TECHNICAL"]

        st.markdown("### 🔐 Account Access FAQs")
        for e in acc_entries:
            with st.expander(f"{e['id']} — {e['question']} ({e.get('topic', '')})"):
                st.markdown(f"**Problem:** {e.get('problem')}")
                st.markdown(f"**Official Solution:** {e['answer']}")
                st.markdown(f"**Aliases:** {', '.join(e.get('aliases', []))}")

        st.markdown("### 💳 Billing FAQs")
        for e in bill_entries:
            with st.expander(f"{e['id']} — {e['question']} ({e.get('topic', '')})"):
                st.markdown(f"**Problem:** {e.get('problem')}")
                st.markdown(f"**Official Solution:** {e['answer']}")
                st.markdown(f"**Aliases:** {', '.join(e.get('aliases', []))}")

        st.markdown("### ⚙️ Technical FAQs")
        for e in tech_entries:
            with st.expander(f"{e['id']} — {e['question']} ({e.get('topic', '')})"):
                st.markdown(f"**Problem:** {e.get('problem')}")
                st.markdown(f"**Official Solution:** {e['answer']}")
                st.markdown(f"**Aliases:** {', '.join(e.get('aliases', []))}")

# ----------------------------------------------------
# TAB 5: TEST MATRIX AUDIT
# ----------------------------------------------------
with nav_tab5:
    st.subheader("🧪 Quality Assurance & Test Runner")
    st.caption("Automated execution of test_questions.json against category classification and exact KB ID retrieval")

    if st.button("Run Automated 37-Test Suite Now", type="primary"):
        with st.spinner("Executing run_tests.py test matrix..."):
            success = run_all_tests()
            if success:
                st.success("All 37 Test Scenarios Passed (100% Pass Rate)! 🎯")
            else:
                st.error("Test Failures Detected ❌")

    if os.path.exists("test_questions.json"):
        with open("test_questions.json", "r", encoding="utf-8") as f:
            t_data = json.load(f)
        st.markdown(f"**Configured Test Cases:** {len(t_data)} Questions")
        st.json(t_data[:5])

# Footer Section
st.markdown(
    """
    <div class='footer-container'>
        <div style='font-size:1.1rem; font-weight:700; color:#ffffff; margin-bottom:8px;'>TaskFlow Software Platform</div>
        <div>Work Management • File Storage • SupportMate AI Tier-1 Triage</div>
        <div style='margin-top:12px; font-size:0.8rem; color:#64748b;'>
            Supervity FDE Technical Assessment — Problem 3 Solution • Architecture: Category-Scoped TF-IDF RAG + Dual-Confidence Threshold Escalation Engine
        </div>
    </div>
    """,
    unsafe_allow_html=True
)
