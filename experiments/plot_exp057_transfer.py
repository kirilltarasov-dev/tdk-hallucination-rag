"""Render the completed EXP-057 counts and predeclared utility interval."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main():
    data = json.loads(Path('results/processed/exp057_summary.json').read_text())
    fig, (left_ax, right_ax) = plt.subplots(1, 2, figsize=(11.8, 5.6),
                                          gridspec_kw={'width_ratios': [1.5, 1]})
    policies = [data['policies'][k] for k in ('baseline', 'gate', 'nli')]
    left = [0, 0, 0]
    for key, color, label in (
            ('correct_decisive', '#2878B5', 'Correct decisive verdict'),
            ('wrong_decisive', '#C44E52', 'Wrong decisive verdict'),
            ('insufficient', '#D1D5DB', 'INSUFFICIENT')):
        values = [p[key] for p in policies]
        left_ax.barh(range(3), values, left=left, color=color, height=.6, label=label)
        for i, value in enumerate(values):
            if value:
                left_ax.text(left[i]+value/2, i, str(value), ha='center', va='center',
                             color='#20242A' if key == 'insufficient' else 'white')
        left = [a+b for a, b in zip(left, values)]
    if left != [data['n']]*3:
        raise ValueError('Plot counts do not exhaust the selected cases')
    left_ax.set_yticks(range(3), ['Mistral baseline', 'Mistral + NLI gate', 'NLI alone\n(diagnostic)'])
    left_ax.invert_yaxis()
    left_ax.set_xlim(0, data['n'])
    left_ax.set_xlabel(f'Selected HealthVer test pairs (n = {data["n"]})')
    left_ax.set_title('Released answers and abstentions', pad=16)
    left_ax.tick_params(axis='y', length=0)
    left_ax.spines[['top', 'right', 'left']].set_visible(False)
    mean = data['paired_utility_difference']
    lo, hi = data['cluster_bootstrap_95']
    right_ax.axvline(0, color='#777777', linestyle='--', linewidth=1)
    right_ax.errorbar(mean, .55, xerr=[[mean-lo], [hi-mean]], fmt='o',
                      color='#2878B5', capsize=7, markersize=8)
    right_ax.set_xlim(min(-.04, lo-.06), max(.04, hi+.06))
    right_ax.set_ylim(0, 1)
    right_ax.set_yticks([])
    right_ax.spines[['top', 'right', 'left']].set_visible(False)
    right_ax.set_xlabel('Gate minus baseline: mean utility')
    right_ax.set_title('Paired utility difference', pad=16)
    right_ax.text(.5, .85, f'{mean:+.3f}  [95% CI {lo:+.3f}, {hi:+.3f}]',
                  transform=right_ax.transAxes, ha='center', fontsize=11)
    right_ax.text(.5, .12,
        f'Correct-answer retention: {data["correct_decisive_retained"]}/'
        f'{data["correct_decisive_baseline"]} ({data["correct_decisive_retention"]:.1%})\n'
        f'Predeclared screen: {data["screen"]}',
        transform=right_ax.transAxes, ha='center', fontsize=10)
    fig.suptitle('EXP-057: Independent complete-evidence agreement gate', fontsize=14, y=.98)
    handles, labels = left_ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc='lower center', bbox_to_anchor=(.5, .105),
               ncol=3, frameon=False)
    fig.text(.5, .035,
        'Utility: correct decisive +1, wrong decisive -1, INSUFFICIENT 0. '
        'CI: 10,000 paired question-cluster bootstrap samples.\n'
        'Gold labels describe supplied evidence; abstention can match a Neutral gold label. '
        'This is not a general hallucination-rate estimate.',
        ha='center', fontsize=8.6, color='#444444')
    fig.subplots_adjust(left=.15, right=.98, top=.84, bottom=.27, wspace=.38)
    for suffix in ('png', 'pdf'):
        path = Path('results/figures/exp057_healthver_transfer.'+suffix)
        if path.exists():
            raise FileExistsError(path)
        fig.savefig(path, dpi=180, facecolor='white')
        print(path)
    plt.close(fig)


if __name__ == '__main__':
    main()
