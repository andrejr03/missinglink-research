# MissingLink research video: narration script

**Version 1.1 · Exploratory research, not peer reviewed · AI-assisted, synthetic narration**

385 words, 178.3 seconds. British English, synthetic voice (Kokoro-82M). The text is identical to the [subtitles](MISSINGLINK-RESEARCH-VIDEO-v1.1.srt).

## 1. Research question (00:00.0 to 00:22.5)

- **00:00.8** A linear probe reads a language model’s internal activity, and is often taken to show what the model represents.
- **00:08.0** But when a probe responds to a prompt edit, is it detecting meaningful information, or exploiting a superficial cue?
- **00:15.2** MissingLink asks: can sensitivity to a cue rise, without immediately destroying discrimination of the target?

## 2. Arithmetic determinacy (00:22.5 to 00:40.9)

- **00:22.9** Facts about a small shop fix some prices, but not others.
- **00:26.6** The pot is linked to a stated price, so it must cost 40 dollars.
- **00:31.0** The shoe is not.
- **00:32.5** Change its price, and every fact still holds.
- **00:35.5** So the correct answer depends on how the facts connect, not on superficial wording.

## 3. Method (00:40.9 to 01:01.2)

- **00:41.2** The study passed 59,136 distinct prompts through Qwen 2.5, a small language model.
- **00:49.7** Linear probes were trained to tell solvable prompts from unsolvable ones.
- **00:54.5** Only one thing varied in training: how often a harmless wording edit agreed with the correct answer.

## 4. Principal result (01:01.2 to 01:32.5)

- **01:01.6** With balanced training, the probe ranks solvable above unsolvable prompts at 0.698. Chance is 0.5.
- **01:10.0** At 75 per cent agreement, it responds strongly to the edit, yet its ranking barely falls, to 0.679.
- **01:18.5** At 100 per cent, ranking drops to 0.513, close to chance.
- **01:24.1** So cue sensitivity rose, while most target discrimination remained.
- **01:28.7** The alignment effect replicates and extends earlier work.

## 5. Matched edits and text controls (01:32.5 to 01:59.2)

- **01:32.9** A matched intervention changes only two tokens, from weight to price. The correct answer stays the same.
- **01:39.5** After perfect alignment, the ranking contrast is 0.48, but the score moves by only 0.04 standard deviations.
- **01:48.8** And a control that only counts name pairs in the text, and never sees the model, also shows the effect.
- **01:55.2** Probe sensitivity alone is not evidence of reasoning.

## 6. Answers and evidence (01:59.2 to 02:25.0)

- **01:59.5** A second study asked two language models to judge 256 prompts, and prove each answer.
- **02:06.6** Both evaluators classified every prompt correctly.
- **02:10.2** But exact arithmetic exposed an invalid proof.
- **02:13.8** Evaluator B’s counterexample leaves out the pen.
- **02:17.3** Add the pen, and the stated facts force its price below zero.
- **02:21.4** Correct answers do not guarantee valid evidence.

## 7. Contribution and limits (02:25.0 to 02:43.9)

- **02:25.4** So report cue sensitivity together with target discrimination.
- **02:29.8** Inspect score shifts beside ranking effects.
- **02:32.8** Compare with text-only controls.
- **02:35.4** And verify the evidence, whatever the model’s confidence.
- **02:39.3** This work is exploratory: one small model, and synthetic problems.

## 8. Closing (02:43.9 to 02:58.3)

- **02:44.2** A probe can become sensitive to a cue, and keep most of its target discrimination.
- **02:49.6** When the cue was always right, target discrimination fell close to chance.
