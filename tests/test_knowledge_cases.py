import json
import os
import re
import unittest
from pathlib import Path

os.environ.setdefault("JWT_SECRET", "t" * 32)
os.environ.setdefault("OPENROUTER_API_KEY", "test")

from scripts.seed_knowledge import _build_chunks, plan_changes  # noqa: E402

KNOWLEDGE = Path(__file__).resolve().parent.parent / "knowledge"
CASES = {
    "bills": "Utility Bill Digitization",
    "emails": "Invoice Email Classification",
    "assistant": "Internal Assistant for Queries and Actions",
}


def _entry(source_id, text):
    return {"source_id": source_id, "section_text": text, "embed_text": text}


class PlanChangesTests(unittest.TestCase):
    def test_new_modified_unchanged_and_stale(self):
        existing = {
            "a/x/one": json.dumps(["same"]),
            "a/x/two": json.dumps(["old"]),
            "a/x/gone": json.dumps(["removed from files"]),
        }
        entries = [_entry("a/x/one", "same"), _entry("a/x/two", "new"), _entry("a/x/three", "t")]
        plan = plan_changes(entries, existing)
        self.assertEqual([e["source_id"] for e in plan["new"]], ["a/x/three"])
        self.assertEqual([e["source_id"] for e in plan["modified"]], ["a/x/two"])
        self.assertEqual([e["source_id"] for e in plan["unchanged"]], ["a/x/one"])
        self.assertEqual(plan["stale"], ["a/x/gone"])


class AutomationCasesContentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = (KNOWLEDGE / "jonathan_knowledge" / "05_projects_ai.md").read_text(encoding="utf-8")
        cls.chunks = {c["slug"]: c["section_text"] for c in _build_chunks(text)}

    def case(self, key):
        matches = [t for slug, t in self.chunks.items() if CASES[key].lower().replace(" ", "_") in slug]
        self.assertEqual(len(matches), 1, f"expected exactly one chunk for {key}")
        return matches[0]

    def test_each_case_has_spanish_and_english_text(self):
        for key in CASES:
            chunk = self.case(key)
            self.assertIn("Caso profesional de Jonathan", chunk)
            self.assertIn("Professional case of Jonathan", chunk)

    def test_bill_metrics_refer_to_fields_not_complete_bills(self):
        chunk = self.case("bills")
        self.assertIn("99% of the fields saved automatically", chunk)
        self.assertIn("not to complete bills", chunk)
        self.assertIn("campos guardados automáticamente, no a facturas completas", chunk)
        self.assertIn("USD 0.001 per bill", chunk)
        self.assertIn("USD 0,001 por factura", chunk)

    def test_other_cases_do_not_invent_metrics(self):
        for key in ("emails", "assistant"):
            chunk = self.case(key)
            self.assertIsNone(re.search(r"\d+(?:[.,]\d+)?\s?%|USD|\$", chunk), key)
            self.assertIn("documented", chunk)
        self.assertIn("in one month", self.case("emails"))
        self.assertIn("TypeScript", self.case("emails"))
        self.assertIn("SQL queries", self.case("assistant"))

    def test_cases_are_not_in_pablos_knowledge(self):
        pattern = re.compile(r"factura|invoice|utility bill|bill digit|asistente interno|internal assistant", re.I)
        for path in (KNOWLEDGE / "pablo_knowledge").glob("*.md"):
            self.assertIsNone(pattern.search(path.read_text(encoding="utf-8")), path.name)

    def test_digit_recognizer_is_not_mixed_into_the_cases(self):
        for key in CASES:
            self.assertNotRegex(self.case(key).lower(), r"d[ií]gito|digit recogn|mnist")


if __name__ == "__main__":
    unittest.main()
