import unittest
import os
from pipeline import process_support_request
from llm import generate_grounded_answer

class TestSupportMateAIAgent(unittest.TestCase):
    """
    Test suite for SupportMate AI Agent integration (§26 Spec).
    Verifies grounding, RAG enforcement, escalation, fallback, and KB ID visibility.
    """

    def test_01_agent_receives_kb_context_and_answers(self):
        """1 & 2 & 8: Verifies agent produces answer grounded in retrieved KB and maintains KB ID visibility."""
        res = process_support_request("How do I login?")
        self.assertEqual(res["status"], "answered")
        self.assertEqual(res["category"], "ACCOUNT_ACCESS")
        self.assertEqual(res["source_id"], "KB001")
        self.assertIsNotNone(res["answer"])
        self.assertIn("TaskFlow", res["answer"])

    def test_02_agent_does_not_bypass_retrieval(self):
        """3 & 4 & 5: Verifies out-of-scope query is escalated, not answered by agent general knowledge."""
        res = process_support_request("Can TaskFlow repair my laptop?")
        self.assertEqual(res["status"], "escalated")
        self.assertIsNone(res["answer"])
        self.assertTrue(len(res["escalation_reason"]) > 0)

    def test_03_ambiguous_question_escalates(self):
        """6: Verifies ambiguous query is safely escalated."""
        res = process_support_request("I have a problem.")
        self.assertEqual(res["status"], "escalated")
        self.assertEqual(res["category"], "AMBIGUOUS")

    def test_04_local_fallback_when_api_missing(self):
        """7: Verifies local fallback prefix 'Based on the TaskFlow knowledge base:' when API key is unconfigured."""
        mock_kb = {
            "id": "KB001",
            "category": "ACCOUNT_ACCESS",
            "topic": "LOGIN",
            "question": "How do I log in?",
            "problem": "Customer does not know how to log in.",
            "answer": "Open the TaskFlow login page and enter your credentials."
        }
        # Temporarily unset API keys to test local fallback
        orig_openai = os.environ.get("OPENAI_API_KEY")
        orig_groq = os.environ.get("GROQ_API_KEY")
        
        try:
            os.environ.pop("OPENAI_API_KEY", None)
            os.environ.pop("GROQ_API_KEY", None)
            
            ans, mode = generate_grounded_answer("How do I login?", mock_kb)
            self.assertEqual(mode, "LOCAL")
            self.assertTrue(ans.startswith("Based on the TaskFlow knowledge base:"))
        finally:
            if orig_openai:
                os.environ["OPENAI_API_KEY"] = orig_openai
            if orig_groq:
                os.environ["GROQ_API_KEY"] = orig_groq

    def test_05_confusion_query_exact_kb_retrieval(self):
        """10: Verifies confusion test case resolves exact password reset KB."""
        res = process_support_request("I cannot log in because I forgot my password.")
        self.assertEqual(res["status"], "answered")
        self.assertEqual(res["source_id"], "KB002")

if __name__ == "__main__":
    unittest.main()
