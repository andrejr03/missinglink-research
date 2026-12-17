# MissingLink

### Can a probe follow a superficial cue and still track its target?

**André Ramos** · Undergraduate Researcher, Artificial Intelligence and Data Science<br>
Universidade da Beira Interior, Portugal

[**Read the paper (PDF, 12 pages)**](docs/research/MISSINGLINK_RESEARCH_MANUSCRIPT_v1.1.pdf) · [Video and transcript](#three-minute-video) · [Research Explorer](#explore-the-results) · [Reproduce the numbers](#reproduce-the-numbers)

*Exploratory research. Not peer reviewed.* [Limitations](docs/LIMITATIONS.md) · [Contributions](CONTRIBUTIONS.md)

---

## The question

A **linear probe** is a small classifier that reads a language model's internal activations. When it succeeds, it is tempting to conclude that the model represents the property being read. But a probe learns from its own training data. If an irrelevant cue tends to accompany the right label there, the probe can follow the cue instead.

MissingLink asks how that failure unfolds: can sensitivity to a cue rise substantially *without* immediately destroying the probe's ability to recognise the intended property? If the two can come apart, a probe can pass its usual test and still be steered by something irrelevant.

## The finding

**They can come apart.** The intended property is whether a set of price facts determines the price of an item, which can be decided exactly. The cue is a wording edit that never changes the answer. Only one thing varied: how often the edit agreed with the label in the probe's training data.

| Agreement in training | Whole-edit effect on ranking, θ | Same-level target ranking (chance 0.5) |
| --- | ---: | ---: |
| 50 %, balanced | reference | 0.698 |
| 75 %, partial | **0.642** | **0.679** |
| 100 %, perfect | 1.006 | 0.513 |

At 75 % agreement, the cue strongly affected cross-edit comparisons and same-level target ranking stayed close to the balanced result. At 100 %, same-level ranking fell close to chance.

![Cue sensitivity against target discrimination for three training conditions. From 50 to 75 percent agreement the effect of the cue rises to 0.642 while target discrimination moves from 0.698 to 0.679. At 100 percent the values are 1.006 and 0.513.](docs/research/figures/v1.1/figure2_cue_and_target.svg)

Two results limit what this means:

- **The text alone produces the same pattern.** A control that only counts item-name pairs in the prompt, and never sees the model, reproduced the positive effects. They are not evidence of reasoning.
- **The probes transferred weakly.** On two structurally harder problem families they ranked the target at or close to chance.

<a id="three-minute-video"></a>

## Three-minute video

[![Video thumbnail. Can a probe follow a cue and still track its target? Target discrimination is 0.70, 0.68 and 0.51 at 50, 75 and 100 percent agreement.](docs/media/MISSINGLINK-RESEARCH-VIDEO-v1.1-THUMBNAIL.png)](https://youtu.be/SD1DQu4Bn-Y)

**[Watch on YouTube](https://youtu.be/SD1DQu4Bn-Y)** · [Transcript](docs/media/MISSINGLINK-VIDEO-SCRIPT-v1.1.md) · [English captions](docs/media/MISSINGLINK-RESEARCH-VIDEO-v1.1.srt)

The narration is synthetic.

## A correct answer can rest on an impossible proof

In a second study, two language models judged 256 of these problems and had to *prove* each answer. Both classified all sampled prompts correctly under their respective presentation conditions. Exact arithmetic then exposed one invalid proof and one citation of a fact that does not exist.

![Item Q153. The evaluator's two price lists leave out the pen. The stated fact that the pin costs 8 dollars more than the pen forces the pen's price to minus 7 and minus 6 dollars, which the problem rules out. A valid completion exists from 29 dollars.](docs/research/figures/v1.1/figure8_invalid_witness.svg)

The answer "No" was right. The proof was not: it forces the pen to cost less than nothing. The model's stated confidence gave no warning. This study compares answers with their evidence in the sample. Evaluator B saw 224 of 256 prompts in altered form. See the [Study B limitations](docs/LIMITATIONS.md#study-b).

## Explore the results

The Research Explorer is a local, read-only companion to the paper. Solve the price problems, compare the training conditions, test the invalid proof and trace any number to its source file. It runs no language model and works offline once installed.

```sh
cd explorer
uv sync --locked --python 3.12
uv run --locked streamlit run app.py
```

Then open http://127.0.0.1:8501. It needs [uv](https://docs.astral.sh/uv/). The [user guide](docs/research/MISSINGLINK_RESEARCH_EXPLORER_USER_GUIDE_v1.1.md) has a five-minute route.

[![The Research Explorer's opening page, with the question, the main finding and two charts](docs/assets/explorer/v1.1/01-research-overview.png)](docs/research/MISSINGLINK_RESEARCH_EXPLORER_USER_GUIDE_v1.1.md)

## Reproduce the numbers

The headline results can be recalculated from stored probe scores in a few seconds, with Python 3.10 or later and no other package. No language model is run.

```sh
python3 replay/replay.py
python3 replay/study_b.py
```

The first command rebuilds every ranking from the scores and compares 55 values with the published ones. The second checks all 512 evaluator answers and proofs against the problems themselves. Both refuse altered input. [REPRODUCE.md](REPRODUCE.md) also covers the intervals, the figures and the full experiment.

## How the study works

1. **An exact target.** "The boot costs 60 dollars. The bike costs 8 dollars more than the boot." The bike's price is determined. Remove a link and it may not be. Prompt labels were verified by exact solvers and an independently implemented parser.
2. **Matched edits.** Each problem appears in several wordings that change a sentence about unrelated items, by as little as one token. The answer never changes.
3. **A controlled association.** Probes were trained on activations of Qwen2.5-1.5B-Instruct with 0, 50, 75 or 100 % agreement between edit and label, over 20 independent training sets.
4. **Separate measures.** Target recognition is measured with the edit held fixed, and cue sensitivity across the edit. Score shifts are reported beside both.

The data comprise 59,136 prompts from 5,952 problems. See [methods](docs/METHODS.md), [limitations](docs/LIMITATIONS.md) and [provenance](docs/PROVENANCE.md).

## What it does not show

One small model, synthetic problems and linear probes only. The study edits prompts, not internal activations, so it does not identify what the model causally uses. It measured four agreement levels and locates no threshold. That training correlation affects probes was already known, most directly from [Klein (2026)](https://arxiv.org/abs/2611.07805). This work replicates that effect and extends it to exact labels, one- and two-token edits, text-only controls and harder structures.

## Repository

| Path | Contents |
| --- | --- |
| [`docs/research/`](docs/research/) | Paper, figures and Explorer guide |
| [`results/`](results/) | Result files of both studies |
| [`replay/`](replay/) | Recalculation without a language model |
| [`experiment/`](experiment/) | Prompt generator, solver, probes and evaluation |
| [`explorer/`](explorer/) | Interactive companion |
| [`paper/`](paper/) | Builds the paper and figures from the result files |

## Author, credit and citation

André Ramos is the author of this study and takes responsibility for its scientific content and interpretation. AI systems contributed substantially to the experimental design, software implementation and execution, data analysis, literature review and manuscript preparation. A project coordinator commissioned and ran the AI-assisted research sessions. The affiliation identifies the author’s academic institution and does not imply institutional sponsorship, supervision or endorsement. See [CONTRIBUTIONS.md](CONTRIBUTIONS.md) for role details.

To cite this work, use [CITATION.cff](CITATION.cff). Original material is under the [MIT License](LICENSE). [LICENSES.md](LICENSES.md) covers third-party components.
