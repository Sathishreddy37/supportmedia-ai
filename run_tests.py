import json
import os
import sys

# Ensure UTF-8 output encoding for Windows command line compatibility
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from tabulate import tabulate
from pipeline import process_support_request

def run_all_tests(test_file: str = "test_questions.json", kb_file: str = "knowledge_base.json") -> bool:
    """
    Executes all labeled test cases against the pipeline and prints detailed summary table.
    Returns True if all tests pass, False otherwise.
    """
    if not os.path.exists(test_file):
        print(f"Error: Test file '{test_file}' not found.")
        return False

    with open(test_file, "r", encoding="utf-8") as f:
        tests = json.load(f)

    results_table = []
    passed_count = 0
    total_tests = len(tests)

    print("\n" + "=" * 90)
    print("  SUPPORTMATE AI - AUTOMATED PRE-DEMO TEST SUITE")
    print("=" * 90 + "\n")

    all_passed = True

    for test in tests:
        t_id = test["id"]
        question = test["question"]
        expected_cat = test["expected_category"]
        expected_outcome = test["expected_outcome"]

        # Run pipeline
        res = process_support_request(question, kb_path=kb_file)

        actual_cat = res["category"]
        actual_outcome = res["status"]
        ret_conf = res["retrieval_confidence"]
        cls_conf = res["classification_confidence"]

        # Evaluate correctness
        actual_kb_id = res.get("source_id")
        expected_kb_id = test.get("expected_kb_id")

        outcome_match = (actual_outcome == expected_outcome)
        category_match = (expected_cat == "AMBIGUOUS" or actual_cat == expected_cat)
        kb_match = (
            expected_outcome == "escalated" or 
            expected_kb_id is None or 
            actual_kb_id == expected_kb_id
        )

        test_passed = outcome_match and category_match and kb_match

        if test_passed:
            passed_count += 1
            status_str = "[PASS]"
        else:
            all_passed = False
            status_str = "[FAIL]"

        # Truncate question for clean table display
        short_q = question if len(question) <= 35 else question[:32] + "..."

        results_table.append([
            t_id,
            short_q,
            f"{expected_cat} / {expected_outcome}",
            f"{actual_cat} ({cls_conf:.2f}) / {actual_outcome} ({ret_conf:.2f})",
            status_str
        ])

    headers = ["ID", "Question", "Expected (Cat / Outcome)", "Actual (Cat / Outcome)", "Status"]
    print(tabulate(results_table, headers=headers, tablefmt="grid"))

    print("\n" + "-" * 90)
    print(f"SUMMARY: {passed_count}/{total_tests} Tests Passed ({(passed_count/total_tests)*100:.1f}%)")
    print("-" * 90 + "\n")

    return all_passed

if __name__ == "__main__":
    success = run_all_tests()
    if not success:
        sys.exit(1)
    sys.exit(0)
