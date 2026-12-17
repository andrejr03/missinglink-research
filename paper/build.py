"""Build the manuscript from its template and the result files.

    python paper/build.py            figures, Markdown, claims index and PDF
    python paper/build.py --check    rebuild the text in memory and compare it with the stored files

No empirical number is typed into the results. A placeholder names a file, a path and a format, for example
    {{f|A|XPL_TEST_F1>a_same>aligned>mean|3}}   {{ci|A|XPL_TEST_F1>probe>KE/K0>theta|3}}
Every use is written to claims.json with its source. status.json holds the author's status in one place. The PDF step needs
markdown-it-py, Google Chrome (set CHROME to its path) and the STIX Two fonts. Nothing is downloaded."""

import argparse
from hashlib import sha256
import html
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FILES = {"A": "results/study_a/results.json", "S": "results/study_a/separation.json", "D": "results/study_a/design_facts.json",
         "Q": "results/study_a/model_logit.json", "B": "results/study_b/summary.json"}
DATA = {k: json.loads((ROOT / p).read_text()) for k, p in FILES.items()}
DATA["A"] = DATA["A"]["test"]
STATUS = json.loads((HERE / "status.json").read_text())
TARGET = "docs/research/MISSINGLINK_RESEARCH_MANUSCRIPT_v1.1.md"
PDF = "docs/research/MISSINGLINK_RESEARCH_MANUSCRIPT_v1.1.pdf"
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
claims = []


def get(source, path):
    value = DATA[source]
    for part in path.split(">"):
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def num(v, digits):
    return f"{round(v, digits) + 0.0:.{digits}f}".replace("-", "−")


def interval(q, digits):
    return "({}, {})".format(*(num(v, digits) for v in q["ci95_bases_and_panels"]))


KINDS = {"f": num, "n": lambda v, _: f"{v:,}", "pct": lambda v, d: num(100 * v, d), "ci": lambda q, d: f"{num(q['mean'], d)} {interval(q, d)}",
         "shift": lambda q, d: num((q["determinate"] + q["indeterminate"]) / 2, d)}


def render():
    """The manuscript text. Fills claims with every inserted quantity."""
    claims.clear()

    def fill(match):
        kind, source, path, digits = match[1].split("|")
        if kind == "diff":          # difference of the two values as printed, so that a reader can check it
            a, b = (round(get(source, p), int(digits)) for p in path.split(";"))
            text = num(a - b, int(digits))
        else:
            text = KINDS[kind](get(source, path), int(digits))
        claims.append({"text": text, "kind": kind, "source": FILES[source], "path": path})
        return text
    out = re.sub(r"\{\{(.+?)\}\}", fill, (HERE / "manuscript.template.md").read_text())
    out = out.replace("[[status]]", STATUS["status_line"]).replace("[[contribution_statement]]", STATUS["contribution_statement"])
    if "{{" in out or "[[" in out:
        sys.exit("STOP: unresolved placeholder")
    return out


def index():
    return json.dumps({"document": TARGET, "sources_sha256": {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in FILES.values()}, "claims": claims}, indent=1, ensure_ascii=False) + "\n"


# ---------------------------------------------------------------- TeX subset to MathML

SYMBOLS = {"Delta": "Δ", "ne": "≠", "theta": "θ", "sigma": "σ", "succ": "≻", "sum": "∑", "cdot": "·", "in": "∈", "lvert": "|", "rvert": "|"}


def mathml(tex, display=False):
    tokens = re.findall(r"\\[a-zA-Z]+|\\[,;]|[a-zA-Z]|[0-9.]+|\S", tex)

    def group():
        if tokens[0] == "{":
            tokens.pop(0)
            return row("}")
        return atom()

    def atom():
        t = tokens.pop(0)
        if t == r"\frac":
            return f"<mfrac>{group()}{group()}</mfrac>"
        if t == r"\text":
            tokens.pop(0)
            word = []
            while tokens[0] != "}":
                word.append(tokens.pop(0))
            tokens.pop(0)
            return f"<mtext>{''.join(word)}</mtext>"
        if t in (r"\,", r"\;"):
            return '<mspace width="0.25em"/>'
        if t in (r"\bigl", r"\bigr"):
            return f'<mo stretchy="false" minsize="1.4em" maxsize="1.4em">{tokens.pop(0)}</mo>'
        if t.startswith("\\"):
            s = SYMBOLS[t[1:]]
            return f"<mi>{s}</mi>" if s.isalpha() else f"<mo>{s}</mo>"
        if t in "()":
            return f'<mo stretchy="false">{t}</mo>'
        return f"<mi>{t}</mi>" if t.isalpha() else f"<mn>{t}</mn>" if t[0].isdigit() else f"<mo>{html.escape(t.replace('-', '−'))}</mo>"

    def row(end=None):
        out = []
        while tokens and tokens[0] != end:
            a = atom()
            sub = sup = None
            while tokens and tokens[0] in "_^":
                if tokens.pop(0) == "_":
                    sub = group()
                else:
                    sup = group()
            big = a == "<mo>∑</mo>" and display
            if sub and sup:
                tag = "munderover" if big else "msubsup"
                a = f"<{tag}>{a}{sub}{sup}</{tag}>"
            elif sub or sup:
                tag = ("munder" if big else "msub") if sub else ("mover" if big else "msup")
                a = f"<{tag}>{a}{sub or sup}</{tag}>"
            out.append(a)
        if end:
            tokens.pop(0)
        return f"<mrow>{''.join(out)}</mrow>"

    return f'<math display="{"block" if display else "inline"}">{row()}</math>'


