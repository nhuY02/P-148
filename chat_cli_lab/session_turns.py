"""Recognize only complete social/session statements, never catalog requests."""
import re


def session_kind(slots):
    q = slots['normalized_message'].strip()
    if re.fullmatch(r'(?:xin chao|chao|hello|hi)[!?.\s]*', q):
        return 'greeting'
    # A full match prevents swallowing mixed requests or negated occupations.
    if not any(slots.get(k) for k in ('student', 'university_student', 'delivery_rider')):
        return None
    if re.fullmatch(
            r'(?:toi|em|minh)\s+(?:la\s+|lam\s+)?'
            r'(?:hoc sinh|sinh vien|shipper|giao hang)'
            r'(?:\s+\d{1,3}\s+tuoi)?[!.\s]*', q):
        return 'profile'
    return None
