"""Strict boundary for model-interpreted user satisfaction."""
import math


def validate_feedback(value):
    if not isinstance(value, dict) or set(value) != {
            'kind', 'confidence', 'refers_to_answer', 'has_new_request'}:
        raise ValueError('feedback_shape')
    if value['kind'] not in {'accept', 'reject', 'other'}:
        raise ValueError('feedback_kind')
    score = value['confidence']
    if type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 1:
        raise ValueError('feedback_confidence')
    if any(type(value[k]) is not bool for k in ('refers_to_answer', 'has_new_request')):
        raise ValueError('feedback_flags')
    return dict(value)


def confirms_answer(value):
    return (value['kind'] == 'accept' and value['confidence'] >= 0.9
            and value['refers_to_answer'] and not value['has_new_request'])
