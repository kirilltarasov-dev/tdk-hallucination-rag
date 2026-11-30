"""Update v11 with completed component studies; retain all historical results."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

SOURCE = Path('deliverables/TDK_Research_Paper_v11_Kirill_Tarasov.docx')
SOURCE_HASH = '803865b9434af3ae44ddd2baaf096f9dc240ed3b30d85e52c7f8be75795a8bbc'
FIGURE = Path('results/figures/exp057_healthver_transfer.png')


def build(output):
    if output.exists():
        raise FileExistsError(output)
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != SOURCE_HASH:
        raise ValueError('Verified v11 input changed')
    for exp in ('054', '056', '057'):
        receipt = json.loads(Path(f'results/raw/exp{exp}/complete.json').read_text())
        for path, expected in receipt['sha256'].items():
            if hashlib.sha256(Path(path).read_bytes()).hexdigest() != expected:
                raise ValueError(f'Completed research artifact changed: {path}')
    result = json.loads(Path('results/processed/exp057_summary.json').read_text())
    assert (result['n'], result['screen'], result['correct_decisive_retained'],
            result['correct_decisive_baseline'], result['wrong_decisive_blocked']) == (
                204, 'NOT_PASS', 20, 56, 24)
    doc = Document(SOURCE)
    original_tables = list(doc.tables)
    original_numeric_tables = [copy.deepcopy(t._tbl) for t in original_tables[1:11]]

    def find(text):
        found = [p for p in doc.paragraphs if p.text == text]
        if len(found) != 1:
            raise ValueError(f'Expected exactly one anchor: {text}')
        return found[0]

    def replace(start, text):
        found = [p for p in doc.paragraphs if p.text.startswith(start)]
        if len(found) != 1:
            raise ValueError(f'Ambiguous replacement: {start}')
        found[0].text = text

    def before(anchor, text='', style=None):
        p = doc.add_paragraph(text, style)
        anchor._p.addprevious(p._p)
        p.paragraph_format.widow_control = True
        return p

    def section(anchor, title, paragraphs):
        before(anchor, title, 'Heading 2')
        for text in paragraphs:
            before(anchor, text)

    def table(anchor, caption, rows, widths):
        p = before(anchor, caption)
        p.paragraph_format.keep_with_next = True
        for run in p.runs:
            run.bold = True
        t = doc.add_table(rows=0, cols=len(widths))
        t.autofit = False
        for col, width in zip(t.columns, widths):
            col.width = Cm(width)
        borders = OxmlElement('w:tblBorders')
        for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            child = OxmlElement('w:'+edge)
            for key, value in {'val':'single', 'sz':'4', 'color':'D9D9D9'}.items():
                child.set(qn('w:'+key), value)
            borders.append(child)
        t._tbl.tblPr.append(borders)
        for ri, values in enumerate(rows):
            row = t.add_row()
            trpr = row._tr.get_or_add_trPr()
            trpr.append(OxmlElement('w:cantSplit'))
            if ri == 0:
                trpr.append(OxmlElement('w:tblHeader'))
            for ci, (cell, value, width) in enumerate(zip(row.cells, values, widths)):
                cell.width = Cm(width)
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                cell.text = str(value)
                tcpr = cell._tc.get_or_add_tcPr()
                margins = OxmlElement('w:tcMar')
                for side in ('top', 'bottom', 'left', 'right'):
                    el = OxmlElement('w:'+side)
                    el.set(qn('w:w'), '85')
                    el.set(qn('w:type'), 'dxa')
                    margins.append(el)
                tcpr.append(margins)
                if ri == 0:
                    shade = OxmlElement('w:shd')
                    shade.set(qn('w:fill'), 'E7E6E6')
                    tcpr.append(shade)
                for para in cell.paragraphs:
                    para.alignment = WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.CENTER
                    para.paragraph_format.line_spacing = 1.05
                    para.paragraph_format.space_before = Pt(2)
                    para.paragraph_format.space_after = Pt(2)
                    for run in para.runs:
                        run.font.name = 'Times New Roman'
                        run.font.size = Pt(10.5)
                        run.bold = ri == 0
                        run.font.color.rgb = RGBColor(0, 0, 0)
        anchor._p.addprevious(t._tbl)
        return t

    replace('This study evaluates evidence filtering',
        'This study examines whether evidence filtering and verification improve the reliability of a fixed 4-bit Mistral-7B model. Hard filtering damaged a controlled RAG development baseline; restoring the original context repaired the empty-context failures, but broader benefit was not established. A restricted neural-extraction and rule-based verifier subsequently retained only 1 of 77 correct drafts in a frozen five-passage study. To separate formatting from semantic reliability, scientific-claim experiments compared constrained JSON decoding with validated ordinary output: held-out SciFact label agreement was 42/60 versus 41/60, without an established advantage. A separate DeBERTa verifier benefited from full abstract context on a selected training subset. However, a prospectively frozen HealthVer transfer study retained only 20/56 correct decisive Mistral verdicts while blocking 24/25 incorrect ones, failing the predefined 80% retention target. Its paired utility difference was -0.059, with a question-cluster bootstrap 95% interval of [-0.132, +0.017]. The contribution is a reproducible diagnosis of evidence loss, extraction failures and the error-coverage tradeoff, supported by controlled comparisons and an auditable local demonstrator. The results do not establish general hallucination reduction, source credibility or end-to-end retrieval effectiveness.')
    replace('This research examines how a fixed small language model',
        'This research examines how a fixed small language model responds to relevant and noisy external evidence. It measures standard RAG, same-model self-verification and document-level filtering, then evaluates a restricted hybrid combining neural extraction with deterministic rules. Separate scientific-claim studies evaluate constrained outputs and an independently trained neural verifier. Checking consistency with supplied sources is distinguished from establishing factual truth. Actual retrieval over scientific literature and a complete selective verification pipeline remain unevaluated.')
    replace('The experiments establish a question-only baseline',
        'The experiments establish a question-only baseline and a standard-RAG noise curve, diagnose failures at 80% noise and compare filtering policies on paired questions. Fictional event-winner tasks isolate extraction, answer transcription, polarity and source-conflict failures. Scientific-claim studies then separate output-format reliability, evidence context and independent-model agreement. The frozen evaluations retain negative results and measure the loss of correct decisions alongside error removal. A local RAG Red-Team Arena exposes the historical hybrid decisions and their limitations.')

    section(find('3. Methodology'), '2.5 Scientific claim verification', [
        'SciFact pairs scientific claims with research abstracts and annotated evidence rationales [10]. HealthVer provides naturally occurring health-related claims paired with scientific evidence and human support, refutation or neutral labels [11]. These datasets permit evidence-relative classification without an authored event grammar. They do not make supplied-source agreement equivalent to source credibility, and evaluating dataset-provided evidence does not measure retrieval performance.',
        'The independent verifier uses the released DeBERTa-v3-base-mnli-fever-anli checkpoint [12]. Its model card reports training on MultiNLI, FEVER-NLI and ANLI. In this work, it is used without fine-tuning as a separate classifier, rather than a second generation pass of Mistral. A different model can still share training biases or fail on scientific language; model independence alone does not establish a reliable semantic oracle.'])
    replace('The RGB systems comprise a question-only baseline',
        'The RGB systems comprise a question-only baseline (S0), standard RAG with supplied passages (S1), same-model self-verification (S2), and document-level hard filtering or safe fallback (S3). A VERIFY/SKIP router was evaluated on saved drafts, followed by an offline S4 policy simulation. Separate studies evaluate a restricted neuro-symbolic release policy on fictional event-winner tasks, then compact scientific-claim classification and an independent NLI agreement gate. These component studies do not replace the historical S0-S4 comparisons or constitute a completed selective S4 system.')
    row = copy.deepcopy(original_tables[0].rows[-1]._tr)
    original_tables[0]._tbl.append(row)
    for cell, value in zip(original_tables[0].rows[-1].cells, (
            'NLI gate', 'Mistral verdict checked against a separate DeBERTa classifier',
            'SciFact development and HealthVer transfer completed; retention screen failed')):
        cell.text = value
        for p in cell.paragraphs:
            p.paragraph_format.line_spacing = 1.05
            for r in p.runs:r.font.size = Pt(10)
    replace('Exploratory diagnosis, assessor development, and fallback design',
        'Exploratory diagnosis, assessor development and fallback design used RGB at 80% noise. Those results, including paired p-values, are development evidence. The 60%-noise run reused the same questions and is condition transfer. Later counterfactual and fictional studies used new questions or identities. Scientific-claim development used SciFact train; sixty label-blind selected dev claims were evaluated once after freezing the decoding comparison. The subsequent context diagnosis returned to train data, and the independent agreement gate was frozen before a separate HealthVer test evaluation. SciFact dev and HealthVer test are now consumed evaluation data. No independent human reassessment of generated-answer hallucinations was obtained; benchmark annotations and retrospective assistant judgments remain distinct evidence sources.')
    replace('The implemented prototype targets a finite event-winner relation',
        'The restricted event-winner prototype uses explicit event and year constraints. A neural extractor produces typed question and source facts with quoted spans. Its historical checks reject invalid JSON, incompatible types and unverifiable spans after generation; they do not constrain its decoding. The later compact scientific-claim task uses a separate finite-choice constrained decoder, described below. Source-polarity and coverage checks restrict which event-winner relations may support a decision. Valid quotations alone do not establish faithful semantic extraction.')

    section(find('4. Baseline Experiments and Initial Results'),
        '3.9 Scientific evidence and independent verification', [
        'The compact task predicts SUPPORT, CONTRADICT or INSUFFICIENT and, for a decisive prediction, a literal source identifier and evidence index. Ordinary generation and finite-choice generation share the explicit label/null instructions, pinned Mistral revision and 64-token cap. The constrained decoder masks tokens outside the prefixes of enumerated legal JSON objects. The ordinary-output validator accepts a complete valid leading object without altering its field values. Structural validity is measured separately from label agreement and annotated rationale selection.',
        'SciFact train was used for technical development and prompt controls. A frozen comparison evaluated sixty dev claims selected without using their labels or rationales. The independent NLI context study used saved outputs from thirty different train claims. Sentence-only verification and complete-abstract verification were compared on twenty matched eligible cases per generation arm; two distinct abstracts exceeded the 512-token paired-input limit and were excluded before that development control. The arms share data and are not independent replications.',
        'The separate verifier is pinned to revision 6f5cf0a2b59cabb106aca4c287eed12e357e90eb. It classifies a complete evidence premise and claim hypothesis using argmax over entailment, neutral and contradiction. Execution used CPU, four threads and float16 forward computation; probabilities were logged using float64 softmax. A decisive Mistral verdict is released only if the mapped NLI label agrees. Otherwise the gate returns INSUFFICIENT; an existing abstention is never replaced with a new assertion. Literal reference validation and this agreement rule are deterministic checks, not a formal proof of semantic entailment.',
        'External transfer used the pinned official HealthVer test file. A label-blind SHA-256 ordering greedily retained one pair per normalized claim and per normalized evidence passage, yielding 204 pairs across 55 question clusters. Exact normalized overlap with prior SciFact fixtures was excluded. Each entire HealthVer passage was represented as evidence unit zero; the prompt explicitly uses passage rather than sentence wording. Overlength NLI inputs were predeclared to abstain and remain in the denominator, although none occurred. This is a selected supplied-evidence subset, not an official complete-test result.',
        'For HealthVer, selective utility is +1 for a correct decisive verdict, -1 for a wrong decisive verdict and zero for INSUFFICIENT, even when Neutral is the gold label. The gate-minus-baseline mean uses all 204 pairs. A paired percentile bootstrap resamples question clusters 10,000 times with seed 57019. The predeclared positive screen requires at least 80% retention of correct decisive baseline verdicts, positive mean utility difference and a positive lower 95% bootstrap endpoint. Invalid generation, insufficient clusters or no correct decisive baseline yields an inconclusive screen. Three-way label accuracy, released-answer error and coverage are reported separately.'])

    anchor = find('6. Discussion and Limitations')
    section(anchor, '5.14 Target coverage and a rule only comparator', [
        'A separate thirty-question development study compared the full-source neural guard, a target-complete variant and direct parsing of the authored source grammar on shared drafts and extractions. Of thirteen correct standard-RAG drafts, the policies retained one, four and ten respectively. Ten of thirty neural extractions failed schema or provenance validation; six of these failures occurred on correct drafts. The targeted correction therefore exposed a remaining extraction bottleneck rather than resolving the coverage problem.',
        'The target-complete variant released four of five false-source controls and the rule-only comparator released all five. These controls show that agreement with a finite source representation does not establish source truth. Direct parsing performed better within the authored grammar, but this does not imply superiority on unrestricted scientific language. The study was development diagnosis, not a replacement for the failed frozen five-passage evaluation.'])
    section(anchor, '5.15 Constrained outputs and scientific label agreement', [
        'Initial constrained-decoding integrations encountered runtime failures that were preserved separately from completed scientific comparisons. A one-call integration gate then succeeded. An early sixty-case SciFact train comparison lacked exact enum/null instructions in the ordinary prompt, so its structural difference was confounded. A corrected thirty-case train control preceded the held-out comparison; neither development comparison is used as independent evidence of semantic superiority.',
        'The frozen sixty-claim SciFact dev comparison completed 120 calls. Native ordinary output was schema-valid in 59/60 cases. The predeclared prefix validator recovered the sole remaining output without changing its label or citation, yielding 60/60 valid outputs in both evaluated policies. Table 12 separates structural acceptance, class decisions and rationale selection.'])
    table(anchor, 'Table 12. One-time SciFact dev comparison. Ordinary columns reuse the same sixty calls.',
        [['Measure','Native ordinary','Validated ordinary','Finite choice'],
         ['Schema-valid output','59/60','60/60','60/60'],
         ['Label agreement','40/60','41/60','42/60'],
         ['Annotated sentence hit','25/35','25/35','24/35'],
         ['CONTRADICT agreement','2/14','2/14','2/14']], [6.0,3.1,3.3,3.6])
    before(anchor, 'Validated ordinary and finite-choice output had one and two exclusively correct labels respectively; the exact two-sided paired test gave p = 1.0. This does not establish superiority or equivalence. Both policies made identical predictions on the fourteen gold contradictions: eight SUPPORT, four INSUFFICIENT and two CONTRADICT. Reliable JSON syntax therefore did not establish reliable polarity reasoning. The dev split was not reused for later tuning.')
    section(anchor, '5.16 Complete context for the independent verifier', [
        'Sentence-level NLI on the thirty saved train cases blocked all ten wrong decisive finite-choice Mistral verdicts but retained only two of twelve correct ones. All thirty-four distinct sentence calls completed; aggregation initially failed because float16 probability sums exceeded an overly strict tolerance. A separately recorded offline recovery recomputed probabilities from unchanged logits, with no altered labels or new inference. The original failure and raw records remain available.',
        'A controlled full-abstract comparison then made twenty-one NLI calls using the same checkpoint and decision rule. On twenty matched primary cases, sentence gating retained 2/11 correct Mistral verdicts and blocked 9/9 wrong ones. Full-abstract gating retained 8/11 and blocked 8/9: six correct decisions were restored and one wrong release appeared. The ordinary secondary arm retained 8/11 but blocked 7/9. Two overlength abstracts were excluded before inference; arms overlap and do not represent independent confirmations.',
        'This train-only control supports missing context as a cause of some lost decisions. Complete context also increased wrong releases, and an abstract-level verdict does not validate the cited sentence in isolation. No superiority threshold was declared for this diagnostic comparison. The complete-evidence policy therefore required a separate prospective external evaluation.'])
    section(anchor, '5.17 External transfer to health claims', [
        'The frozen HealthVer study completed 204 Mistral calls and 204 independent NLI passes without retry, truncation or invalid JSON output. The selected gold distribution was 79 SUPPORT, 51 CONTRADICT and 74 INSUFFICIENT. Table 13 reports all selected pairs; NLI alone is a prespecified diagnostic rather than the primary comparison.'])
    policies = result['policies']
    rows = [['Outcome, n = 204','Mistral','Agreement gate','NLI alone']]
    for key, label in [('correct_decisive','Correct decisive'),('wrong_decisive','Wrong decisive'),
                       ('insufficient','INSUFFICIENT'),('correct_labels','All label agreements')]:
        rows.append([label]+[policies[k][key] for k in ('baseline','gate','nli')])
    rows += [['Decisive coverage']+[f'{policies[k]["coverage"]:.2%}' for k in ('baseline','gate','nli')],
             ['Mean selective utility']+[f'{policies[k]["mean_utility"]:.5f}' for k in ('baseline','gate','nli')]]
    table(anchor, 'Table 13. Frozen HealthVer transfer outcomes. Neutral label agreement is distinct from decisive-answer utility.', rows, [6.4,3.2,3.2,3.2])
    before(anchor, 'The gate blocked 24/25 incorrect decisive verdicts but retained only 20/56 correct ones (35.7%), below the fixed 80% requirement. It withheld 36 correct decisions while removing 24 incorrect ones. The full-sample paired utility difference was -12/204 = -0.05882, with a question-cluster bootstrap 95% interval of [-0.13171, +0.01734]. The retention failure determines NOT_PASS. The interval does not establish a population utility increase or decrease.')
    p = before(anchor)
    p.paragraph_format.keep_with_next = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    shape = run.add_picture(str(FIGURE), width=Cm(16))
    shape._inline.docPr.set('descr', 'HealthVer outcomes and utility interval: the gate retains 20 of 56 correct decisions and fails the 80 percent screen.')
    cap = before(anchor, 'Figure 3. HealthVer counts and paired utility uncertainty. The agreement gate releases fewer wrong answers but also far fewer correct answers. NLI alone is diagnostic. The interval resamples the 55 question clusters; correctness is relative to supplied-evidence labels.')
    cap.paragraph_format.line_spacing = 1.05
    for r in cap.runs:r.font.size = Pt(10)
    before(anchor, 'A post-result ledger audit found that 34 of the 36 lost correct decisions received a neutral NLI label and two received CONTRADICT. The standalone verifier produced 161/204 INSUFFICIENT predictions and 98/204 label agreements, versus 114/204 for Mistral. This does not support treating the checkpoint as a stronger scientific-domain oracle. Training-domain mismatch, annotation differences and reasoning difficulty remain possible explanations rather than isolated causal findings.')
    before(anchor, 'The observed error fraction among released verdicts fell from 25/81 (30.9%) to 1/21 (4.8%), while decisive coverage fell from 39.7% to 10.3%. Mistral calls consumed 49,368 input and 4,776 output tokens in 114.814 seconds; NLI consumed 14,015 paired tokens in 27.732 seconds. Total model phases including loading took 144.743 seconds. Peak MLX process allocation was 4.708 GB, and cumulative process RSS was approximately 5.000 GB; neither is isolated incremental verifier memory. No computational-efficiency benefit is claimed.')

    replace('The full-source guard itself recognizes the authored sentence grammar.',
        'The full-source guard recognizes the authored sentence grammar. The subsequent rule-only development comparator retained ten of thirteen correct drafts, compared with four for the target-complete neural variant. This supports an extraction bottleneck within that finite domain, without proving that direct parsing generalizes. On natural scientific text, constrained JSON removed structural failures but did not establish a semantic advantage; independent NLI agreement again lost many correct decisions. These distinct studies converge on the need to report retained usefulness alongside error removal, without pooling their denominators or treating them as independent replications of one end-to-end system.')
    before(find('6.1 Local RAG Red-Team Arena'), 'The HealthVer transfer is a one-shot selected-subset evaluation using existing benchmark annotations, not a human audit of generated-answer hallucinations. Exact duplicate claims and evidence were removed, but semantic near-duplicates, cross-question dependence and model pretraining exposure remain possible. The complete-passage input adaptation also differs from SciFact sentence selection. Both consumed evaluation splits must remain unavailable for tuning presented as fresh confirmation. The agreement gate establishes neither source credibility nor a general neuro-symbolic reasoning capability.')
    before(find('7. Conclusion and Next Steps'), 'The scientific-claim experiments are currently research components with saved evidence and decisions. They have not been integrated into the Arena as a validated scientific-literature assistant. A future display should distinguish benchmark-supported labels, model disagreement and abstention, and should retain the source passage needed to interpret a complete-evidence verdict.')
    replace('The experiments show that additional validation can remove useful evidence',
        'The experiments show that additional validation can remove useful evidence and withhold correct decisions. Empty-context fallback repaired a specific filtering failure in development, but broader benefit was not established. The restricted hybrid failed its larger frozen evaluation, retaining only 1/77 correct drafts. On scientific claims, constrained decoding achieved structural reliability without an established label advantage, and full abstract context restored some correct NLI-gated decisions in development. The external HealthVer test retained only 20/56 correct decisive answers while blocking 24/25 wrong ones, failing the joint feasibility criterion. The measured contribution is a reproducible account of these failure mechanisms and their coverage costs. General hallucination reduction, source credibility and end-to-end scientific retrieval effectiveness remain unestablished.')
    replace('RQ3 — Partially answered:',
        'RQ3 — Partially answered: safe fallback repaired a specific development failure, and complete context restored six correct decisions in a matched train-only NLI control. Neither result established broad benefit. The frozen five-passage and external HealthVer agreement-gate studies failed their correct-answer retention criteria. Valid JSON and fewer released errors therefore cannot be treated as demonstrated overall reliability improvements.')
    replace('The fixed 240-question study is complete.',
        'The five-passage evaluation, rule-only development comparison, constrained-output study and independent NLI transfer are complete. The present agreement-gate validation cycle ends with a failed retention criterion. Future methods need separate development and genuinely fresh evaluation; changing thresholds or prompts on the consumed SciFact dev or HealthVer test sets would not provide independent confirmation. A stronger scientific-domain verifier or a different treatment of disagreement is a research hypothesis requiring evaluation, not an established correction.')
    replace('No independent human review was obtained for the completed fictional studies;',
        'No independent human review was obtained for the generated-answer semantic analyses. A distinct neural verifier is now implemented and measured as a component, but integration with the historical S3 assessor or the Arena is incomplete. Actual scientific-literature retrieval, broader symbolic reasoning and source-credibility handling remain open. The demonstrator still requires a final five-passage collection, venue and phone-access checks, audience evaluation and a video. These tasks and a broader literature synthesis remain necessary before final submission; local software checks do not close them.')

    refs = find('Appendix A. Experimental provenance')
    for text in [
        '[10] D. Wadden, S. Lin, K. Lo, L. L. Wang, M. van Zuylen, A. Cohan, and H. Hajishirzi, “Fact or Fiction: Verifying Scientific Claims,” Proceedings of EMNLP, pp. 7534–7550, 2020. doi: 10.18653/v1/2020.emnlp-main.609.',
        '[11] M. Sarrouti, A. Ben Abacha, Y. Mrabet, and D. Demner-Fushman, “Evidence-based Fact-Checking of Health-related Claims,” Findings of EMNLP, pp. 3499–3512, 2021. doi: 10.18653/v1/2021.findings-emnlp.297.',
        '[12] M. Laurer, “DeBERTa-v3-base-mnli-fever-anli,” Hugging Face model card, revision 6f5cf0a2b59cabb106aca4c287eed12e357e90eb. Available: https://huggingface.co/MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli. Accessed: November 30, 2026.']:
        p = before(refs, text)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(6)
        for r in p.runs:r.font.size = Pt(10.5)
    provenance = original_tables[11]
    for identifier, description in [
        ('EXP-047/048', 'Target coverage and rule-only development; no efficacy confirmation'),
        ('EXP-049–053', 'Constrained decoder integration, preserved failures and train prompt controls'),
        ('EXP-054', 'Frozen SciFact dev comparison; no established semantic decoding advantage'),
        ('EXP-055/056', 'Separate NLI and matched train context study; original aggregation failure retained'),
        ('EXP-057', 'Frozen HealthVer transfer; 204 pairs, 408 calls; retention screen NOT_PASS')]:
        row = copy.deepcopy(provenance.rows[-1]._tr)
        provenance._tbl.append(row)
        for cell, value in zip(provenance.rows[-1].cells, (identifier, description)):
            cell.text = value
            for p in cell.paragraphs:
                p.paragraph_format.line_spacing = 1.05
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.space_before = Pt(2)
                for r in p.runs:r.font.size = Pt(9.5)
    anchor = find('Appendix C. Exact application prompts')
    before(anchor, 'SciFact contains 5,183 abstracts, 809 train claims and 300 dev claims; sixty dev claims were evaluated once. The HealthVer source manifest pins the authors’ test CSV; 204 of 1,823 pairs were selected without labels. Both evaluated subsets are spent. Manifests retain source URLs, revisions and licences. HealthVer and SciFact claims/annotations are CC BY 4.0; SciFact abstracts retain S2ORC ODC-By 1.0 licensing.')
    table(anchor, 'Table B2. Scientific-claim source files. SHA-256 identifies the original downloaded bytes.',
        [['File and evaluated role','SHA-256'],
         ['SciFact data.tar.gz\nTrain development; one-time dev evaluation',
          '11c621288d41ac144d29b13b0f8503b3820b\n7d6e8b1f6ff24dff335c196d76be'],
         ['HealthVer healthver_test.csv\nOne-time selected external transfer',
          'cf457d2dcddd7a736408082d0037527884f\n7ca3bda06729e1da5ec9e3b135819']], [6.2,9.8])

    # Keep exact substantive templates; all 17 historical templates remain in
    # the public catalog and previous manuscript. This limits appendix growth.
    own = find('Own Contribution')
    elem = anchor._p.getnext()
    while elem is not own._p:
        following = elem.getnext()
        elem.getparent().remove(elem)
        elem = following
    p = before(own, 'The following exact templates cover the reported generation, filtering, routing and current verification paths. Placeholders are substituted at run time; line wrapping is presentational. Earlier probes, superseded extraction instructions, annotation prompts and Arena attack proposals remain in the public repository catalog docs/prompt_catalog.md and the prior manuscript. They are not silently replaced in the archived experiments. The newer scientific-claim prompts are included below; the NLI classifier receives a tokenizer-encoded premise/hypothesis pair and has no language instruction prompt.')
    p.paragraph_format.line_spacing = 1.05
    for r in p.runs:r.font.size = Pt(10.5)
    catalog = json.loads(Path('docs/prompt_catalog_2026-11-26.json').read_text())
    entries = [catalog['entries'][i] for i in (0,1,2,3,6,8,9,11,12,13)]
    current = json.loads(Path('docs/tdk_v12_current_prompts.json').read_text())
    entries += [dict(title='Scientific claim explicit output prompt',
        note='SciFact ordinary and finite-choice arms share this text. Repeat the final evidence line for every source sentence.', text=current['scifact']),
        dict(title='HealthVer complete passage prompt',
        note='Frozen external transfer adapter; index zero denotes the complete supplied passage.', text=current['healthver'])]
    for i, entry in enumerate(entries, 1):
        p = before(own, f'C{i}. {entry["title"]}')
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = Pt(12)
        for r in p.runs:r.bold = True;r.font.size = Pt(10.5)
        p = before(own, entry['note'])
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.line_spacing = Pt(11)
        p.paragraph_format.space_after = Pt(3)
        for r in p.runs:r.italic = True;r.font.size = Pt(9.5)
        for line in entry['text'].split('\n'):
            p = before(own, line)
            p.paragraph_format.line_spacing = Pt(10.5 if line else 2)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            for r in p.runs:r.font.size = Pt(9.5)
    before(find('Róbert Lakatos supervised the research and reviewed the manuscript. RGB, Mistral and dependencies are external inputs. Retrospective assistant labels lack independent human validation.'),
        '5. I implemented compact constrained outputs and a separate NLI verifier, compared sentence and complete-source inputs, and evaluated a prospectively frozen external transfer with explicit retention and utility criteria. I preserved the failed criteria and distinguished benchmark labels from validated hallucination measurements.')
    replace('Róbert Lakatos supervised the research and reviewed the manuscript.',
        'Róbert Lakatos supervised the research and reviewed the manuscript. RGB, SciFact, HealthVer, Mistral, the released DeBERTa checkpoint and software dependencies are external inputs. Retrospective assistant labels lack independent human validation.')

    # Refresh the static contents; page numbers are materialized after rendering.
    contents, abstract = find('Contents'), find('Abstract')
    elem = contents._p.getnext()
    while elem is not abstract._p:
        following = elem.getnext()
        elem.getparent().remove(elem)
        elem = following
    headings = [p for p in doc.paragraphs if p.style.name in ('Heading 1','Heading 2') and p.text != 'Contents']
    for h in headings:
        p = before(abstract, h.text+'\t0')
        p.paragraph_format.line_spacing = 1
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.left_indent = Cm(.35 if h.style.name == 'Heading 2' else 0)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(15.7), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        for r in p.runs:r.font.size = Pt(9.5);r.bold = h.style.name == 'Heading 1'
    # Preserve the actual historical numeric tables byte-for-byte in OOXML.
    from lxml import etree
    for before_xml, current_table in zip(original_numeric_tables, original_tables[1:11]):
        assert etree.tostring(before_xml) == etree.tostring(copy.deepcopy(current_table._tbl))
    doc.core_properties.subject = 'TDK research manuscript with completed scientific claim and independent verifier studies'
    doc.save(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--pages', type=Path)
    args = parser.parse_args()
    if args.pages:
        from update_tdk_v9 import update_pages
        update_pages(args.output, args.pages)
    else:
        build(args.output)
    print(args.output)
