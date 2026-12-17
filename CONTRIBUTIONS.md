# Contributions

## Author

**André Ramos**, Undergraduate Researcher in Artificial Intelligence and Data Science, Universidade da Beira Interior, Portugal.

André Ramos is the author of this study and takes responsibility for its scientific content and interpretation.

The affiliation identifies the author’s academic institution and does not imply institutional sponsorship, supervision or endorsement.

## Project coordination

A project coordinator commissioned and ran the AI-assisted research sessions and coordinated publication.

## Use of AI systems

AI systems contributed substantially to the experimental design, software implementation and execution, data analysis, literature review and manuscript preparation. Two language models also served as evaluators in Study B.

| Activity | AI system | Extent |
| --- | --- | --- |
| Study design and protocols | Claude Opus 5.5 | Drafted |
| Prompt generator, solvers, experiment and analysis code | Claude Opus 5.5 | Written and run |
| Independently implemented parser | GPT-6.2 Sol, in a separate session without access to the generator | Written |
| Literature checks | Claude Opus 5.5 | Assisted |
| Manuscript, figures, Explorer, video and documentation | Claude Opus 5.5 | Drafted and built |
| Critical review of methods and wording, and final editorial revisions | OpenAI Codex | Assisted |
| Study B, Evaluator A | Claude Opus 5.5 | Answered 256 prompts |
| Study B, Evaluator B | GPT-6.2 Sol, as reported by the person who ran the session | Answered 256 prompts |
| Video narration | Kokoro-82M, a local speech model | Synthetic voice |

**Evaluator A was not independent.** The same system had drafted the study design. Section 6 of the [paper](docs/research/MISSINGLINK_RESEARCH_MANUSCRIPT_v1.1.md) and [`results/study_b/evaluators.json`](results/study_b/evaluators.json) give both evaluators' conditions.

AI systems are tools here, not authors. They cannot take responsibility for the work.

## What was verified, and how

- Prompt labels were verified by exact solvers and an independently implemented parser.
- Every evaluator answer, proof and citation was checked by two programs that share no code.
- The published Study A values can be recalculated from stored scores with [`replay/`](replay/).
- There was no systematic human audit of the prompts, and the work has not been peer reviewed.
