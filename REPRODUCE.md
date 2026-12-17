# Reproducing the results

"Reproducing" can mean four different things. Choose the one that answers your question.

| Level | Question it answers | Needs | Time |
| --- | --- | --- | --- |
| [1. Recalculate the results](#1-recalculate-the-results) | Do the published numbers follow from the probe scores? | Python | Seconds |
| [2. Regenerate the derived files](#2-regenerate-the-derived-files) | Do the figures, the paper and the Explorer follow from the result files? | Python, Chrome for the PDF | Minutes |
| [3. Repeat the experiment](#3-repeat-the-experiment) | Do new activations and probes give the same results? | Apple silicon Mac, 15 GB of disk | About 5 hours |
| [4. Verify the files](#4-verify-the-files) | Is this copy complete and unaltered? | Python | Seconds |

Levels 1, 2 and 4 run no language model. Run every command from the repository root.

## 1. Recalculate the results

### Point estimates

Python 3.10 or later, standard library only:

```sh
python3 replay/replay.py
python3 replay/study_b.py
```

`replay.py` reads one score per probe and prompt, forms every ranking and averages them. It opens the published results only at the end, to compare. It should finish with:

```text
Headline comparison, family F1, whole edit KE/K0
agreement     theta (adjusted)   A_same
 50 %                reference    0.698
 75 %                    0.642    0.679
100 %                    1.006    0.513

55 of 55 recomputed values equal the published values.
PASS
```

`study_b.py` solves each of the 256 problems from its text and checks all 512 answers, proofs and citations. It should report one invalid proof (Q153) and one citation of a fact that does not exist (Q256), both from Evaluator B. The complete output of both commands is in [`replay/EXPECTED_OUTPUT.txt`](replay/EXPECTED_OUTPUT.txt).

### Intervals

The 95 % intervals need NumPy. They use the generator and seed of the study. [uv](https://docs.astral.sh/uv/) can supply NumPy for one command:

```sh
uv run --no-project --python 3.12 --with numpy==2.5.5 python replay/replay.py --intervals
```

It repeats the 55 checks above and adds the two ends of 27 intervals, 54 values. It should finish with `109 of 109 recomputed values equal the published values`. The 55 are 50 estimates and 5 checks of the rounded headline table.

### What goes in

| Input | Contents | Origin |
| --- | --- | --- |
| `replay/data/*_probe_scores.f32.gz` | Scores of 80 probes (4 conditions × 20 panels) on the test prompts of F1, F2 and F2L | The stored probes applied to the stored activations, layer 20 |
| `replay/data/*_logit_scores.f32.gz` | The probed model's Yes minus No logit for the same prompts | The same extraction |
| `replay/data/manifest.json` | Shapes, axes and SHA-256 of each score file | Written with the scores |
| `results/study_a/results.json` | Published results, used only for comparison | The study's evaluation |
| `results/study_b/` | Problems, answers, proofs and checks | The study's records, without free-text reasons |

Each script holds the SHA-256 of its inputs. If one byte changes, it prints `STOP` and reports no result.

The scores cover the three test families at levels K0 and KE, and for F1 also KW and KR. They do not cover the text-only controls, the other layers, the remaining edit levels or the score shifts. Those results are in `results/study_a/results.json`, and recalculating them needs level 3.

### Tests

```sh
uv run --no-project --python 3.12 --with pytest==9.2.0 python -m pytest replay paper
```

The replay tests change input files on purpose and confirm that they are refused. They also confirm that changed scores change the output.

## 2. Regenerate the derived files

**Check** that the paper's text and every inserted number match the result files:

```sh
python3 paper/build.py --check
```

**Rebuild** the figures, the Markdown text and the PDF. This needs Google Chrome (set `CHROME` if it is not in the default macOS location) and the STIX Two fonts:

```sh
uv run --no-project --python 3.12 --with markdown-it-py==4.3.0 python paper/build.py
```

**Check or rebuild the Explorer's data:**

```sh
cd explorer
uv sync --locked --python 3.12
uv run --locked python scripts/build_empirical_release.py --check
uv run --locked pytest -q
```

After rebuilding the PDF, run the same script with `--pin` in place of `--check`, because the Explorer records the digest of the PDF.

The figures, the Markdown and the Explorer data are identical byte for byte on every build. The PDF is not, because Chrome writes the time of creation into it.

## 3. Repeat the experiment

This generates the prompts again, runs the language model, trains the probes and scores the tests.

**Requirements.** An Apple silicon Mac with 8 GB of memory, Python 3.14 and about 15 GB of disk (3 GB of model, 2.5 GB of activations, and a reserve of 10 GB that the script keeps free). The original run used an Apple M2. Reading the activations took 2 h 24 min for training and 1 h 59 min for testing.

**Environment**

```sh
uv venv --python 3.14 experiment/work/venv
uv pip install --python experiment/work/venv/bin/python --require-hashes -r experiment/requirements.lock
```

**Model files.** They are not redistributed here. Download them from [Qwen/Qwen2.5-1.5B-Instruct at revision `989aa79`](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/tree/989aa7980e4cf806f80c7fef2b1adb7bc71aa306):

| Put in | Files |
| --- | --- |
| `experiment/work/model/` | `config.json`, `generation_config.json`, `model.safetensors` (3.1 GB) |
| `experiment/work/tokenizer/` | `tokenizer.json`, `tokenizer_config.json` |

The code checks the weights and the tokenizer files against their recorded SHA-256 and stops if they differ.

**Run**

```sh
P=experiment/work/venv/bin/python
$P -m pytest experiment
$P experiment/run.py prepare  --profile full
$P experiment/run.py extract  --profile full --set train
$P experiment/run.py fit      --profile full
$P experiment/run.py extract  --profile full --set test
$P experiment/run.py evaluate --profile full
```

`--profile smoke` runs the same steps on a small design first. The test prompts cannot be extracted until every probe is stored.

**Compare.** `prepare` is deterministic. The SHA-256 of each prompt file in `data.json` should equal the one in [`results/study_a/inputs.json`](results/study_a/inputs.json). Activations can differ in their last digits between chips and library versions, so compare the final estimates with `results/study_a/results.json` as numbers, not as bytes.

**Study B cannot be repeated exactly.** It records single conversations with two hosted models. The [instructions](results/study_b/instructions.md), [problems](results/study_b/prompts.jsonl) and answers are here, so the checks can be repeated. The conversations cannot.

## 4. Verify the files

```sh
python3 verify_release.py
```

This compares every file with [`RELEASE_MANIFEST.json`](RELEASE_MANIFEST.json) and reports anything missing, changed or added. It shows that the copy is intact. It says nothing about whether a result is right. That is what levels 1 and 3 are for.

## Known limits

- The scores used in level 1 come from stored activations. Recalculation confirms the arithmetic, not the extraction.
- No digest was recorded for each activation file at the time of the study. [PROVENANCE.md](docs/PROVENANCE.md) explains what was recorded and what was not.
- The experiment code in this repository is a cleaned version of the code that ran the study. [PROVENANCE.md](docs/PROVENANCE.md) gives the evidence that it generates the same prompts.
