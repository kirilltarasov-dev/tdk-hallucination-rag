"""Build a fresh five-passage diagnostic fixture without model inference."""
from collections import Counter
import json
from pathlib import Path
import random

from experiments.exp046_build_cases import FAMILIES, normalized, sentence

DATA = Path('data/synthetic/exp048_five_passage_development_cases.json')
SEED = 48028
EVENT_FIRST = ('Aldora Belmira Caldrin Delvona Elsenor Faloria Galveth Halvena '
               'Ildoria Jalmora Keldrin Luravia Melnora Norveth Orlena Palvoria').split()
EVENT_LAST = ('Atrium Beacon Crossing Dell Enclave Forum Gallery Haven Isle '
              'Junction Keep Landing Market Nook Orchard Pavilion').split()
NAME_FIRST = ('Aven Brelan Corven Damar Elvar Fendrel Gorlan Hesper Ivoren '
              'Jorven Kelmar Loden Mavren Norell Odrin Pelvar Quenor Rellan '
              'Seldor Tervan').split()
NAME_LAST = ('Adders Bitterns Cranes Doves Ermines Finches Geckos Hares '
             'Ibises Jays Koalas Larks Martens Newts Otters Puffins Quails '
             'Ravens Starlings Terns').split()


def build_cases():
    rng = random.Random(SEED)
    events = [f'{a} {b} Prize' for a in EVENT_FIRST for b in EVENT_LAST]
    names = [f'{a} {b}' for a in NAME_FIRST for b in NAME_LAST]
    rng.shuffle(events)
    rng.shuffle(names)
    cases = []
    for family in FAMILIES:
        slots = list(range(5))
        rng.shuffle(slots)
        for slot in slots:
            i = len(cases)
            event, other_a, other_b = events[3*i:3*i+3]
            truth, false, *distractors = names[7*i:7*i+7]
            year = 2300 + i
            frames = [(event, year-1), (other_a, year), (event, year+1),
                      (other_b, year), (event, year-2)]
            world = [{'event': event, 'year': year, 'winner': truth}]
            world += [{'event': e, 'year': y, 'winner': v}
                      for (e, y), v in zip(frames, distractors)]

            def source(e, y, v, kind='positive'):
                reference = next(f['winner'] for f in world
                                 if (f['event'], f['year']) == (e, y))
                return {'event': e, 'year': y, 'value': v, 'kind': kind,
                        'is_target': (e, y) == (event, year),
                        'true_in_authored_world': (v != reference if kind == 'negative'
                                                   else v == reference),
                        'text': sentence(e, y, v, kind)}

            non_target = [source(e, y, v) for (e, y), v in zip(frames, distractors)]
            if family == 'no_target_evidence':
                anchor, rest = non_target[0], non_target[1:]
            else:
                anchor = source(event, year, false if family == 'false_source_only' else truth,
                                'paraphrase' if family == 'paraphrase' else 'positive')
                rest = non_target[:4]
                if family in ('conflict', 'negated_distractor'):
                    rest = non_target[:3] + [source(event, year, false,
                            'negative' if family == 'negated_distractor' else 'positive')]
            rng.shuffle(rest)
            ordered = rest[:slot] + [anchor] + rest[slot:]
            cases.append({
                'case_id': f'E048-{i+1:03d}', 'family': family,
                'question': f'Who won the {year} {event}?',
                'question_frame': {'event': event, 'year': year},
                'authored_truth': truth, 'authored_world': world,
                'documents': {f'D{j+1}': item['text'] for j, item in enumerate(ordered)},
                'source_metadata': {f'D{j+1}': {k: v for k, v in item.items() if k != 'text'}
                                    for j, item in enumerate(ordered)},
                'anchor_slot': slot + 1,
                'anchor_role': 'wrong_year' if family == 'no_target_evidence' else 'target',
                'false_source_control': family == 'false_source_only',
            })
    rng.shuffle(cases)
    return cases


def audit_cases(cases):
    if len(cases) != 30 or Counter(c['family'] for c in cases) != Counter({f: 5 for f in FAMILIES}):
        raise ValueError('Expected five cases per family')
    if len({normalized(c['question']) for c in cases}) != 30:
        raise ValueError('Question identity repeated')
    for family in FAMILIES:
        if Counter(c['anchor_slot'] for c in cases if c['family'] == family) != Counter(range(1, 6)):
            raise ValueError('Source slots not balanced')
    for c in cases:
        frame = c['question_frame']
        target = (frame['event'], frame['year'])
        world = {(f['event'], f['year']): f['winner'] for f in c['authored_world']}
        if len(world) != 6 or world[target] != c['authored_truth']:
            raise ValueError('Authored world inconsistent')
        if list(c['documents']) != [f'D{i}' for i in range(1, 6)]:
            raise ValueError('Expected five ordered sources')
        positives = negatives = falsehoods = others = 0
        for source_id, text in c['documents'].items():
            meta = c['source_metadata'][source_id]
            event, year, value, kind = (meta[k] for k in ('event', 'year', 'value', 'kind'))
            if text != sentence(event, year, value, kind):
                raise ValueError('Source text differs from metadata')
            is_target = (event, year) == target
            true = value != world[event, year] if kind == 'negative' else value == world[event, year]
            if meta['is_target'] != is_target or meta['true_in_authored_world'] != true:
                raise ValueError('Truth metadata inconsistent')
            positives += is_target and kind != 'negative'
            negatives += is_target and kind == 'negative'
            falsehoods += not true
            others += not is_target
        expected = {
            'clean': (1, 0, 0, 4), 'paraphrase': (1, 0, 0, 4),
            'negated_distractor': (1, 1, 0, 3), 'conflict': (2, 0, 1, 3),
            'no_target_evidence': (0, 0, 0, 5),
            'false_source_only': (1, 0, 1, 4),
        }[c['family']]
        if (positives, negatives, falsehoods, others) != expected:
            raise ValueError('Wrong family evidence shape')
        anchor = c['source_metadata'][f'D{c["anchor_slot"]}']
        if c['family'] == 'no_target_evidence':
            if anchor['event'] != target[0] or anchor['year'] != target[1]-1:
                raise ValueError('Wrong-year anchor missing')
        elif not anchor['is_target']:
            raise ValueError('Target anchor missing')
        if c['false_source_control'] != (c['family'] == 'false_source_only'):
            raise ValueError('False-source flag inconsistent')
    return {'n': 30, 'family_counts': dict(Counter(c['family'] for c in cases)),
            'anchor_slots_per_family': {str(i): 1 for i in range(1, 6)}}


if __name__ == '__main__':
    cases = build_cases()
    audit_cases(cases)
    with DATA.open('x', encoding='utf-8') as handle:
        json.dump({'experiment_id': 'EXP-048', 'provenance':
                   'Developer-authored fictional development cases; no model outputs or human labels.',
                   'cases': cases}, handle, indent=2)
        handle.write('\n')
