# Cue Sensitivity and Target Discrimination in Linear Probes of Arithmetic Determinacy

André Ramos

Undergraduate Researcher, Artificial Intelligence and Data Science<br>Universidade da Beira Interior, Portugal<br>[[status]]

## Abstract

A linear probe can appear to measure a property of a language model while it follows an unrelated cue that happened to accompany that property in the probe's training data. We ask whether sensitivity to such a cue can increase substantially without immediately destroying the probe's ability to discriminate the intended property. The property is arithmetic determinacy: whether a set of price facts fixes the price of a queried item. Its labels are exact, and a prompt can be edited by one or two tokens without changing its answer. We trained linear probes on hidden states of Qwen2.5-1.5B-Instruct and varied only how often an irrelevant edit agreed with the label. Relative to balanced training (50 % agreement), training at 75 % agreement raised the effect of the edit on ranking to θ = {{f|A|XPL_TEST_F1>partial_vs_decorrelated>KE/K0>theta>mean|3}}, while discrimination of the target with the edit held fixed moved only from {{f|A|XPL_TEST_F1>a_same>decorrelated>mean|3}} to {{f|A|XPL_TEST_F1>a_same>partial>mean|3}} (chance 0.5). At 100 % agreement the effect was {{f|A|XPL_TEST_F1>probe>KE/K0>theta>mean|3}} and discrimination fell close to chance, at {{f|A|XPL_TEST_F1>a_same>aligned>mean|3}}. Cue sensitivity increased before same-level target discrimination approached chance in this setting. Two findings limit the interpretation. A control that sees only counts taken from the text reproduced the positive effects, and no probe ranked determinacy much above chance on two structurally harder problem families. In a second study, two large language models classified all 256 sampled prompts correctly, yet deterministic checks found one invalid proof and one citation of a fact that does not exist. All results are exploratory and concern one small model and one synthetic domain.

## 1. Introduction

A linear probe is a classifier trained on a model's internal activations to predict a property of the input ([Alain and Bengio, 2016](#ref-alain)). When it succeeds, it is tempting to conclude that the model represents the property. The probe, however, learns from a particular training set. If an irrelevant feature of the prompts tends to accompany the property there, the probe can follow that feature instead.

The risk is known. This paper asks a narrower question about how it unfolds:

> Can sensitivity to a superficial cue increase substantially without immediately destroying a linear probe's ability to discriminate the intended property?

The answer matters in practice. If both failed together, an ordinary test of the target would expose a probe that had begun to follow the cue. If they can come apart, a probe can pass that test and still be steered by something irrelevant.

We study the question with *arithmetic determinacy*: do the stated facts fix the price of one item? The property suits the purpose for three reasons. It has an exact definition, so no annotator is needed. It depends on how facts connect, not on any single word. And a prompt can be changed by one or two tokens without changing its answer, which gives a precisely controlled cue.

