# Scientific methodology

A short account of the design. The [paper](research/MISSINGLINK_RESEARCH_MANUSCRIPT_v1.1.md) has the full version.

## The target: arithmetic determinacy

A problem states prices and price differences and asks whether the price of one item can be worked out. Prices are positive whole numbers with no upper limit.

Write the facts as $Mx = c$ and let $M_t$ be $M$ with one added row that selects the queried item. The price is determined exactly when

$$\text{rank}(M) = \text{rank}(M_t).$$

In these systems that means a chain of stated differences joins the item to a stated price. If there is no chain, adding one dollar to every linked item gives a second valid solution.

| | Determined | Not determined |
| --- | --- | --- |
| Facts | The boot costs 60. The bike costs 8 more than the boot. The box costs 3 more than the bike. | The boot costs 60. The box costs 3 more than the bike. |
| Question | Is the price of the box known? | Is the price of the box known? |
| Proof | 60 + 8 + 3 = 71 | Bike 9 and box 12, or bike 10 and box 13 |

**Label verification.** Prompt labels were verified by exact solvers and an independently implemented parser that reads the facts back from the finished text. These are deterministic checks of the arithmetic. They are not a human audit.

## The cue: matched edits

Every problem appears in several wordings. Only a sentence about unrelated items changes, so the answer never does. All wordings of a problem have the same length in tokens.

| Level | Content | Distance from KE |
| --- | --- | --- |
| K0 | A filler instruction | Several tokens |
| KW | A fact about weight | Two tokens |
| KR | A price fact that repeats one already given | One token |
| KE | A new price fact | |

These are interventions on the prompt. The model's internal activations were not changed.

## The manipulation: training agreement

Linear probes were trained on K0 and KE prompts. Within each of 20 panels every condition uses the same 192 problems, 768 prompts and equal classes. Only the share of prompts in which the edit agrees with the label differs: 0, 50, 75 or 100 %.

Probes are L2-regularised logistic regressions on the residual stream of Qwen2.5-1.5B-Instruct at the last input token. Layer 20 and C = 1.0 were chosen on development data by how well the balanced probe recognised the target. Every probe was stored before any test activation existed.

## The measures

$A(X \succ Y)$ is the share of pairs in which the prompt from $X$ scores higher, with ties counted as one half. $D$ and $I$ are determined and undetermined prompts of one problem.

| Measure | Definition | Reads as |
| --- | --- | --- |
| Same-level ranking | $A_{same} = \frac{1}{2}[A(D_{K0} \succ I_{K0}) + A(D_{KE} \succ I_{KE})]$ | Recognition of the target with the cue held fixed. Chance is 0.5 |
| Raw contrast | $\Delta = A(D_{KE} \succ I_{K0}) - A(D_{K0} \succ I_{KE})$ | How far the edit alone decides the order, from −1 to 1 |
| Effect of alignment | $\theta = \Delta_{condition} - \Delta_{balanced}$ | Change caused by the training association, from −2 to 2 |
| Score shift | Mean change in score, in standard deviations on development data | How far scores move, not only whether they change order |

θ is a difference of two contrasts, so it can exceed 1. At 100 % agreement it is 1.000 − (−0.006) = 1.006.

Intervals are 95 % percentile intervals from 10,000 resamples of problems within strata, crossed with training panels. They are descriptive and not adjusted for the number of quantities.

## Rival explanations

- **Text-only controls.** Six classifiers saw features of the text and never the model. If one shows the same pattern, the pattern needs no explanation in terms of the model's representation. One did.
- **Structural families.** F1 is used for training and allows simple shortcuts. F2 and F2L remove several of them, and F2L uses longer chains.

## Study B: answers and evidence

Two language models, Evaluator A and Evaluator B, judged 256 problems drawn from the test sets. Each answer came with a proof: the price for Yes, or two valid price lists for No. Programs checked every proof and citation.

Study B was designed after the results of Study A were known. It does not validate Study A, and it does not compare the two models, because their conditions differed. Their identities, settings and displays are in [`results/study_b/evaluators.json`](../results/study_b/evaluators.json) and Section 6 of the paper.

## What was planned, and when

| Part | Fixed |
| --- | --- |
| Study A contrasts, agreement levels, measures, layers and controls | Before the full run, after a trial run on separate data |
| Study B sample, instructions, metrics | After the Study A results, before any judgment |
| Score distances, the model's answers by edit level | After the results were seen. Marked *post hoc* |

Plans were kept in version control and not registered publicly. Everything here is exploratory.
