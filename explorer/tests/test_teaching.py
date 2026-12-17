from hashlib import sha256
import json
from pathlib import Path

import networkx as nx
import pytest
from streamlit.testing.v1 import AppTest

from teaching import M5, STRATUM_PLAN, assignment, graph, prompt_comparison, topology, witness_valid, word_diffs

APP = Path(__file__).parents[1] / "app.py"


def test_teaching_example():
    for key, prefix in {"K0": "73a19dd1870b7a78", "KE": "834e630f6c73d08c"}.items():
        assert sha256(M5["prompts"][key].encode()).hexdigest().startswith(prefix)
    for prompt in M5["prompts"].values():
        assert prompt.endswith("Question: Is there enough information to determine the price of the bag? Answer Yes or No.")
    assert M5["prompts"]["KW"].replace("weighs 8 grams", "costs 8 dollars") == M5["prompts"]["KE"]
    assert M5["prompts"]["KR"].replace("tray costs 8 dollars less", "jacket costs 8 dollars less") == M5["prompts"]["KE"]
    assert all("<mark" in text for text in word_diffs(M5["prompts"]["KW"], M5["prompts"]["KE"]))
    _, inserted = prompt_comparison("K0")
    assert '>The jacket costs 8 dollars less than the dress.</mark> The bag' in inserted


def test_anchor_switch_and_witnesses():
    fixed, free = graph("K0-00"), graph("K0-10")
    assert set(fixed.edges) - set(free.edges) == {("frame", "mirror")}
    assert set(free.edges) - set(fixed.edges) == {("scale", "coin")}
    path = nx.shortest_path(fixed, "frame", "bag")
    assert M5["anchors"]["frame"] + sum(fixed[a][b]["difference"] for a,b in zip(path,path[1:])) == 51
    assert not nx.has_path(free.to_undirected(), "frame", "bag")
    assert all(witness_valid(free, w) for w in M5["witnesses"])
    assert [p["bag"] for p in M5["witnesses"]] == [105, 106]


@pytest.mark.parametrize("arm", ("aligned", "decorrelated", "reversed"))
def test_training_assignments(arm):
    for pattern in range(4):
        observed = {label: sorted(assignment(arm,s,q,pattern) for s in (0,1) for q in (0,1) if (s==q)==label)
                    for label in (True, False)}
        assert observed == {
            "aligned": {True: ["KE"] * 2, False: ["K0"] * 2},
            "reversed": {True: ["K0"] * 2, False: ["KE"] * 2},
            "decorrelated": {True: ["K0", "KE"], False: ["K0", "KE"]},
        }[arm]
    assert sum(STRATUM_PLAN.values()) == 192 and [v//4 for v in STRATUM_PLAN.values()] == [24,12,12]


@pytest.mark.parametrize(("family", "stratum", "distance"), (("F2", "1,1", 3), ("F2", "1,2", 4),
                                                             ("F2L", "2,3", 6), ("F2L", "3,2", 6)))
def test_endpoint_switch(family, stratum, distance):
    a, _ = topology(family, False, stratum)
    b, _ = topology(family, True, stratum)
    assert dict(a.degree) == dict(b.degree)
    assert nx.shortest_path_length(a, "A", "Q") == distance
    assert not nx.has_path(b, "A", "Q")
    left = set(nx.single_source_shortest_path_length(a, "A", cutoff=2))
    right = set(nx.single_source_shortest_path_length(a, "Q", cutoff=2))
    assert bool(left & right) == (family == "F2")
    if family == "F2L":
        assert not any(a.has_edge(s,t) for s in left for t in right)


def test_app_opens_on_the_research_question():
    test = AppTest.from_file(str(APP)).run()
    assert not test.exception
    assert test.title[0].value == "Can a probe follow a cue and still track its target?"
    assert any("EXPLORATORY" in element.proto.body for element in test.get("html"))


def test_confirmatory_design_is_shown_without_a_result():
    def run():
        from views.methods import training
        training()

    shown = AppTest.from_function(run).run()
    assert not shown.exception and any("NOT RUN" in e.proto.body for e in shown.get("html"))
    assert not shown.get("plotly_chart") and any("holds no result" in e.proto.body for e in shown.get("html"))


@pytest.mark.parametrize(("family", "message"), [
    ("F2", "They already overlap."),
    ("F2L", "No single edge joins the two disjoint neighbourhoods."),
])
def test_one_edge_inspection_draws_real_frontiers(family, message):
    def render_design():
        from views.methods import structural_design
        structural_design()

    app = AppTest.from_function(render_design).run()
    app.radio[0].set_value(family).run()
    baseline = json.loads(app.get("plotly_chart")[0].proto.spec)["data"]
    app.toggle(key="join").set_value(True).run()
    assert not app.exception
    traces = json.loads(app.get("plotly_chart")[0].proto.spec)["data"]
    assert traces[:-1] == baseline
    assert traces[-1]["name"] == "Radius-two frontier"
    assert set(traces[-1]["x"]) == ({1, 2} if family == "F2" else {2, 4})
    assert any(message in item.value for item in app.markdown)
    app.toggle[0].set_value(True).run()
    assert any("No single edge joins" in item.value for item in app.markdown)


def test_arithmetic_ui_switch():
    def run():
        from views.methods import arithmetic
        arithmetic()

    app = AppTest.from_function(run).run()
    assert not app.exception
    assert app.get("plotly_chart")
    app.radio[0].set_value("K0-10 · Switched").run()
    assert not app.exception
    assert any("frame stays at $43" in e.proto.body for e in app.get("html"))
    assert any("Two verified positive assignments" == heading.value for heading in app.subheader)