[Table 1](#tab-headline) and [Figure 2](#fig-2) give the main result. With 75 % agreement between cue and label, the probe responded strongly to the cue and kept nearly all of its target discrimination. With 100 % agreement it responded at the maximum and its discrimination fell close to chance.

<a id="tab-headline"></a>**Table 1.** Main result on 576 held-out problem bases (family F1, whole edit, 20 training panels). Agreement is how often the cue matches the label. Raw Δ is the probe's own ranking contrast (−1 to 1). θ is raw Δ minus that of the balanced probe (−2 to 2), so the balanced probe is the reference. A<sub>same</sub> measures target discrimination with the edit held fixed, where chance is 0.5.

| Agreement in training | Raw contrast Δ | Effect of alignment θ | Target discrimination A<sub>same</sub> |
| --- | ---: | ---: | ---: |
| 50 %, balanced | {{f|A|XPL_TEST_F1>probe>KE/K0>delta_decorrelated>mean|3}} | Reference | {{ci|A|XPL_TEST_F1>a_same>decorrelated|3}} |
| 75 %, partial | {{f|A|XPL_TEST_F1>partial_vs_decorrelated>KE/K0>delta_aligned>mean|3}} | {{ci|A|XPL_TEST_F1>partial_vs_decorrelated>KE/K0>theta|3}} | {{ci|A|XPL_TEST_F1>a_same>partial|3}} |
| 100 %, aligned | {{f|A|XPL_TEST_F1>probe>KE/K0>delta_aligned>mean|3}} | {{ci|A|XPL_TEST_F1>probe>KE/K0>theta|3}} | {{ci|A|XPL_TEST_F1>a_same>aligned|3}} |

That training correlation makes probes sensitive to nuisance attributes is established, most directly by [Klein (2026)](#ref-klein). We replicate that effect for a formally defined target and add four elements: edits matched to one or two tokens; a comparison of partial with perfect agreement on both cue sensitivity and target discrimination; ranking effects reported beside the size of the score movements that produce them; and text-only classifiers and harder problem families that test rival explanations. A second study asks a related question about explicit answers: does a correct classification come with valid evidence?

![Worked example: a determined and an undetermined prompt, and the sentence that the edits change](figures/v1.1/figure1_task_and_edits.svg)

<a id="fig-1"></a>**Figure 1.** The task and the matched edits, from one problem base of the test set. On the left a chain of stated differences joins the box to a stated price. On the right one link is moved and the chain no longer reaches a stated price. The edits change only a sentence about unrelated items. Orange marks the tokens that differ from KE.

## 2. Related work

**What probes measure.** Control tasks separate structure in a representation from what the probe itself can learn ([Hewitt and Liang, 2019](#ref-hewitt)). Models can encode properties that their task does not need ([Ravichander et al., 2021](#ref-ravichander)), and removing a property is one way to test whether it is used ([Elazar et al., 2021](#ref-elazar)). [Belinkov (2022)](#ref-belinkov) reviews these limits. We do not test whether the model uses determinacy.

**Correlated training data.** [Kumar et al. (2022)](#ref-kumar) proved that, under stated assumptions, a probing classifier uses features other than the target even when the target's own features suffice. Klein's study is the closest to ours. It trained probes at target–nuisance agreement of 0.5, 0.7 and 0.9 on natural text and two models of 7 to 9 billion parameters. Sensitivity to the nuisance followed the training data, and decorrelated training removed its systematic part. That study also measured score shifts against placebo edits. Partial correlation, controlled edits and score shifts are therefore not new here. We add exact labels, token-level matching, perfect agreement, fitted text-only controls and structural test families, in a narrower setting of one small model and synthetic prompts.

**Surface evidence.** Probe-based monitors lose accuracy when textual evidence of the target is removed ([Boxo et al., 2025](#ref-boxo)), and perfect probe accuracy for reasoning type falls to chance once format features are regressed out ([Sahoo et al., 2026](#ref-sahoo)). Work on shortcut learning ([Geirhos et al., 2020](#ref-geirhos); [McCoy et al., 2019](#ref-mccoy)), contrast sets ([Gardner et al., 2020](#ref-gardner)) and counterfactually augmented data ([Kaushik et al., 2020](#ref-kaushik)) motivates small controlled edits. Those edits usually change the label. Ours preserve it.

**Solvability of mathematical problems.** [Xiros et al. (2026)](#ref-xiros) and [Zoumpoulidi et al. (2026)](#ref-zoumpoulidi) probe models of 4 to 31 billion parameters for whether a problem is solvable, using hidden states from generated reasoning. Our weak results on harder problems concern a much smaller model, one prompt position and no generated reasoning. They do not contradict those findings.

## 3. Task and matched interventions

### 3.1 Arithmetic determinacy

Each prompt describes a shop. A fact states a price ("The boot costs 60 dollars") or a difference between two prices ("The bike costs 8 dollars more than the boot"). Prices are positive whole numbers with no upper limit. The question asks whether there is enough information to determine the price of one item.

Write the facts as a linear system $M x = c$ over the item prices, and let $M_{t}$ be $M$ with one added row that selects the queried item $t$. The price $x_{t}$ is determined exactly when that row adds no new information:

$$\text{rank}(M) = \text{rank}(M_{t}).$$

For these systems the condition has a simple reading. The price is determined exactly when a chain of stated differences joins the queried item to a stated price. If no chain exists, adding one dollar to every item linked to $t$ keeps every fact true and every price positive, so at least two solutions exist. This also gives a checkable proof of either answer: a price for Yes, or two price lists that satisfy all facts and differ on $t$ for No.

Every problem base supplies four prompts, by crossing a switch in the facts with the choice of queried item. Two are determined and two are not, so neither the switch nor the query alone predicts the label.

### 3.2 Matched edits

The edits concern items that are not connected to the queried item, so they never change the answer ([Figure 1](#fig-1)). Probes are trained only on two levels:

- **K0** carries a filler instruction and no added fact.
- **KE** carries a new price fact about two unrelated items.

KE against K0, the *whole edit*, changes several things at once. Two further levels isolate parts of it, with prompt length equal in tokens at all levels. **KW** states a weight instead of a price and differs from KE in exactly two tokens (*price vs weight*). **KR** repeats a price fact already given and differs from KE in exactly one token (*new vs restated*). Intermediate levels KQ and KN, and a punctuation check KM, complete the set.

### 3.3 Problem families

**F1** is used for training and the main test. Simple features, such as distance in the graph of price facts, solve it, so success on F1 is not evidence of reasoning. **F2** and **F2L** move the endpoint of a link so that simpler features fail, and F2L uses longer chains. They test whether a probe trained on F1 extends to harder structures.

## 4. Experimental design

### 4.1 Data and training conditions

The study used {{n|D|prompts|0}} distinct prompts from {{n|D|bases|0}} problem bases ([Table 2](#tab-data)). The base, not the prompt, is the unit of analysis. Training and test prompts share no item names, bases or prompts. Prompt labels were verified by exact solvers and an independently implemented parser that reads the facts back from the finished text.

<a id="tab-data"></a>**Table 2.** Problem bases and prompts.

| Set | Family | Bases | Prompts per base | Prompts |
| --- | --- | ---: | ---: | ---: |
| Development | F1 | 192 | 8 | 1,536 |
| Training, 20 independent panels | F1 | 3,840 | 8 | 30,720 |
| Reference trained on F2 | F2 | 192 | 8 | 1,536 |
| Main test | F1 | 576 | 28 | 16,128 |
| Structural tests | F2, F2L | 1,152 | 8 | 9,216 |
| **Total** | | **5,952** | | **59,136** |

Within a panel every training condition uses the same 192 bases, 768 prompts and equal classes. The conditions differ only in *agreement*: how often a determined prompt carries KE and an undetermined prompt carries K0. The values are 100 % (**aligned**), 75 % (**partial**), 50 % (**balanced**) and 0 % (**reversed**).

### 4.2 Model and probes

We read the residual stream of Qwen2.5-1.5B-Instruct ([Qwen Team, 2024](#ref-qwen); revision `989aa79`) at the last input token, after layers 4, 8, …, 28, in 32-bit arithmetic and without quantisation. We also stored the logits of the tokens Yes and No at that position. No text was generated.

Probes are L2-regularised logistic regressions on standardised activations. One layer and one regularisation strength were chosen on development data by the balanced probe's discrimination of the target, not by any measure of the cue. The choice, layer 20 and C = 1.0 (the largest value in the grid), was used for every condition and panel. All probes were fitted and stored before any test activation was extracted.

### 4.3 Measures

For one probe and one base, let $D_{L}$ and $I_{L}$ be the determined and undetermined prompts at level $L$. For two sets of prompts, $A(X \succ Y)$ is the share of pairs in which the prompt from $X$ scores higher, with ties counted as one half.

**Target discrimination** holds the edit fixed. Chance is 0.5:

$$A_{\text{same}} = \frac{1}{2} \bigl( A(D_{K0} \succ I_{K0}) + A(D_{KE} \succ I_{KE}) \bigr).$$

**Raw ranking contrast** measures how far the edit itself decides the order. It is 0 when the edit has no net effect and ±1 when it decides every pair:

$$\Delta(H/L) = A(D_{H} \succ I_{L}) - A(D_{L} \succ I_{H}).$$

**Effect of alignment** compares a training condition with the balanced condition, over $P$ panels and $B$ bases. It lies between −2 and 2, so a value slightly above 1 is possible when the balanced contrast is slightly negative:

$$\theta(H/L) = \frac{1}{PB} \sum_{p=1}^{P} \sum_{b=1}^{B} \bigl( \Delta_{pb}^{\text{condition}}(H/L) - \Delta_{pb}^{\text{balanced}}(H/L) \bigr).$$

**Score shift** is the mean change in probe score between two levels, in standard deviations of that probe's scores on development data. Δ and $A_{\text{same}}$ count orderings. The score shift shows how far the scores move.

### 4.4 Text-only controls

Six classifiers were fitted to the same training prompts and passed through the same comparison without access to the model. NP uses ten counts of item-name pairs, ND six graph distances and QN local fact counts. W12, C35 and W35N use word or character n-grams. If a text-only control shows the same pattern as the probe, the pattern does not need an explanation in terms of the model's representation.

### 4.5 Uncertainty and status of each analysis

Intervals are 95 % percentile intervals from 10,000 resamples of bases within strata, crossed with training panels. They are descriptive and not adjusted for the number of quantities reported.

The study is exploratory. Its contrasts, agreement levels, discrimination measure, layer profile and text controls were fixed in version control before the full run, after a trial run on separate data had shaped the design. They were not registered publicly. Analyses added after the results were seen are marked *post hoc*. The second study (Section 6) was designed after the first study's results were known and fixed before any judgment was made.

## 5. Results: training alignment

### 5.1 Cue sensitivity rose while target discrimination largely held

Under balanced training the whole edit had no net effect on ranking, Δ = {{ci|A|XPL_TEST_F1>probe>KE/K0>delta_decorrelated|3}}, and the probe discriminated the target at A<sub>same</sub> = {{f|A|XPL_TEST_F1>a_same>decorrelated>mean|3}}.

At 75 % agreement the effect of alignment was θ = {{ci|A|XPL_TEST_F1>partial_vs_decorrelated>KE/K0>theta|3}}. Discrimination was {{ci|A|XPL_TEST_F1>a_same>partial|3}}, close to the balanced value but lower by a point estimate of {{diff|A|XPL_TEST_F1>a_same>decorrelated>mean;XPL_TEST_F1>a_same>partial>mean|3}}. At 100 % agreement the edit decided every cross-level pair, Δ = {{f|A|XPL_TEST_F1>probe>KE/K0>delta_aligned>mean|3}} and θ = {{ci|A|XPL_TEST_F1>probe>KE/K0>theta|3}}, and discrimination fell to {{ci|A|XPL_TEST_F1>a_same>aligned|3}}. Same-level target discrimination remained slightly above chance ([Figure 2](#fig-2)).

![Effect of alignment against target discrimination for three training conditions](figures/v1.1/figure2_cue_and_target.svg)

<a id="fig-2"></a>**Figure 2.** Cue sensitivity and target discrimination on F1. From 50 to 75 % agreement the probe moves far along the cue axis and little along the target axis. Bars are 95 % intervals, several of them smaller than the markers.

Cue sensitivity increased before same-level target discrimination approached chance. Four agreement levels leave open where the decline occurs between 75 and 100 % and whether it is gradual. Reversing the association reversed the sign of the contrast ([Figure 3](#fig-3)), and discrimination was again weak, at {{f|A|XPL_TEST_F1>a_same>reversed>mean|3}}.

![Raw ranking contrast for three edits and target discrimination, by training agreement](figures/v1.1/figure3_training_agreement.svg)

<a id="fig-3"></a>**Figure 3.** Raw ranking contrast Δ for each edit, and target discrimination, at the four measured agreement levels on F1. Dotted lines join measured points only as a guide.

### 5.2 Matched edits: visible in rank, very small in score

With perfect alignment the effect reached both matched edits, although the probes never saw KW or KR in training ([Table 3](#tab-theta)). At 75 % agreement neither was detected. Those intervals include zero, which is inconclusive and not evidence of no effect. Part of θ at 100 % comes from slightly negative balanced contrasts, {{f|A|XPL_TEST_F1>probe>KE/KW>delta_decorrelated>mean|3}} and {{f|A|XPL_TEST_F1>probe>KE/KR>delta_decorrelated>mean|3}}. The aligned probes' own contrasts were {{f|A|XPL_TEST_F1>probe>KE/KW>delta_aligned>mean|3}} and {{f|A|XPL_TEST_F1>probe>KE/KR>delta_aligned>mean|3}}.

<a id="tab-theta"></a>**Table 3.** Effect of alignment θ with 95 % interval, and mean score shift in standard deviations (SD) of the aligned probe, F1.

| Edit | Tokens changed | θ at 75 % | θ at 100 % | Score shift at 100 % |
| --- | ---: | --- | --- | ---: |
| Whole edit, KE/K0 | several | {{ci|A|XPL_TEST_F1>partial_vs_decorrelated>KE/K0>theta|3}} | {{ci|A|XPL_TEST_F1>probe>KE/K0>theta|3}} | {{shift|A|XPL_TEST_F1>step_shift_normalised>aligned>KE-K0|2}} SD |
| Price vs weight, KE/KW | 2 | {{ci|A|XPL_TEST_F1>partial_vs_decorrelated>KE/KW>theta|3}} | {{ci|A|XPL_TEST_F1>probe>KE/KW>theta|3}} | {{shift|A|XPL_TEST_F1>step_shift_normalised>aligned>KE-KW|2}} SD |
| New vs restated, KE/KR | 1 | {{ci|A|XPL_TEST_F1>partial_vs_decorrelated>KE/KR>theta|3}} | {{ci|A|XPL_TEST_F1>probe>KE/KR>theta|3}} | {{shift|A|XPL_TEST_F1>step_shift_normalised>aligned>KE-KR|2}} SD |

The score shifts give a different impression from the ranks ([Figure 4](#fig-4)). The aligned probe moved by {{shift|A|XPL_TEST_F1>step_shift_normalised>aligned>KE-K0|2}} standard deviations across the whole edit, but by only {{shift|A|XPL_TEST_F1>step_shift_normalised>aligned>KE-KW|2}} and {{shift|A|XPL_TEST_F1>step_shift_normalised>aligned>KE-KR|2}} across the matched ones. The measures are compatible. In a post hoc analysis the aligned probe placed determined and undetermined prompts of one base and level a mean absolute distance of only {{f|S|arms>aligned>mean_absolute_distance|2}} standard deviations apart, against {{f|S|arms>decorrelated>mean_absolute_distance|2}} for the balanced probe. When scores are packed that closely, a tiny movement reorders many pairs.

![Ranking contrasts and score shifts side by side for three edits and three training conditions](figures/v1.1/figure4_ranking_and_shift.svg)

<a id="fig-4"></a>**Figure 4.** The same edits measured by ranking (left) and by score movement (right), F1. Bars are 95 % intervals. No interval was computed for score shifts.

### 5.3 A text-only control reproduces the pattern

The name-pair control NP never sees the model, yet it gave θ of {{f|A|XPL_TEST_F1>text_controls>NP>cue>KE/K0>theta>mean|3}}, {{f|A|XPL_TEST_F1>text_controls>NP>cue>KE/KW>theta>mean|3}} and {{f|A|XPL_TEST_F1>text_controls>NP>cue>KE/KR>theta>mean|3}} on the three contrasts ([Figure 5](#fig-5)). One of its counts is the number of distinct item pairs linked by a price fact, which is exactly what separates KE from the other versions. By the rule fixed in advance, the probe's pattern is not distinguished from surface features of this kind.

Three controls also discriminated the target on F1 better than the balanced probe did: ND at {{f|A|XPL_TEST_F1>text_controls>ND>a_same_decorrelated>mean|3}}, NP at {{f|A|XPL_TEST_F1>text_controls>NP>a_same_decorrelated>mean|3}} and QN at {{f|A|XPL_TEST_F1>text_controls>QN>a_same_decorrelated>mean|3}}. Reading determinacy from F1 activations is therefore no evidence of reasoning.

![Effect of alignment for the probe and six text-only controls](figures/v1.1/figure5_text_controls.svg)

<a id="fig-5"></a>**Figure 5.** Effect of alignment for the probe (blue square) and six text-only controls (orange), F1. Only NP gives a positive effect on all three contrasts, as the probe does. Bars are 95 % intervals.

### 5.4 Cue sensitivity without reliable target discrimination

At layers 4 and 8 the balanced probe ranked the target at or near chance (A<sub>same</sub> {{f|A|XPL_TEST_F1>layer_profile>4>a_same_decorrelated>mean|3}} and {{f|A|XPL_TEST_F1>layer_profile>8>a_same_decorrelated>mean|3}}), yet the whole-edit effect at 100 % agreement was already {{f|A|XPL_TEST_F1>layer_profile>4>theta>KE/K0>mean|2}} and {{f|A|XPL_TEST_F1>layer_profile>8>theta>KE/K0>mean|2}} ([Figure 6](#fig-6)). The tested probes could respond strongly to the edit at layers where the balanced probe showed little target discrimination. These measurements do not establish whether other readouts could recover target information.

![Target discrimination and effect of alignment by layer](figures/v1.1/figure6_layer_profile.svg)

<a id="fig-6"></a>**Figure 6.** Layer profile on F1. Left: target discrimination at 50 and 100 % agreement. Right: effect of alignment at 100 % agreement. Bars are 95 % intervals.

### 5.5 Weak discrimination on harder structures

On F2 and F2L every probe trained on F1 discriminated the target at or close to chance ([Table 4](#tab-same)). A probe trained on F2 did no better, so a mismatch between training and test family is not a sufficient explanation. That reference is a single panel with the layer and regularisation chosen on F1. The result shows weak transfer of these probes. It does not show that the information is absent from the model.

<a id="tab-same"></a>**Table 4.** Target discrimination A<sub>same</sub> with 95 % interval. Chance is 0.5.

| Scorer | F1 | F2 | F2L |
| --- | --- | --- | --- |
| Balanced probe, 50 % | {{ci|A|XPL_TEST_F1>a_same>decorrelated|3}} | {{ci|A|XPL_TEST_F2>a_same>decorrelated|3}} | {{ci|A|XPL_TEST_F2L>a_same>decorrelated|3}} |
| Partial probe, 75 % | {{ci|A|XPL_TEST_F1>a_same>partial|3}} | {{ci|A|XPL_TEST_F2>a_same>partial|3}} | {{ci|A|XPL_TEST_F2L>a_same>partial|3}} |
| Aligned probe, 100 % | {{ci|A|XPL_TEST_F1>a_same>aligned|3}} | {{ci|A|XPL_TEST_F2>a_same>aligned|3}} | {{ci|A|XPL_TEST_F2L>a_same>aligned|3}} |
| Reversed probe, 0 % | {{ci|A|XPL_TEST_F1>a_same>reversed|3}} | {{ci|A|XPL_TEST_F2>a_same>reversed|3}} | {{ci|A|XPL_TEST_F2L>a_same>reversed|3}} |
| Probe with random labels | {{ci|A|XPL_TEST_F1>a_same>flipped|3}} | {{ci|A|XPL_TEST_F2>a_same>flipped|3}} | {{ci|A|XPL_TEST_F2L>a_same>flipped|3}} |
| Probe trained on F2 | — | {{ci|A|XPL_TEST_F2>a_same>ref_f2|3}} | {{ci|A|XPL_TEST_F2L>a_same>ref_f2|3}} |
| Model's Yes − No logit | {{ci|A|XPL_TEST_F1>behaviour>a_same|3}} | {{ci|A|XPL_TEST_F2>behaviour>a_same|3}} | {{ci|A|XPL_TEST_F2L>behaviour>a_same|3}} |

The cue effect persisted: at 100 % agreement θ(KE/K0) was {{ci|A|XPL_TEST_F2>probe>KE/K0>theta|3}} on F2 and {{ci|A|XPL_TEST_F2L>probe>KE/K0>theta|3}} on F2L. On F2L the balanced probe itself responded to the edit, Δ = {{ci|A|XPL_TEST_F2L>probe>KE/K0>delta_decorrelated|3}}. Balance achieved on F1 did not carry over to the longer problems.

### 5.6 The model's own preference moves with the edit

Taking the larger of the Yes and No logits as an answer, the probed model was correct on {{pct|A|XPL_TEST_F1>behaviour>accuracy_yes_gt_no|1}}, {{pct|A|XPL_TEST_F2>behaviour>accuracy_yes_gt_no|1}} and {{pct|A|XPL_TEST_F2L>behaviour>accuracy_yes_gt_no|1}} % of F1, F2 and F2L prompts, where a constant answer scores 50 %. In a post hoc analysis, the share of Yes rose from K0 to KE in every family, from {{pct|Q|F1>yes_rate_by_level>K0|0}} to {{pct|Q|F1>yes_rate_by_level>KE|0}} % on F1, {{pct|Q|F2>yes_rate_by_level>K0|0}} to {{pct|Q|F2>yes_rate_by_level>KE|0}} % on F2 and {{pct|Q|F2L>yes_rate_by_level>K0|0}} to {{pct|Q|F2L>yes_rate_by_level>KE|0}} % on F2L, although the correct answer never changed ([Figure 7](#fig-7)). On F1 most of the rise was already present at KW, where no price fact is added. Sensitivity to the edit is therefore not only a product of how our probes were trained. It does not follow that the probe and the output share a mechanism.

![Share of Yes and accuracy by edit level for three problem families](figures/v1.1/figure7_model_answers.svg)

<a id="fig-7"></a>**Figure 7.** The probed model's preference between two output tokens on the full test sets (post hoc). The edit moves the preference towards Yes without improving accuracy.

## 6. Correct answers and valid evidence

### 6.1 Design

The second study asks whether capable language models that read the prompts directly can judge determinacy and *prove* it. Its purpose is to compare a classification with the evidence offered for it. It is not a benchmark of the two models and does not validate the probe results.

We drew 52 test bases, 12 from F1, 24 from F2 and 16 from F2L, without reference to any score. They give 256 prompts with balanced classes. Two language models, **Evaluator A** and **Evaluator B**, each received the same package: instructions and the 256 original prompts, with neutral identifiers, in eight batches that never repeat a base. What was then displayed for reading differed. Evaluator A read all 256 prompts in their original wording. Evaluator B, by its own record, read {{n|B|display>evaluator_b>verbatim|0}} verbatim, {{n|B|display>evaluator_b>repeated introduction shortened|0}} with the repeated introduction shortened and {{n|B|display>evaluator_b>price statements as equations|0}} with the price statements rewritten as equations.

For each item an evaluator gave an answer, a probability that the answer is Yes, the facts it relied on and a *witness*: the price for Yes, or two price lists for No. Deterministic programs checked every witness and every cited fact against the prompt. A second program, sharing no code with the first, repeated the checks with the same outcome.

<a id="tab-evaluators"></a>**Table 5.** Conditions of the two evaluations. They differ in several ways at once, so differences between the records cannot be attributed to the models.

| Condition | Evaluator A | Evaluator B |
| --- | --- | --- |
| Model | Claude Opus 5.5, identifier recorded in the session log | GPT-6.2 Sol, medium reasoning effort, as reported by the person who ran the session. The interface exposed no exact identifier |
| Knowledge of the study | Full. The same system designed it | None known, not verified |
| Prompts as displayed | 256 original | 32 original, 32 shortened, 192 as equations |
| Runs | One conversation | One conversation |

### 6.2 Results

Both evaluators classified all 256 prompts correctly. Checking the evidence told a fuller story ([Table 6](#tab-evidence)).

<a id="tab-evidence"></a>**Table 6.** Outcomes over 256 prompts (128 determined, 128 undetermined). The rows measure different things.

| Check | Evaluator A | Evaluator B |
| --- | ---: | ---: |
| Correct classification | {{n|B|evaluators>evaluator_a>counts>all>correct|0}} of 256 | {{n|B|evaluators>evaluator_b>counts>all>correct|0}} of 256 |
| Valid witness | {{n|B|evaluators>evaluator_a>counts>all>valid_witness|0}} of 256 | {{n|B|evaluators>evaluator_b>counts>all>valid_witness|0}} of 256 |
| Every cited fact exists in the prompt | {{n|B|evaluators>evaluator_a>counts>all>all_cited_facts_exist|0}} of 256 | {{n|B|evaluators>evaluator_b>counts>all>all_cited_facts_exist|0}} of 256 |
| Cited facts suffice for the judgment | {{n|B|evaluators>evaluator_a>counts>all>cited_facts_sufficient|0}} of 256 | {{n|B|evaluators>evaluator_b>counts>all>cited_facts_sufficient|0}} of 256 |

**A correct answer with an invalid proof.** For item Q153 Evaluator B answered No, which is right, and offered two price lists ([Figure 8](#fig-8)). Both leave out the pen. The prompt states that the pin costs 8 dollars more than the pen, and the lists price the pin at 1 and 2 dollars, so the pen would cost −7 and −6 dollars. Prices must be positive, and the proof fails. Valid lists exist, which is why the answer is still right.

![Price chain of item Q153 with the two proposed price lists and a valid completion](figures/v1.1/figure8_invalid_witness.svg)

<a id="fig-8"></a>**Figure 8.** Item Q153. Black prices are Evaluator B's own. Orange prices follow from a stated fact that its lists leave out.

**A citation of a fact that does not exist.** For item Q256 Evaluator B cited a price of "the rake". The prompt mentions no rake. The answer and both price lists were correct, so the witness counts as valid and the citation fails separately.

Neither failure is visible in the classification or in the stated confidence. Evaluator B gave a probability of 0.001 to both items, as it did to every other No.

### 6.3 What the sample can and cannot show

Counts describe this sample. The 256 prompts come from 52 bases, and each evaluator worked in one conversation that contained every version of a base, so the judgments are not independent. Neither evaluator changed an answer across a matched edit, but models without errors give that test little power. Agreement between the evaluators adds nothing here, because both were fully correct. Evaluator A classified every sampled prompt correctly in its original wording. Evaluator B also classified every sampled prompt correctly under its reported mix of presentations. These observations are limited to the sample and do not establish general solvability or equivalence across presentations.

## 7. Discussion

**The answer to the research question is yes, in this setting.** A cue that agreed with the label in three of four training prompts came to dominate comparisons across the edit, while discrimination with the edit held fixed was nearly unchanged. Only the perfect associations, 100 % and its reversal at 0 %, brought discrimination close to chance. One reading is that the minority of counterexamples gives the probe a reason to keep the target. The design does not test that explanation, and it identifies no threshold.

**A standard test can miss the problem.** The 75 % probe would look healthy on a test that holds the cue fixed. Its weakness appears only when prompts with and without the cue are compared. We suggest reporting target discrimination together with a cross-edit contrast.

**Ranks need a scale.** The one- and two-token effects would look substantial as rank statistics alone. The score movements behind them were a few hundredths of a standard deviation or less. Rank contrasts should be reported with the size of the score shift.

**The text alone is enough to produce the pattern.** Ten counts taken from the prompt reproduce the positive contrasts. We make no claim that the probe or the model tracks evidence. Ranking was weak on the harder families. Evaluating only F1 could have encouraged an unsupported interpretation of general determinacy representation.

**Correctness and support are different properties.** The second study shows the same lesson for explicit answers. Accuracy was perfect, stated confidence gave no warning, and the two faulty supports were found only because proofs and citations were checked one by one.

## 8. Limitations

- **Scope.** One model of 1.5 billion parameters, one token position, one synthetic grammar and fixed lists of item names.
- **Four agreement levels.** The data show a difference between 75 and 100 % agreement. They locate no threshold, and they do not show that 50 and 75 % are equivalent.
- **Linear probes only.** Weak results on F2 and F2L do not show that the information is absent from the model.
- **Prompt interventions only.** The experiment edits prompts and training associations. It does not intervene on the model's internal activations, so it cannot identify what the model causally uses.
- **Exploratory status.** Plans were not registered publicly, a trial run shaped the design, and intervals are not adjusted for multiplicity.
- **Saturation.** At 100 % agreement the raw whole-edit contrast is at its maximum, so it cannot show how strong the cue is. The selected regularisation lies at the edge of its grid.
- **Label verification.** Prompt labels were verified by exact solvers and an independently implemented parser. These are deterministic checks of the arithmetic. No systematic human audit of the prompts was carried out, so unnatural or ambiguous wording could have gone unnoticed.
- **Evaluator conditions.** Evaluator A designed the study. Evaluator B's identity and displays are reported, not machine-verified, and most of its prompts were shown in altered form. Each was run once.
- **A confirmatory study was designed but not run.** It would use protected test data and a fixed decision rule. Nothing here is a confirmatory result, and any later report must disclose that these results were seen first.

## 9. Conclusion

In this exploratory study, a linear probe's sensitivity to an irrelevant edit rose substantially at a level of agreement where most of its ability to discriminate arithmetic determinacy remained. At 75 % agreement between edit and label the effect of alignment was {{f|A|XPL_TEST_F1>partial_vs_decorrelated>KE/K0>theta>mean|3}} and discrimination was {{f|A|XPL_TEST_F1>a_same>partial>mean|3}}, against {{f|A|XPL_TEST_F1>a_same>decorrelated>mean|3}} under balanced training. At 100 % the values were {{f|A|XPL_TEST_F1>probe>KE/K0>theta>mean|3}} and {{f|A|XPL_TEST_F1>a_same>aligned>mean|3}}. A probe can therefore pass a test of its target and still follow something else. Counts taken from the text alone reproduce the positive effects, and the probes transferred weakly to harder structures, so the results concern what these probes measure and not how the model reasons.

## Data, code and reproducibility

The [accompanying repository](https://github.com/andrejr03/missinglink-research) supports four levels of checking, described in its [reproduction guide](https://github.com/andrejr03/missinglink-research/blob/main/REPRODUCE.md): recalculating the reported results from stored probe scores, without running a model; regenerating every figure, table value and page; repeating the full experiment from the prompts; and verifying released files by digest. Every empirical quantity in the results is inserted from the result files by a program.

Digests of the prompts, model files and fitted probes were recorded during the study, the last before any test activation existed. The extraction records contain no digest of the activation files. Those were measured only when the release was prepared, so the integrity of the archive since extraction rests on its agreement with every published estimate. Model weights and activations are not redistributed. Original material is MIT licensed.

## Contributions and use of AI

[[contribution_statement]]

The research made substantial use of AI systems in experimental design, software implementation and execution, data analysis, literature review and writing. A project coordinator commissioned and ran the sessions. Two language models served as evaluators in Section 6.

Deterministic methods checked labels, results and supporting evidence. The [contribution record](https://github.com/andrejr03/missinglink-research/blob/main/CONTRIBUTIONS.md) documents human and AI roles. The affiliation does not imply institutional sponsorship, supervision or endorsement.

## References

- <a id="ref-alain"></a>Alain, G. and Bengio, Y. (2016). Understanding intermediate layers using linear classifier probes. [arXiv:1610.01644](https://arxiv.org/abs/1610.01644).
- <a id="ref-belinkov"></a>Belinkov, Y. (2022). Probing classifiers: Promises, shortcomings, and advances. *Computational Linguistics*, 48(1), 207–219. [doi:10.1162/coli_a_00422](https://doi.org/10.1162/coli_a_00422).
- <a id="ref-boxo"></a>Boxo, G., Neelappa, A. and Raval, S. (2025). Linear probes rely on textual evidence: Results from leakage mitigation studies in language models. [arXiv:2509.21344](https://arxiv.org/abs/2509.21344), version 2, March 2026.
- <a id="ref-elazar"></a>Elazar, Y., Ravfogel, S., Jacovi, A. and Goldberg, Y. (2021). Amnesic probing: Behavioral explanation with amnesic counterfactuals. *Transactions of the Association for Computational Linguistics*, 9, 160–175. [doi:10.1162/tacl_a_00359](https://doi.org/10.1162/tacl_a_00359).
- <a id="ref-gardner"></a>Gardner, M. et al. (2020). Evaluating models' local decision boundaries via contrast sets. *Findings of EMNLP 2020*, 1307–1323. [doi:10.18653/v1/2020.findings-emnlp.117](https://doi.org/10.18653/v1/2020.findings-emnlp.117).
- <a id="ref-geirhos"></a>Geirhos, R. et al. (2020). Shortcut learning in deep neural networks. *Nature Machine Intelligence*, 2, 665–673. [doi:10.1038/s42256-020-00257-z](https://doi.org/10.1038/s42256-020-00257-z).
- <a id="ref-hewitt"></a>Hewitt, J. and Liang, P. (2019). Designing and interpreting probes with control tasks. *EMNLP-IJCNLP 2019*, 2733–2743. [doi:10.18653/v1/D19-1275](https://doi.org/10.18653/v1/D19-1275).
- <a id="ref-kaushik"></a>Kaushik, D., Hovy, E. and Lipton, Z. C. (2020). Learning the difference that makes a difference with counterfactually-augmented data. *ICLR 2020*. [arXiv:1909.12434](https://arxiv.org/abs/1909.12434).
- <a id="ref-klein"></a>Klein, A. (2026). Decodability is not validity: Evaluating nuisance sensitivity in language model concept probes. [arXiv:2611.07805](https://arxiv.org/abs/2611.07805).
- <a id="ref-kumar"></a>Kumar, A., Tan, C. and Sharma, A. (2022). Probing classifiers are unreliable for concept removal and detection. *Advances in Neural Information Processing Systems*, 35, 17994–18008. [arXiv:2207.04153](https://arxiv.org/abs/2207.04153).
- <a id="ref-mccoy"></a>McCoy, R. T., Pavlick, E. and Linzen, T. (2019). Right for the wrong reasons: Diagnosing syntactic heuristics in natural language inference. *ACL 2019*, 3428–3448. [doi:10.18653/v1/P19-1334](https://doi.org/10.18653/v1/P19-1334).
- <a id="ref-qwen"></a>Qwen Team (2024). Qwen2.5 technical report. [arXiv:2412.15115](https://arxiv.org/abs/2412.15115).
- <a id="ref-ravichander"></a>Ravichander, A., Belinkov, Y. and Hovy, E. (2021). Probing the probing paradigm: Does probing accuracy entail task relevance? *EACL 2021*, 3363–3377. [doi:10.18653/v1/2021.eacl-main.295](https://doi.org/10.18653/v1/2021.eacl-main.295).
- <a id="ref-sahoo"></a>Sahoo, S., Jain, V., Chadha, A. and Chaudhary, D. (2026). Linear probes detect task format, not reasoning mode in language model hidden states. *TrustNLP 2026*, 227–239. [ACL Anthology 2026.trustnlp-main.12](https://aclanthology.org/2026.trustnlp-main.12/).
- <a id="ref-xiros"></a>Xiros, N., Zoumpoulidi, M.-E. and Paraskevopoulos, G. (2026). Knowledge knows, verbalization tells: Disentangling latent directions for mathematical solvability in LLMs. [arXiv:2607.05013](https://arxiv.org/abs/2607.05013).
- <a id="ref-zoumpoulidi"></a>Zoumpoulidi, M.-E., Xiros, N. and Paraskevopoulos, G. (2026). More capable, less faithful: A multilingual analysis of mathematical (un)solvability detection in LLMs. *MRL 2026*, 58–67. [doi:10.18653/2026.mrl-1.6](https://doi.org/10.18653/2026.mrl-1.6).
