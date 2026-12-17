# MissingLink Research Explorer: user guide

**Version 1.1 · 17 December 2026 · Exploratory research, not peer reviewed**

The Explorer presents one question: **can a probe become sensitive to a superficial cue without immediately losing the property it was trained on?** A probe is a small classifier trained on a model's internal activations. The study varied how often a harmless wording edit matched the correct answer in the probe's training data.

## Start

Install once as described in the [Explorer README](../../explorer/README.md), then run:

```sh
cd explorer
uv run --locked streamlit run app.py
```

Open http://127.0.0.1:8501. The app works offline, runs no model and needs no account. Stop it with Ctrl+C.

## With five minutes

1. **Research Overview.** Read the two charts. At 75 % agreement the probe follows the edit (θ = 0.642) and still ranks solvable above unsolvable problems (0.679, against 0.698 for balanced training). Same-level ranking fell close to chance at 100% agreement (0.513, where 0.5 is chance).
2. **Problem Laboratory.** Switch between *Enough information* and *Not enough information*, then move the price slider.
3. **Answers and Evidence.** On Q153, add the omitted item. A correct answer turns out to rest on an impossible price list.

## Page guide

| Page | Question it answers | Try |
| --- | --- | --- |
| Research Overview | What was asked, done and found? | Follow a link beside a finding |
| Problem Laboratory | What makes a price determinable? | Move the slider in both kinds of question |
| Training Alignment | What changes between 0, 50, 75 and 100 % agreement? | Compare 75 % with 100 % |
| Matched Interventions | How small can an edit be and still matter? | Choose *Two tokens* and compare the two charts |
| Layer Analysis | Where do the two effects appear? | Read layer 4, then layer 20 |
| Structural Generalisation | Does the result hold on harder problems? | Compare F1 with F2 and F2L |
| Text-only Controls | Could a classifier without the model do the same? | Switch the edit and watch *Name-pair counts* |
| The Model's Answers | Do the model's own answers move? (post hoc) | Show each wording of F1 |
| Answers and Evidence | Can a correct answer have a bad proof? | Open Q153, Q256 or any of the 256 items |
| Evidence and Reproducibility | Where does each number come from? | Open the five tabs |
| Limitations and Contributions | What is not shown, and who did what? | Read before quoting a result |
| Teaching and design | How do the prompts work, and what would a stricter study look like? | These pages hold no results |

## Terms

| Term | Meaning |
| --- | --- |
| Same-level ranking | How well a score separates solvable from unsolvable prompts that carry the same wording. Chance is 0.5 |
| Ranking contrast, Δ | How far an edit alone decides which prompt ranks higher. No effect is 0 |
| Effect of alignment, θ | Δ for one training condition minus Δ for balanced training |
| Score shift | How far the score itself moves across an edit, in standard deviations |
| K0, KQ, KW, KR, KE | Filler instruction, neutral sentence, weight fact, repeated price fact, new price fact. None changes the answer |
| F1, F2, F2L | The training family, a harder family, and a harder family with longer chains |
| Evaluator A, Evaluator B | The two language models of Study B. Their identities and conditions are listed on the Answers and Evidence page |

**What these measures mean**, at the foot of each result page, gives the exact definitions.

## Labels

| Label | Meaning |
| --- | --- |
| EXPLORATORY | Planned before the run, but not confirmatory |
| POST HOC | Specified after results were known |
| VERIFIED | The files match the pinned digests and pass the consistency checks. It does not mean that a result is true |
| UNAVAILABLE | Evidence is missing, altered or inconsistent, so no result is shown |
| NOT RUN | The confirmatory design, which has no results |

## Tracing a number

Open **Values and evidence trail** at the foot of a page. Each row gives the value, interval, number of problem bases and panels, status, and the record inside the source file. The line below gives the file and its SHA-256. To repeat the whole check, run this in `explorer/`:

```sh
uv run --locked python scripts/build_empirical_release.py --check
```

## Reading the results fairly

- The study covers one 1.5-billion-parameter model and synthetic problems.
- Decodable information is not evidence that the model reasons or uses it.
- Text-only controls reproduce the cue pattern, so it is not specific to the model's activations.
- Weak same-level ranking on the two harder families does not show that the information is absent from the model.
- Four agreement levels were measured. They locate no threshold, and they do not show that 50 % and 75 % are equivalent.
- Study B separates correct answers from valid evidence. It does not rank two models: Evaluator A designed the study, and Evaluator B saw 224 of 256 prompts in altered form. Prompt labels were verified by exact solvers and an independently implemented parser, which is not the same as a human audit.
- The alignment effect replicates and extends earlier work, most directly Klein (2026).

## If something looks wrong

| Symptom | Action |
| --- | --- |
| UNAVAILABLE on every result page | A bound file has changed. Run `git status`, restore the committed files and reload |
| Port already in use | Choose another number after `--server.port` |
| Package error at launch | Run `uv sync --locked --python 3.12` in `explorer/`. This may need a network connection |
| A wide table is cut on a phone | Scroll the table sideways |
