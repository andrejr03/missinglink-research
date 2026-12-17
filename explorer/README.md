# MissingLink Research Explorer

A local, read-only companion to the [manuscript](../docs/research/MISSINGLINK_RESEARCH_MANUSCRIPT_v1.1.md). It lets you work through the price problems by hand, compare the training conditions, inspect an invalid proof and trace every number to its source. It runs no model, needs no account and makes no request beyond the local server.

![Research Overview](../docs/assets/explorer/v1.1/01-research-overview.png)

New here? Read the [user guide](../docs/research/MISSINGLINK_RESEARCH_EXPLORER_USER_GUIDE_v1.1.md).

## Start

You need [uv](https://docs.astral.sh/uv/) and Python 3.12.

```sh
cd explorer
uv sync --locked --python 3.12
uv run --locked streamlit run app.py
```

Open http://127.0.0.1:8501. The first command downloads the locked packages. After that the app works offline. Run it from `explorer/`, so that Streamlit reads the local configuration, and stop it with Ctrl+C.

## What it shows

| Content | Source | Label |
| --- | --- | --- |
| Results of Study A, Study B and the post hoc analysis | `empirical/v1.1/`, copied from `results/` | EXPLORATORY or POST HOC |
| Worked teaching examples | `fixtures/teaching/` | Teaching example |
| Design of a stricter study that has not been run | `views/methods.py` | NOT RUN, no results |

## Evidence checks

`scripts/build_empirical_release.py` copies values from the published result files into four presentation files and a manifest with the SHA-256 of every source. It computes no new result. The reader holds the digest of that manifest.

```sh
uv run --locked python scripts/build_empirical_release.py --check
```

On each page load the reader checks the digest, the schemas, the relations between estimates, the intervals and denominators, and all 512 evaluator answers by exact arithmetic. It also compares each source file that is present. If anything is missing, altered or inconsistent, every result is withheld and the pages say UNAVAILABLE.

After a deliberate change to a source file, rebuild with `--pin`, which also updates the digest held by the reader.

## Layout

| Path | Role |
| --- | --- |
| `app.py`, `views/`, `components.py`, `charts.py`, `assets/` | Pages, controls, charts and style |
| `empirical_reader.py`, `integrity.py`, `empirical/v1.1/` | The evidence release and its checks |
| `problems.py` | Exact solver for the price problems, standard library only |
| `teaching.py`, `fixtures/teaching/` | Teaching examples |
| `tests/`, `scripts/browser_qa.cjs` | Tests |

## Tests

```sh
uv run --locked pytest -q
```

The optional browser check needs Node.js, Playwright and Google Chrome. With the app running on port 8765:

```sh
node scripts/browser_qa.cjs /path/to/playwright /path/to/screenshots
```

It opens all 14 pages at widths of 1440, 390 and 320 pixels and checks interactions, keyboard use, overflow, chart labels, browser errors and external requests. With `EXPLORER_QA_MODE=refused` it expects a copy whose release has been altered and checks that no result appears.
