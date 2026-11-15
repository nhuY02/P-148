"""The upstream rule router can require Jev before any FAQ cache lookup."""

from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
import os
import sys

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from data_source import DataSource
from logic import ChatLab
from parse import parse_message
from providers import INTENT_LABELS, JevIntentClient, ProviderError


class Intent:
    def __init__(self, name='vehicle_info'):
        self.name = name
        self.calls = 0

    def classify(self, *_args):
        self.calls += 1
        return {'decision': {'intent': self.name, 'confidence': 0.9,
                             'intent_probability': 0.9, 'api_confidence': 0.8,
                             'accepted': True, 'threshold': 0.6},
                'trace': {'called': True}}


class NoPlanner:
    def plan_sources(self, *_args):
        raise AssertionError('planner was called')


def jev_body(choice='vehicle_info', probability=0.61, api_confidence=0.58):
    probabilities = {label: 0.0 for label in INTENT_LABELS}
    probabilities[choice] = probability
    probabilities['unclear' if choice != 'unclear' else 'vehicle_info'] = 1 - probability
    answer = {'choice': choice, 'probabilities': probabilities}
    if api_confidence is not None:
        answer['confidence'] = api_confidence
    return {'answers': {'intent': answer}}


class ProbabilityGateTests(TestCase):
    def setUp(self):
        config = patch.dict(os.environ, {'INTENT_PROB_MIN': '0.6'})
        config.start()
        self.addCleanup(config.stop)

    def test_selected_probability_controls_gate_when_api_confidence_is_lower(self):
        with patch('providers.post_json', return_value=jev_body()):
            decision = JevIntentClient(api_key='fake').classify('Câu mẫu', {})['decision']
        self.assertTrue(decision['accepted'])
        self.assertEqual(decision['intent_probability'], 0.61)
        self.assertEqual(decision['api_confidence'], 0.58)

    def test_selected_probability_controls_gate_when_api_confidence_is_higher(self):
        with patch('providers.post_json', return_value=jev_body(probability=0.59,
                                                                  api_confidence=0.9)):
            decision = JevIntentClient(api_key='fake').classify('Câu mẫu', {})['decision']
        self.assertFalse(decision['accepted'])

    def test_missing_optional_api_confidence_does_not_reject_probability_map(self):
        with patch('providers.post_json', return_value=jev_body(api_confidence=None)):
            decision = JevIntentClient(api_key='fake').classify('Câu mẫu', {})['decision']
        self.assertTrue(decision['accepted'])
        self.assertIsNone(decision['api_confidence'])

    def test_invalid_api_confidence_still_fails_closed(self):
        with patch('providers.post_json', return_value=jev_body(api_confidence='high')):
            with self.assertRaises(ProviderError):
                JevIntentClient(api_key='fake').classify('Câu mẫu', {})

    def test_pl_threshold_key_takes_precedence_over_legacy_name(self):
        with patch.dict(os.environ, {'INTENT_PROB_MIN': '0.7',
                                      'P148_JEV_INTENT_MIN_CONFIDENCE': '0.1'}), patch(
                'providers.post_json', return_value=jev_body(probability=0.65,
                                                               api_confidence=0.9)):
            decision = JevIntentClient(api_key='fake').classify('Câu mẫu', {})['decision']
        self.assertEqual(decision['threshold'], 0.7)
        self.assertFalse(decision['accepted'])


