# Licences

## Original material: MIT

All original material in this repository is under the [MIT License](LICENSE), copyright 2026 André Ramos. This covers the code, paper, documentation, figures, screenshots, thumbnail, captions, synthetic prompts, scores and result files. [docs/RIGHTS.md](docs/RIGHTS.md) lists it path by path.

Two kinds of material were produced with AI systems: files drafted with AI assistance and the answers of the two evaluators in Study B. The MIT License applies to them to the extent that rights exist in them.

## Third-party material

**No third-party source code, model weights, activations, tokenizer files, font files or speech models are included.** The software below is downloaded by the reader from its own source and keeps its own licence.

| Component | Used for | Licence |
| --- | --- | --- |
| [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct), weights and tokenizer | The probed model | Apache-2.0 |
| PyTorch | Experiment | BSD-3-Clause |
| Transformers, Safetensors, Tokenizers | Experiment | Apache-2.0 |
| NumPy | Experiment, intervals | BSD-3-Clause, with bundled parts under 0BSD, MIT, Zlib and CC0-1.0 |
| scikit-learn | Experiment | BSD-3-Clause |
| Jinja2 | Experiment | BSD-3-Clause |
| Streamlit | Explorer | Apache-2.0 |
| Plotly | Explorer | MIT |
| NetworkX, pandas | Explorer | BSD-3-Clause |
| markdown-it-py | Building the paper | MIT |
| pytest | Tests | MIT |

The exact versions, including indirect dependencies, are in [`experiment/requirements.lock`](experiment/requirements.lock) and [`explorer/uv.lock`](explorer/uv.lock).

## Fonts and speech

- The PDF embeds subsets of the fonts needed to display it: STIX Two (SIL Open Font License 1.1) and Helvetica, Lucida Grande, Menlo and Zapf Dingbats from macOS. They are there only to render the document. No font file is distributed.
- The screenshots show Source Sans (SIL Open Font License 1.1), which Streamlit supplies.
- The video is hosted separately. Its narration was generated with [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) (Apache-2.0). The model and voice are not included.

## Cited work

Papers are cited and summarised, not reproduced. Their rights remain with their holders.
