# Limitations

## Scope

- One model with 1.5 billion parameters, one token position, one synthetic grammar and fixed lists of item names.
- Linear probes only. Weak results on F2 and F2L do not show that the information is absent from the model.
- Four agreement levels. Nothing was measured between 75 and 100 %, so no threshold can be located. The results do not show that 50 and 75 % are equivalent.

## What the design cannot show

- **Causal use.** The study edits prompts and training associations. It does not intervene on internal activations, so it cannot identify what the model causally uses.
- **Reasoning.** Counts taken from the text alone reproduce the positive effects. Success of a probe here is not evidence that the model reasons about determinacy.
- **Strength of the cue at 100 %.** The raw contrast is already at its maximum, so it cannot show how strong the cue is. The chosen regularisation lies at the edge of its grid.

## Status

- Exploratory and not peer reviewed. Plans were not registered publicly, a trial run shaped the design, and intervals are not adjusted for multiplicity.
- A stricter confirmatory study was designed but not run. Any later report of it must disclose that these results were seen first.

## Verification

- Prompt labels were verified by exact solvers and an independently implemented parser. No systematic human audit of the prompts was carried out, so unnatural or ambiguous wording could have gone unnoticed.
- The activations were not extracted a second time. The [replay](../REPRODUCE.md) confirms the calculations from stored scores onwards.

## Study B

- Evaluator A knew the study, because the same system had designed it.
- Evaluator B's identity and what it was shown are reported, not verified by machine. It read 224 of the 256 prompts in altered form.
- The 256 prompts come from 52 problems, read in one conversation per evaluator, so judgments are not independent. Each evaluation was run once.
- Neither evaluator misclassified a sampled prompt. These observations do not establish general solvability or equivalence between the original and altered presentations. They provide no basis for ranking the evaluators.

## Relation to earlier work

Training correlation was already known to make probes sensitive to nuisance attributes, most directly from [Klein (2026)](https://arxiv.org/abs/2611.07805). Related work was checked against selected papers, not by a systematic review.
