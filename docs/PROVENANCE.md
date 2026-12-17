# Scientific provenance

Where each result comes from, and how far the records support it.

## From prompt to published number

| Step | Output | Record |
| --- | --- | --- |
| 1. Generate and verify prompts | 59,136 prompts in 25 files | SHA-256 of each file in [`results/study_a/inputs.json`](../results/study_a/inputs.json) |
| 2. Read training activations | Residual stream at 7 layers | Model, revision, weight digest, arithmetic and software in [`results/study_a/extraction.json`](../results/study_a/extraction.json) |
| 3. Select and fit probes | Stored probes | [`results/study_a/readouts.json`](../results/study_a/readouts.json), with the digest recorded before any test activation existed |
| 4. Read test activations | As step 2 | As step 2 |
| 5. Score once | All estimates | [`results/study_a/results.json`](../results/study_a/results.json) |
| 6. Judge 256 prompts | Two sets of answers | [`results/study_b/`](../results/study_b/), frozen by digest before scoring |
| 7. Build the paper and Explorer | Text, figures, data | [`paper/claims.json`](../paper/claims.json) names the source of every inserted number |

[`results/PROVENANCE.json`](../results/PROVENANCE.json) holds the digests of the original evidence files. The result files of Study A here are exact copies, except `extraction.json`, which leaves out measurements of machine load.

## The probed model

Qwen/Qwen2.5-1.5B-Instruct, revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`. SHA-256 of the weights: `dd924a11b4c220f385b51ffa522daea7c9f3d850e31b162bb5661df483c6d3ee`. The published 16-bit weights were converted exactly and all arithmetic used 32 bits, without quantisation, on an Apple M2.

## The published experiment code

The code in [`experiment/`](../experiment/) is a cleaned version of the code that ran the study. Two checks, made on 17 December 2026, support its equivalence:

- it generates all 25 prompt files with the recorded SHA-256;
- run on the stored activations and probes, its evaluation step returns all 6,638 values in `results.json` to within 10⁻¹².

The extraction and fitting steps were not run again.

## What was not recorded at the time

The extraction records list the boundaries of every activation file but not a digest of its contents. The digests in [`results/study_a/archive_digests.json`](../results/study_a/archive_digests.json) were measured later, when this release was prepared. The integrity of the activations between extraction and release therefore rests on their agreement with every published estimate.

## What is not included

| Item | Reason |
| --- | --- |
| Model weights and tokenizer | Available from their publisher |
| Activations (about 2.5 GB) and fitted probes | Size. The scores needed for the headline results are included |
| The evaluators' free-text reasons | Not used in any result |
| The video file | Hosted separately. [Captions](media/MISSINGLINK-RESEARCH-VIDEO-v1.1.srt) and [transcript](media/MISSINGLINK-VIDEO-SCRIPT-v1.1.md) are included |

## Names used in the files

| In the result files | In the paper |
| --- | --- |
| `aligned` | 100 % agreement |
| `partial` | 75 % agreement |
| `decorrelated` | 50 % agreement, balanced |
| `reversed` | 0 % agreement |
| `a_same` | Same-level ranking, target discrimination |
| `XPL_TEST_F1`, `XPL_TEST_F2`, `XPL_TEST_F2L` | Test sets of the three families |
