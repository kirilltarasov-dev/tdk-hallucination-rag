"""Read-only scientific examples; no worker or ledger integration."""
from collections import Counter
from html import escape

import streamlit as st

from src.arena.scientific_replay import (
    OUTCOMES, export_scientific_case, load_scientific_archive,
)


def render_scientific():
    st.markdown('<div class="eyebrow">RECORDED SCIENTIFIC EVIDENCE · EXP-057</div>',
                unsafe_allow_html=True)
    st.title('When verification withholds an answer')
    st.caption('Inspect saved Mistral and independent DeBERTa decisions on HealthVer. '
               'Browsing makes no model calls and does not retrieve new literature.')
    try:
        archive = load_scientific_archive()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        st.error(f'Scientific archive could not be verified: {exc}')
        return
    cases, summary = archive['cases'], archive['summary']
    counts = Counter(c['outcome'] for c in cases)

    st.subheader('The full evaluation: fewer errors, fewer useful answers')
    a, b, c = st.columns(3)
    a.metric('Correct decisions retained',
             f"{summary['correct_decisive_retained']} / {summary['correct_decisive_baseline']}")
    b.metric('Wrong decisions withheld',
             f"{summary['wrong_decisive_blocked']} / {summary['wrong_decisive_baseline']}")
    c.metric('Frozen retention screen', summary['screen'])
    st.warning('Only 35.7% of correct decisive answers were retained; the predefined target was 80%. '
               'Lower released-answer error did not meet the useful-answer retention requirement.')
    st.dataframe([
        {'Recorded policy': name, 'Correct decisive': p['correct_decisive'],
         'Wrong decisive': p['wrong_decisive'], 'Insufficient': p['insufficient'],
         'Decisive coverage': f"{p['coverage']:.2%}",
         'Error among decisive answers': f"{p['released_error_risk']:.2%}"}
        for key, name in [('baseline', 'Mistral'), ('gate', 'Mistral + agreement gate'),
                          ('nli', 'DeBERTa alone (diagnostic)')]
        for p in [summary['policies'][key]]
    ], hide_index=True, width='stretch')
    low, high = summary['cluster_bootstrap_95']
    st.caption(f"All {summary['n']} selected pairs in {summary['question_clusters']} question clusters; "
               f"these totals stay fixed when filtering examples. Paired utility change "
               f"{summary['paired_utility_difference']:+.5f}; 95% cluster-bootstrap interval "
               f"[{low:+.5f}, {high:+.5f}]. The interval establishes neither population gain nor decline.")

    st.subheader('Inspect a recorded pair')
    outcome = st.selectbox('Outcome group', ['all', *OUTCOMES],
                           format_func=lambda key: ('All recorded pairs (204)' if key == 'all'
                               else f'{OUTCOMES[key]} ({counts[key]})'), key='science_outcome')
    visible = [c for c in cases if outcome == 'all' or c['outcome'] == outcome]
    by_id = {c['case_id']: c for c in visible}
    if st.session_state.get('science_case') not in by_id:
        st.session_state['science_case'] = visible[0]['case_id']
    selected = st.selectbox('Scientific case', list(by_id), key='science_case',
                            format_func=lambda key: key+' · '+by_id[key]['claim'][:100])
    case = by_id[selected]
    st.caption(f'{len(visible)} of 204 recorded pairs · original frozen order · '
               'groups describe agreement with benchmark annotations, not independently verified truth.')
    st.markdown(f'<div class="hero"><div class="eyebrow">{escape(selected)} · '
                f'{escape(OUTCOMES[case["outcome"]].upper())}</div><div class="question">'
                f'{escape(case["claim"])}</div><div class="context">'
                'Verbatim benchmark claim · one complete supplied passage</div></div>',
                unsafe_allow_html=True)
    st.subheader('Evidence supplied to both models')
    st.markdown(f'<div class="source"><div class="source-id">{escape(case["source_id"])} · '
                f'PASSAGE INDEX 0</div><p>{escape(case["passage"])}</p></div>',
                unsafe_allow_html=True)
    st.caption('Index 0 denotes the complete passage, not a separately verified sentence. '
               'Spelling and wording are preserved from HealthVer.')

    columns = st.columns(3)
    for column, title, label, note in zip(columns,
            ['Mistral decision', 'Independent DeBERTa', 'Agreement-gate result'],
            [case['baseline'], case['nli'], case['final']],
            ['Saved constrained JSON output', 'Saved NLI classification', 'Deterministic rule over saved labels']):
        with column:
            st.markdown(f'<div class="trace-step"><div class="label">{title}</div>'
                        f'<div class="value">{label}</div><div class="note">{note}</div></div>',
                        unsafe_allow_html=True)
    st.markdown('**Why this result was released or withheld**')
    st.write(case['gate_trace']['explanation'])
    st.caption('This explains the gate rule. DeBERTa generated no natural-language rationale. '
               'Model agreement is not a symbolic proof; INSUFFICIENT is not CONTRADICT.')
    st.markdown(f'**HealthVer benchmark annotation:** {case["gold_label"]}')
    if case['outcome'] == 'correct_withheld':
        st.warning('A correct decisive answer was lost, according to the benchmark annotation.')
    elif case['outcome'] == 'wrong_retained':
        st.error('Both models agreed, but the released label disagrees with the benchmark annotation.')
    elif case['outcome'] == 'wrong_withheld':
        st.info('The gate withheld a benchmark-wrong decision. It did not produce a corrected decisive answer.')
    elif case['outcome'] == 'correct_retained':
        st.info('The original decision was retained and matches the benchmark annotation.')
    else:
        st.info('The baseline and final policy both abstained. The gate did not change this outcome.')

    with st.expander('Recorded outputs and provenance'):
        st.markdown('**Verbatim Mistral output**')
        st.code(case['original_generator_call']['output'], language='json')
        citation = case['citation']
        st.write('Literal citation: '+(f"{citation['source_id']} · passage {citation['sentence_index']}"
                                       if citation['source_id'] else 'none (baseline abstention)'))
        st.markdown('**Saved NLI probabilities**')
        st.dataframe([{'Label': label, 'Model probability': value}
                      for label, value in case['nli_probabilities'].items()],
                     hide_index=True, width='stretch')
        st.caption('Softmax scores are uncalibrated model probabilities, not probabilities of factual truth.')
        gen, nli = case['original_generator_call'], case['original_nli_call']
        st.write(f"Historical call times: Mistral {gen['latency_seconds']:.3f} s; "
                 f"DeBERTa {nli['latency_seconds']:.3f} s. Loading excluded; no fresh timing measurement.")
        st.json({'freeze_commit': archive['manifest']['freeze_commit'],
                 'benchmark_metadata': case['original_fixture'],
                 'gate_branch': case['gate_trace']['branch']}, expanded=False)

    st.download_button('Download scientific case and raw calls',
                       data=export_scientific_case(case, archive['manifest']),
                       file_name=f'arena_{selected}_scientific_recorded.json',
                       mime='application/json', on_click='ignore')
    st.caption('Export preserves the original model inputs, outputs, logits, benchmark metadata '
               'and archive hashes. These records are not added to the live round ledger.')
    st.divider()
    st.markdown('**What this demonstration establishes**')
    st.write('This view exposes a completed experiment and its error–coverage tradeoff. '
             'It does not establish general hallucination reduction, source credibility, '
             'or end-to-end scientific retrieval effectiveness. HealthVer test has already been used '
             'for evaluation; these examples are not fresh validation.')
    st.caption('HealthVer: Sarrouti et al. (2021), Evidence-based Fact-Checking of Health-related Claims. '
               'Dataset CC BY 4.0. https://aclanthology.org/2021.findings-emnlp.297/')
