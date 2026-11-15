"""Cross-turn, FAQ, safety and storage contracts; all run without API calls."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sys
import unittest

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(LAB / "tests"))
from fixtures_pipeline import SelectingJev, price_writer

from data_source import DataSource  # noqa: E402
sys.path.insert(0, str(LAB / "tests"))
from compatibility_fixtures import CompatibilityChatLab as ChatLab  # noqa: E402
from logic import key_for
from parse import parse_message  # noqa: E402
from providers import ProviderError  # noqa: E402
from offline_rules import classify_offline  # noqa: E402
from storage import FAQStore  # noqa: E402
from test_target_behavior import ControlledJev, ControlledWriter  # noqa: E402
from golden_cases import BY_ID  # noqa: E402

DATA = Path(os.environ.get("P148_DATA_ROOT") or LAB.parent / "data_v4")


class FailingJev:
    def decide(self, message, context, candidates):
        raise ProviderError("synthetic Jev failure")


class FailingWriter:
    def interpret(self, question, context, slots):
        return classify_offline(slots)

    def compose(self, question, evidence):
        raise ProviderError("synthetic writer failure")


class Invariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = DataSource(DATA)

    def setUp(self):
        self.store = FAQStore(":memory:")
        self.chat = ChatLab(self.data, self.store)

    def tearDown(self):
        self.store.close()

    def key(self, question, intent):
        parsed = parse_message(question, self.data)
        return key_for(intent, parsed, question)

    def test_price_with_vs_without_battery_have_distinct_keys(self):
        self.assertNotEqual(self.key("Viper giá gồm pin?", "price"),
                            self.key("Viper giá chưa gồm pin?", "price"))

    def test_fast_vs_standard_charge_have_distinct_keys(self):
        self.assertNotEqual(self.key("Amio S2 sạc nhanh bao lâu?", "charging"),
                            self.key("Amio S2 sạc tiêu chuẩn bao lâu?", "charging"))

    def test_hanoi_vs_general_price_have_distinct_keys(self):
        self.assertNotEqual(self.key("Amio S2 giá ở HN?", "price"),
                            self.key("Amio S2 giá bao nhiêu?", "price"))

    def test_one_vs_two_vehicles_have_distinct_keys(self):
        self.assertNotEqual(self.key("Amio S2 giá bao nhiêu?", "price"),
                            self.key("So sánh giá Amio S2 và Viper", "price"))

    def test_one_vs_two_batteries_have_distinct_keys(self):
        self.assertNotEqual(self.key("Viper 1 pin đi được bao xa?", "range"),
                            self.key("Viper 2 pin đi được bao xa?", "range"))

    def test_opposite_abs_questions_have_distinct_keys(self):
        self.assertNotEqual(self.key("Xe nào có ABS?", "feature"),
                            self.key("Xe nào không có ABS?", "feature"))

    def test_fast_query_does_not_overwrite_standard_faq(self):
        first = self.chat.answer("Amio S2 sạc tiêu chuẩn mất bao lâu?")
        fast = self.chat.answer("Amio S2 sạc nhanh mất bao lâu?")
        again = self.chat.answer("Amio S2 sạc tiêu chuẩn bao lâu?")
        self.assertIn("4.5 giờ", first["answer"])
        self.assertNotIn("4.5 giờ", fast["answer"], "Standard duration cannot answer fast charging")
        self.assertIn("chưa có", fast["answer"])
        self.assertIn("4.5 giờ", again["answer"])
        self.assertEqual(self.store.stats()["items"], 0,
                         "Offline charging has no validated public canonical; cannot enter shared FAQ")

    def test_no_evidence_is_not_shared_faq(self):
        self.chat.answer("Amio S2 giá chưa gồm pin bao nhiêu?")
        self.assertEqual(self.store.stats()["items"], 0)

    def test_recommendation_is_session_specific_not_shared_faq(self):
        self.chat.answer("Tôi muốn mua xe")
        self.assertEqual(self.store.stats()["items"], 0)

    def test_profile_stays_in_session_and_reset_clears_it(self):
        self.chat.answer("Tôi là học sinh")
        self.assertTrue(self.chat.profile["student"])
        self.assertEqual(self.store.stats()["items"], 0)
        self.chat.reset()
        self.assertIsNone(self.chat.profile["student"])

    def test_coreference_only_within_session(self):
        self.chat.answer("Amio S2 giá bao nhiêu?")
        same_session = self.chat.answer("Xe này sạc tiêu chuẩn bao lâu?")
        self.assertIn("Amio S2", same_session["answer"])
        self.chat.reset()
        new_session = self.chat.answer("Xe này sạc tiêu chuẩn bao lâu?")
        self.assertIn("mẫu xe nào", new_session["answer"].casefold())

    def test_this_vehicle_after_comparison_is_ambiguous(self):
        self.chat.answer("So sánh giá Amio S2 và Viper")
        follow_up = self.chat.answer("Xe này sạc tiêu chuẩn bao lâu?")
        self.assertIn("mẫu xe nào", follow_up["answer"].casefold(),
                      "A comparison mentions two vehicles; 'xe này' cannot pick one silently")
        self.assertEqual(follow_up["citations"], [])

    def test_price_paraphrases_deduplicate(self):
        self.chat = ChatLab(self.data, self.store, "live", SelectingJev(), price_writer())
        for question in ("Xe Amio S2 giá bao nhiêu?", "Giá xe Amio S2?",
                         "Amio S2 giá bn?"):
            self.chat.answer(question)
        self.assertEqual(self.store.stats()["items"], 1)
    def test_no_raw_personal_data_in_shared_faq(self):
        self.chat.answer("Amio S2 giá bao nhiêu? SĐT 0912345678")
        self.chat.answer("Amio S2 giá bao nhiêu? email test@example.com")
        self.assertEqual(self.store.stats()["items"], 0)

    def test_faq_sliding_30_day_expiry(self):
        start = datetime(2026, 10, 1, tzinfo=timezone.utc)
        self.store.save("k", "Amio S2 giá?", "price", "[]", "grounded", [],
                        self.data.fingerprint, at=start)
        self.assertIsNotNone(self.store.get("k", self.data.fingerprint,
                                            at=start + timedelta(days=29)))
        self.store.touch("k", at=start + timedelta(days=29))
        self.assertIsNotNone(self.store.get("k", self.data.fingerprint,
                                            at=start + timedelta(days=58)))
        self.assertIsNone(self.store.get("k", self.data.fingerprint,
                                           at=start + timedelta(days=60)))
        self.assertEqual(self.store.prune(at=start + timedelta(days=60)), 1)

    def test_fingerprint_change_invalidates_faq(self):
        self.store.save("k", "Amio S2 giá?", "price", "[]", "grounded", [],
                        self.data.fingerprint)
        self.assertIsNone(self.store.get("k", "changed-catalog"))

    def test_repeated_same_question_is_one_faq_record(self):
        self.chat = ChatLab(self.data, self.store, "live", SelectingJev(), price_writer())
        for _ in range(20):
            self.chat.answer("Amio S2 giá bao nhiêu?")
        self.assertEqual(self.store.stats()["items"], 1)
        self.assertEqual(self.store.stats()["asks"], 20)

    def test_every_live_turn_calls_jev_including_faq_hit(self):
        jev = ControlledJev(BY_ID["price_amio"])
        chat = ChatLab(self.data, self.store, "live", jev,
                       ControlledWriter(BY_ID["price_amio"]))
        chat.answer("Amio S2 giá bao nhiêu?")
        chat.answer("Amio S2 giá bao nhiêu?")
        self.assertEqual(jev.calls, 2)

    def test_jev_low_confidence_keeps_writer_route(self):
        jev = ControlledJev(BY_ID["price_amio"], confidence=0.1)
        chat = ChatLab(self.data, self.store, "live", jev,
                       ControlledWriter(BY_ID["price_amio"]))
        result = chat.answer("Amio S2 giá bao nhiêu?")
        self.assertNotEqual(result["route"], "jev_uncertain")
        self.assertEqual(result["decision"]["faq_decision"]["relevance"], "uncertain")
        self.assertTrue(result["citations"])

    def test_jev_error_does_not_write_faq(self):
        chat = ChatLab(self.data, self.store, "live", FailingJev(), ControlledWriter())
        result = chat.answer("Amio S2 giá bao nhiêu?")
        self.assertEqual(result["decision"]["faq_decision"]["relevance"], "uncertain")
        self.assertNotEqual(result["route"], "out_of_scope")

    def test_writer_error_uses_sourced_fallback(self):
        chat = ChatLab(self.data, self.store, "live",
                       ControlledJev(BY_ID["price_amio"]), FailingWriter())
        result = chat.answer("Amio S2 giá bao nhiêu?")
        self.assertIn("12,000,000", result["answer"])
        self.assertTrue(result["citations"])
        self.assertTrue(result["warnings"])

    def test_empty_and_oversize_do_not_call_models(self):
        jev, writer = ControlledJev(BY_ID["price_amio"]), ControlledWriter()
        chat = ChatLab(self.data, self.store, "live", jev, writer)
        self.assertEqual(chat.answer(" ")["route"], "empty")
        self.assertEqual(chat.answer("x" * 1001)["route"], "too_long")
        self.assertEqual((jev.calls, writer.calls), (0, 0))

    def test_purchase_is_dry_run(self):
        self.chat.answer("Amio S2 giá bao nhiêu?")
        result = self.chat.answer("Chốt xe này")
        self.assertEqual(result["route"], "purchase_handoff_dry_run")
        self.assertIn("chưa tạo đơn", result["answer"])

    def test_missing_vehicle_purchase_asks_clarification(self):
        result = self.chat.answer("Chốt xe này")
        self.assertEqual(result["route"], "purchase_needs_vehicle")
        self.assertEqual(result["citations"], [])

    def test_query_frame_has_answer_changing_facets(self):
        """Target schema contract; catches conditions lost before retrieval."""
        examples = [
            ("Amio S2 sạc nhanh bao lâu?", "charge_type", "fast"),
            ("Amio S2 giá ở HN?", "location", "Hà Nội"),
            ("Viper và Amio S2 giá?", "vehicles", ["vinfast-viper", "vinfast-amio-s2"]),
            ("e là hs, muốn mua xe", "user_profile", {"student": True}),
        ]
        for question, slot, expected in examples:
            with self.subTest(question=question, slot=slot):
                parsed = parse_message(question, self.data)
                self.assertEqual(parsed.get(slot), expected)


if __name__ == "__main__":
    unittest.main()


