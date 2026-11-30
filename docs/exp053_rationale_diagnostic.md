# EXP-053 paired rationale disagreement review

This is a **post-run, non-independent qualitative review** of the seven
evidence cases where ordinary decoding cited an annotated single-sentence
SciFact rationale and finite-choice decoding cited a different sentence in
the same pinned abstract. It generated no new model output and does not
change the predeclared EXP-053 score. Interpretations below are hypotheses
from reading the claim, cited sentences and SciFact annotations; they are not
new gold labels or an independent expert adjudication.

| Case | Ordinary choice | Finite-choice choice | Review note |
|---|---|---|---|
| E053-203 | 9558539:1 | 9558539:0 | The ordinary sentence explicitly states CD44v6 expression and metastatic function. The finite-choice sentence is background on cancer stem cells and does not mention CD44v6. |
| E053-846 | 22696649:4 | 22696649:2 | The ordinary sentence directly connects large microbes to increased IL-1β. The finite-choice sentence discusses size-dependent ROS and IL-1β more generally; it does not isolate the large-particle condition. |
| E053-9 | 44265107:15 | 44265107:10 | The ordinary sentence states the 32% discontinuation policy. The finite-choice sentence states 56% acceptance of methadone maintenance, which does not determine the 32% figure. Both model labels were CONTRADICT, while SciFact labels this claim SUPPORT. |
| E053-505 | 22703082:1 | 22703082:2 | The ordinary sentence names H. pylori, AID expression and NF-κB activation together. The finite-choice sentence links AID upregulation to TP53 changes but omits the full NF-κB mechanism in the claim. |
| E053-548 | 18199839:11 | 18199839:1 | The ordinary sentence connects IL6R pathways to coronary heart disease. The finite-choice sentence states IL6R signaling propagates inflammation, a relevant mechanism without the disease outcome. |
| E053-32 | 12428497:8 | 12428497:4 | The ordinary sentence explicitly connects GAVI eligibility to accelerated Hib vaccine decisions. The finite-choice sentence says GAVI support sped the decision and may also be relevant, but eligibility and receipt of support are not identical. Both model labels were SUPPORT, while SciFact labels the negated claim CONTRADICT. |
| E053-119 | 14606752:6 | 14606752:0 | The ordinary sentence reports that tricyclics reduced migraine attacks. The finite-choice sentence only states the paper's objective. Both model labels were SUPPORT, while SciFact labels the claim CONTRADICT. |

Across these seven pairs, the finite-choice sentence index was earlier in six
cases and later in one. This conditional observation is too small and
selected to establish a general early-index bias. Several ordinary responses
also paired a gold sentence with the wrong label, so rationale hit and full
claim verification must remain separate outcomes. The annotations may omit
other legitimate evidence sentences; no alternative sentence has been
promoted to gold here.

The proximate mechanism worth testing is whether token-prefix constrained
decoding changes the citation choice independently of the label. A candidate
that keeps the ordinary model's own complete JSON object and validates it
symbolically could preserve its evidence selection while enforcing the output
contract. That is a new, post hoc development candidate requiring prospective
evaluation before efficacy claims.
