"""Validate a leading model JSON choice and discard subsequent commentary.

This is a structural output adapter only. It does not verify entailment or
the truth of any cited document.
"""
import json

from src.verification.compact_evidence_choice import (
    canonical_choice, parse_unconstrained_choice,
)


def validated_leading_choice(output, claim, documents):
    """Return a canonical valid choice from an output starting with JSON.

    A complete leading object may be followed by prose. A second immediately
    following JSON object is rejected as ambiguous. All trailing text is
    discarded, never treated as evidence or a second answer.
    """
    if not isinstance(output, str):
        raise ValueError('Output must be text')

    def unique_pairs(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError('Duplicate JSON field')
            value[key] = item
        return value

    def invalid_constant(value):
        raise ValueError(f'Nonstandard JSON constant: {value}')

    leading = output.lstrip()
    payload, end = json.JSONDecoder(
        object_pairs_hook=unique_pairs,
        parse_constant=invalid_constant).raw_decode(leading)
    if not isinstance(payload, dict) or set(payload) != {
            'label', 'source_id', 'sentence_index'}:
        raise ValueError('Expected exactly three output fields')
    trailing = leading[end:].strip()
    if trailing.startswith('{'):
        raise ValueError('Ambiguous second JSON answer')
    canonical = canonical_choice(payload['label'], payload['source_id'],
                                 payload['sentence_index'])
    parsed = parse_unconstrained_choice(canonical, claim, documents)
    return {'output': canonical, 'parsed': parsed,
            'discarded_trailing_text': bool(trailing)}