class UpstreamPriorityTests(TestCase):
    def make_chat(self, intent=None, writer=None):
        data = DataSource(LAB.parent / 'data_v4')
        return ChatLab(data, object(), 'live', writer=writer or object(),
                       intent_jev=intent)

    def test_normal_turn_keeps_existing_faq_precheck(self):
        intent = Intent()
        hit = SimpleNamespace(valid=True, reason='validated_source_answer',
                              row={'intent': 'vehicle_info', 'canonical_key': 'known'},
                              items=[])
        chat = self.make_chat(intent)
        with patch('faq_exact.lookup', return_value=(hit, [])) as lookup:
            result = chat._classify_turn('Giá xe?', {})
        self.assertEqual(result['source'], 'faq_hit')
        lookup.assert_called_once()
        self.assertEqual(intent.calls, 0)

    def test_upstream_priority_skips_both_faq_lookups(self):
        intent = Intent()
        chat = self.make_chat(intent)
        chat.social_faq = SimpleNamespace(exact=Mock(side_effect=AssertionError('social FAQ was called')))
        with patch('faq_exact.lookup', side_effect=AssertionError('FAQ was called')):
            message = 'Ba mẹ cho tôi 8 triệu'
            result = chat._classify_turn(message, parse_message(message, chat.data),
                                         require_jev=True)
        chat.social_faq.exact.assert_not_called()
        self.assertEqual(intent.calls, 1)
        self.assertNotEqual(result['source'], 'faq_hit')
        self.assertEqual(result['intent_decision']['intent'], 'vehicle_info')
        self.assertEqual(result['faq_gate']['path'], 'skipped_by_upstream_jev_priority')

    def test_public_answer_passes_priority_to_jev(self):
        intent = Intent('unclear')
        chat = self.make_chat(intent, NoPlanner())
        with patch('faq_exact.lookup', side_effect=AssertionError('FAQ was called')):
            result = chat.answer('Ba mẹ cho tôi 8 triệu', require_jev=True)
        self.assertEqual(intent.calls, 1)
        self.assertEqual(result['route'], 'clarify')

    def test_battery_line_question_survives_low_jev_confidence_and_uses_catalog(self):
        message = 'Có những dòng pin nào?'
        data = DataSource(LAB.parent / 'data_v4')
        slots = parse_message(message, data)
        self.assertEqual(slots['attribute'], 'chemistry')
        from logic import vehicle_domain_signal
        self.assertTrue(vehicle_domain_signal(message, slots))
        intent = SimpleNamespace(classify=Mock(return_value={
            'decision': {'intent': 'vehicle_info', 'intent_probability': 0.4,
                         'api_confidence': 0.35, 'accepted': False, 'threshold': 0.6},
            'trace': {'called': True}}))
        writer = SimpleNamespace(plan_sources=Mock())
        chat = self.make_chat(intent, writer)
        with patch('faq_exact.lookup', return_value=(None, [])):
            result = chat._classify_turn(message, slots, require_jev=True)
        self.assertEqual(result['source'], 'ai_sources')
        self.assertEqual(result['source_recovery_by_code']['reason'],
                         'verified_battery_chemistry_summary')
        self.assertEqual({row['field'] for row in result['selected_evidence']},
                         {'chemistry_summary'})
        self.assertTrue(any('LFP' in row['text'] for row in result['selected_evidence']))
        self.assertTrue(any('ắc quy chì' in row['text']
                            for row in result['selected_evidence']))
        self.assertTrue(all(row['sources'] for row in result['selected_evidence']))
        writer.plan_sources.assert_not_called()

    def test_router_uses_probability_not_api_confidence(self):
        writer = object()
        for probability, api_confidence, accepted, expected_source in (
                (0.61, 0.58, True, 'unresolved'),
                (0.59, 0.90, True, 'intent_clarify'),
                (0.61, 0.90, False, 'intent_clarify')):
            with self.subTest(probability=probability, api_confidence=api_confidence,
                              accepted=accepted):
                intent = SimpleNamespace(classify=Mock(return_value={
                    'decision': {'intent': 'vehicle_info',
                                 'intent_probability': probability,
                                 'api_confidence': api_confidence,
                                 'accepted': accepted, 'threshold': 0.6},
                    'trace': {'called': True}}))
                chat = self.make_chat(intent, writer)
                with patch('faq_exact.lookup', side_effect=AssertionError('FAQ was called')):
                    result = chat._classify_turn('Ngân sách 20 triệu',
                        parse_message('Ngân sách 20 triệu', chat.data), require_jev=True)
                self.assertEqual(result['source'], expected_source)

    def test_live_adapter_probability_reaches_router(self):
        chat = self.make_chat(JevIntentClient(api_key='fake'))
        with patch.dict(os.environ, {'INTENT_PROB_MIN': '0.6'}), patch(
                'providers.post_json', return_value=jev_body(probability=0.61,
                                                               api_confidence=0.58)), patch(
                'faq_exact.lookup', side_effect=AssertionError('FAQ was called')):
            result = chat._classify_turn('Ngân sách 20 triệu',
                parse_message('Ngân sách 20 triệu', chat.data), require_jev=True)
        self.assertEqual(result['source'], 'unresolved')
        self.assertEqual(result['intent_decision']['intent_probability'], 0.61)

    def test_required_jev_missing_fails_closed_without_faq(self):
        chat = self.make_chat()
        with patch('faq_exact.lookup', side_effect=AssertionError('FAQ was called')):
            result = chat._classify_turn('Pin xe lỗi', {}, require_jev=True)
        self.assertEqual(result['source'], 'intent_clarify')
        self.assertEqual(result['intent_decision']['error_code'], 'required_jev_unavailable')

    def test_priority_flag_must_be_boolean(self):
        chat = self.make_chat(Intent())
        with self.assertRaises(TypeError):
            chat.answer('Giá xe?', require_jev='yes')

    def test_context_sensitive_turn_never_rechecks_faq_after_jev(self):
        intent = Intent()
        chat = self.make_chat(intent)
        chat.pending = {'question': 'Câu đang chờ'}
        message = 'Thế còn xe đó?'
        with patch('faq_exact.lookup', side_effect=AssertionError('FAQ was called')):
            result = chat._classify_turn(message, parse_message(message, chat.data))
        self.assertEqual(intent.calls, 1)
        self.assertNotEqual(result['source'], 'faq_hit')

    def test_safe_faq_miss_is_checked_once_before_jev(self):
        intent = Intent()
        chat = self.make_chat(intent)
        message = 'Cho tôi thông tin xe Evo'
        with patch('faq_exact.lookup', return_value=(None, [])) as lookup:
            result = chat._classify_turn(message, parse_message(message, chat.data))
        lookup.assert_called_once()
        self.assertEqual(intent.calls, 1)
        self.assertEqual(result['faq_gate']['path'], 'verified_exact_cache_miss')
        self.assertNotEqual(result['source'], 'faq_hit')

    def test_planner_receives_probability_hint_after_jev(self):
        intent = Intent()
        writer = SimpleNamespace(plan_sources=Mock())
        chat = self.make_chat(intent, writer)
        chat.tools_enabled = False
        captured = {}

        def stop_after_request(_writer, request, *_args, **_kwargs):
            captured.update(request)
            raise ProviderError('controlled')

        with patch('faq_exact.lookup', return_value=(None, [])), patch(
                'source_context.plan_with_context', side_effect=stop_after_request):
            result = chat._classify_turn('Tôi cần tư vấn',
                                         parse_message('Tôi cần tư vấn', chat.data))
        self.assertEqual(result['source'], 'ai_sources')
        self.assertEqual(captured['intent_hint']['intent_probability'], 0.9)
        self.assertEqual(captured['intent_hint']['api_confidence'], 0.8)

    def test_complaint_faq_is_not_replayed_when_jev_mislabels(self):
        intent = Intent('vehicle_info')
        chat = self.make_chat(intent)
        hit = SimpleNamespace(valid=True, reason='validated_source_answer',
                              row={'intent': 'complaint', 'canonical_key': 'complaint'},
                              items=[])
        message = 'Xe sạc không vào, tôi muốn khiếu nại'
        with patch('faq_exact.lookup', return_value=(hit, [])) as lookup:
            result = chat._classify_turn(message, parse_message(message, chat.data))
        lookup.assert_called_once()
        self.assertEqual(intent.calls, 1)
        self.assertNotEqual(result['source'], 'faq_hit')

    def test_safe_social_exact_answer_does_not_call_jev(self):
        intent = Intent()
        chat = self.make_chat(intent)
        entry = {'key': 'greeting', 'category': 'chao_hoi', 'answer': 'Chào bạn!'}
        chat.social_faq = SimpleNamespace(exact=Mock(return_value=entry))
        message = 'Xin chào'
        with patch('faq_exact.lookup', side_effect=AssertionError('business FAQ was called')):
            result = chat._classify_turn(message, parse_message(message, chat.data))
        self.assertEqual(result['source'], 'social_faq_hit')
        self.assertEqual(intent.calls, 0)

    def test_pending_turn_does_not_use_social_faq(self):
        intent = Intent('smalltalk')
        chat = self.make_chat(intent)
        chat.pending = {'question': 'Câu đang chờ'}
        chat.social_faq = SimpleNamespace(exact=Mock(side_effect=AssertionError('social FAQ was called')))
        message = 'Xin chào'
        with patch('faq_exact.lookup', side_effect=AssertionError('business FAQ was called')):
            result = chat._classify_turn(message, parse_message(message, chat.data))
        self.assertEqual(result['source'], 'social_refusal')
        self.assertEqual(intent.calls, 1)