# ---------------------------------------------------------------- HTML and PDF


def page(md):
    from markdown_it import MarkdownIt
    stash = []
    md = re.sub(r"(?<=\d) %", "\u00a0%", md)      # keep a number and its percent sign on one line

    def keep(m, display):
        stash.append(mathml(m[1], display))
        return f"MATH{len(stash) - 1}MATH"
    md = re.sub(r"\$\$(.+?)\$\$", lambda m: keep(m, True), md, flags=re.S)
    md = re.sub(r"\$([^$\n]+?)\$", lambda m: keep(m, False), md)
    body = MarkdownIt("commonmark", {"html": True, "typographer": True, "quotes": "“”‘’"}).enable(["table", "smartquotes"]).render(md)
    count = [0]

    def equation(m):
        count[0] += 1
        return f'<div class="eq">MATH{m[1]}MATH<span>({count[0]})</span></div>'
    body = re.sub(r"<p>MATH(\d+)MATH</p>", equation, body)
    body = re.sub(r"MATH(\d+)MATH", lambda m: stash[int(m[1])], body)
    body = re.sub(r"<h([23])>(.*?)</h\1>", lambda m: f'<h{m[1]} id="{re.sub("[^a-z0-9]+", "-", re.sub("<.*?>", "", m[2]).lower()).strip("-")}">{m[2]}</h{m[1]}>', body)

    def figure(m):
        svg = (ROOT / "docs/research" / m[1]).read_text()
        return f'<figure>{svg}<figcaption>{m[2]}</figcaption></figure>'
    body = re.sub(r'<p><img src="([^"]+)"[^>]*></p>\s*<p>(.*?)</p>', figure, body, flags=re.S)
    body = re.sub(r'<p>(<a id="tab-[^"]+"></a>.*?)</p>\s*(<table>.*?</table>)', r'<div class="table"><p class="cap">\1</p>\2</div>', body, flags=re.S)
    body = re.sub(r'(<h2 id="abstract">.*?)(?=<h2 id="1-)', r'<section class="abstract">\1</section>', body, flags=re.S)
    title = re.search(r"<h1>(.*?)</h1>", body)[1]
    return f'<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>{title}</title><meta name="author" content="{STATUS["pdf_author"]}"><meta name="description" content="{STATUS["status_line"]}"><style>{(HERE / "paper.css").read_text().replace("[[page_header]]", STATUS["page_header"])}</style></head><body>{body}</body></html>'


def describe(path, title):
    """Append document information (title, author, subject) as an incremental update. Chrome writes only a title."""
    data = path.read_bytes()
    start, trailer = int(re.findall(rb"startxref\s+(\d+)", data)[-1]), re.findall(rb"trailer\s*<<(.*?)>>", data, re.S)[-1].decode("latin-1")
    info, size = re.search(r"/Info (\d+) 0 R", trailer)[1], re.search(r"/Size (\d+)", trailer)[1]
    root, date = re.search(r"/Root \d+ 0 R", trailer)[0], re.search(rb"/CreationDate \((.*?)\)", data)[1].decode()
    encode = lambda t: "<FEFF" + t.encode("utf-16-be").hex().upper() + ">"  # noqa: E731
    body = f"{info} 0 obj\n<</Title {encode(title)} /Author {encode(STATUS['pdf_author'])} /Subject {encode(STATUS['status_line'])} /CreationDate ({date}) /ModDate ({date})>>\nendobj\n"
    offset = len(data) + 1
    path.write_bytes(data + b"\n" + (body + f"xref\n0 1\n0000000000 65535 f \n{info} 1\n{offset:010} 00000 n \ntrailer\n<</Size {size} /{root[1:]} /Info {info} 0 R /Prev {start}>>\n"
                                     f"startxref\n{offset + len(body)}\n%%EOF\n").encode("latin-1"))


def pdf(markdown):
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "paper.html"
        source.write_text(page(markdown))
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}/profile", "--no-pdf-header-footer", "--generate-pdf-document-outline",
                        f"--print-to-pdf={ROOT / PDF}", source.as_uri()], check=True, capture_output=True, timeout=120)
    describe(ROOT / PDF, re.search(r"^# (.+)", markdown)[1])
    print("pdf", sha256((ROOT / PDF).read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description="Build or check the manuscript.")
    parser.add_argument("--check", action="store_true")
    check, text = parser.parse_args().check, render()
    files = {ROOT / TARGET: text, HERE / "claims.json": index()}
    if check:
        stale = [p.name for p, t in files.items() if not p.exists() or p.read_text() != t]
        print("stale: " + ", ".join(stale) if stale else f"PASS: {len(claims)} quantities match the result files")
        return 1 if stale else 0
    import figures
    figures.main()
    for path, t in files.items():
        path.write_text(t)
    print(len(claims), "quantities inserted from the result files")
    pdf(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
