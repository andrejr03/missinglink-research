"""The local MissingLink Research Explorer entry point."""
import streamlit as st

from components import ASSETS
from empirical_reader import load_release
from views import findings, lab, methods, semantic

st.set_page_config(page_title="MissingLink Research Explorer", page_icon="🔗", layout="wide")
st.html(ASSETS / "style.css")
release = load_release()


def structural():
    findings.structure(release)
    st.divider()
    methods.structural_design(embedded=True)


def page(action, title, slug, icon, *, default=False):
    return st.Page(action, title=title, url_path=slug, icon=f":material/{icon}:", default=default)


pages = {
    "overview": page(lambda: findings.overview(release, pages), "Research Overview", "overview", "home", default=True),
    "problems": page(lambda: lab.problem_laboratory(release, pages), "Problem Laboratory", "problems", "calculate"),
    "alignment": page(lambda: findings.alignment(release, pages), "Training Alignment", "alignment", "tune"),
    "matched": page(lambda: lab.matched_laboratory(release, pages), "Matched Interventions", "matched", "swap_horiz"),
    "layer": page(lambda: findings.layers(release), "Layer Analysis", "layers", "layers"),
    "structure": page(structural, "Structural Generalisation", "structure", "hub"),
    "controls": page(lambda: findings.controls(release), "Text-only Controls", "controls", "fact_check"),
    "behaviour": page(lambda: findings.behaviour(release), "The Model’s Answers", "behaviour", "compare"),
    "verification": page(lambda: semantic.verification(release, pages), "Answers and Evidence", "verification", "rule"),
    "reproducibility": page(lambda: findings.record(release, pages), "Evidence and Reproducibility", "reproducibility", "link"),
    "limitations": page(lambda: findings.limitations(release), "Limitations and Contributions", "limitations", "info"),
    "prompt": page(methods.prompts, "Prompt Example", "prompt", "compare_arrows"),
    "arithmetic": page(methods.arithmetic, "Price Graph Example", "arithmetic", "account_tree"),
    "confirmatory": page(methods.training, "Confirmatory Design, Not Run", "confirmatory", "lock_clock"),
}
navigation = st.navigation({
    "Exploratory results": [pages[key] for key in ("overview", "problems", "alignment", "matched", "layer", "structure", "controls",
                                                   "behaviour", "verification")],
    "Research record": [pages[key] for key in ("reproducibility", "limitations")],
    "Teaching and design": [pages[key] for key in ("prompt", "arithmetic", "confirmatory")],
}, expanded=True)
st.sidebar.markdown("**MissingLink**")
st.sidebar.caption("Research Explorer · Exploratory study")
navigation.run()
