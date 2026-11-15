"""Offline target behavior tests with controlled Jev and writer outputs.

Failures are expected until the answer-condition/FAQ plan is implemented. These
cases deliberately specify the desired contract, not the present implementation.
"""
from __future__ import annotations

import os
from pathlib import Path
import sys
import unittest

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checks import problems  # noqa: E402
from golden_cases import CASES  # noqa: E402
from data_source import DataSource  # noqa: E402
sys.path.insert(0, str(LAB / "tests"))
from compatibility_fixtures import CompatibilityChatLab as ChatLab  # noqa: E402
from storage import FAQStore  # noqa: E402

DATA = Path(os.environ.get("P148_DATA_ROOT") or LAB.parent / "data_v4")


class ControlledJev:
    """Fix the high-level decision so downstream behavior can be tested alone."""

    def __init__(self, case, confidence=0.99):
        self.case = case
        self.confidence = confidence
        self.calls = 0

    def decide(self, message, context, candidates):
        self.calls += 1
        return {"decision": {"selected_key": None, "relevance": "uncertain",
                             "confidence": self.confidence, "reason": "controlled"},
                "trace": {"fixture": True}}


class ControlledWriter:
    def __init__(self, case=None):
        self.calls = 0
        self.interpret_calls = 0
        self.case = case

    def interpret(self, question, context, slots):
        self.interpret_calls += 1
        if self.case is None:
            return {"message_type": "question", "intents": [],
                    "needs_clarification": True, "multi_intent": False, "usage": {}}
        return {"message_type": self.case.message_type, "intents": list(self.case.intents),
                "needs_clarification": False,
                "multi_intent": len(self.case.intents) > 1, "usage": {}}

    def compose(self, question, evidence):
        self.calls += 1
        return {"answer_parts": [{"id": item["id"], "text": item["text"]}
                                 for item in evidence], "usage": {}}


class TargetBehavior(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = DataSource(DATA)


def make_case_test(case):
    def test(self):
        store = FAQStore(":memory:")
        try:
            jev = ControlledJev(case)
            chat = ChatLab(self.data, store, "live", jev, ControlledWriter(case))
            result = chat.answer(case.question)
            errors = problems(case, result)
            self.assertEqual(errors, [],
                             f"{case.id}: {case.question}\n" + "\n".join(errors)
                             + f"\nanswer={result.get('answer')!r}")
            self.assertEqual(jev.calls, 1, "Each normal live question must pass Jev once")
        finally:
            store.close()
    return test


for _case in CASES:
    setattr(TargetBehavior, f"test_{_case.id}", make_case_test(_case))


if __name__ == "__main__":
    unittest.main()
