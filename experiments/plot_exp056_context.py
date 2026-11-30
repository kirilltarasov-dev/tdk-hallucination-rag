"""Plot matched release/abstention decisions from EXP-056's saved summary."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

SUMMARY = Path('results/processed/exp056_summary.json')
OUTPUT = Path('results/figures/exp056_context_tradeoff.png')


def main():
    result = json.loads(SUMMARY.read_text())
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.8), sharex=True)
    colors = ('#2878B5', '#C44E52', '#D1D5DB')
    labels = ('Correct released verdict', 'Incorrect released verdict', 'INSUFFICIENT')
    for ax, arm, title in zip(axes, ('constrained_compact', 'free_compact'),
                              ('Finite-choice Mistral (primary)', 'Ordinary Mistral (secondary)')):
        section = result['arms'][arm]
        n = section['matched_cases']
        policy_names = ('mistral', 'sentence_gate', 'abstract_gate')
        correct = [section['policies']['mistral']['correct_labels'],
                   section['retention']['sentence_gate']['correct_mistral_retained'],
                   section['retention']['abstract_gate']['correct_mistral_retained']]
        wrong = [section['policies'][name]['wrong_non_abstaining'] for name in policy_names]
        abstain = [section['policies'][name]['insufficient'] for name in policy_names]
        if any(a+b+c != n for a, b, c in zip(correct, wrong, abstain)):
            raise ValueError('Plot categories do not cover the matched subset')
        left = [0, 0, 0]
        for values, color, label in zip((correct, wrong, abstain), colors, labels):
            ax.barh(range(3), values, left=left, color=color, label=label, height=.6)
            for index, value in enumerate(values):
                if value:
                    ax.text(left[index]+value/2, index, str(value), ha='center', va='center',
                            color='white' if color != colors[2] else '#20242A', fontsize=11)
            left = [a+b for a, b in zip(left, values)]
        ax.set_yticks(range(3), ['Mistral alone', '+ sentence NLI gate', '+ abstract NLI gate'])
        ax.invert_yaxis()
        ax.set_xlim(0, n)
        ax.set_xticks(range(0, n+1, 5))
        ax.set_xlabel(f'Matched train cases (n = {n})')
        ax.set_title(title, fontsize=12, pad=14)
        ax.spines[['top', 'right', 'left']].set_visible(False)
        ax.tick_params(axis='y', length=0)
    fig.suptitle('EXP-056: Complete context restores some answers, with residual errors',
                 fontsize=14, y=.98)
    handles, legend_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, legend_labels, loc='lower center', bbox_to_anchor=(.5, .12),
               ncol=3, frameon=False)
    fig.text(.5, .055,
             'Correctness = SciFact label agreement. INSUFFICIENT includes correct and incorrect abstentions.\n'
             'Selected train subset; two overlength abstracts excluded. Arms share cases and NLI outputs.',
             ha='center', fontsize=9, color='#444444')
    fig.subplots_adjust(left=.17, right=.98, top=.83, bottom=.28, wspace=.7)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT, dpi=180, facecolor='white')
    plt.close(fig)
    print(OUTPUT)


if __name__ == '__main__':
    main()
