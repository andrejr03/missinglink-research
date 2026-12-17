"""Teaching views. Every example here has a public or design-only source."""
import networkx as nx
import plotly.graph_objects as go
import streamlit as st

from components import BLUE, PALETTE, RUST, TEAL, header, illustration, plot, status, table
from teaching import EDITS, LADDER, M5, PATTERNS, STRATA, STRATUM_PLAN, assignment, graph, prompt_comparison, topology, witness_valid


def prompts():
    header("Teaching example · F1", "Interactive Prompt Explorer",
           "Read two versions of one price problem. The query and its determinacy stay fixed as the wording changes.")
    level = st.radio("Compare with KE", ("K0", "KW", "KR"), horizontal=True)
    label, explanation = EDITS[level]
    status("DETERMINATE", "Fixed query: Is there enough information to determine the price of the bag? Yes, $51 in both cells.")
    left, right = prompt_comparison(level)
    a, b = st.columns(2)
    for col, code, name, content in ((a, level, label, left), (b, "KE", "Independent price fact", right)):
        with col:
            st.subheader(f"{code}-00")
            st.caption(name)
            st.html(f'<div class="ml-prompt">{content}</div>')
    st.write(explanation)
    st.write("KW/KE and KR/KE keep the preamble, slot, sentence count, numeral and token length fixed. "
             "KR/KE also keeps the count of stated price facts fixed. The highlights follow words. "
             "The experiment checks that matched prompts have the same length in tokens.")
    with st.expander("Intervention ladder and matched alternatives"):
        table([{"Level": code, "Design": detail} for code, detail in LADDER])
        illustration("matched-interventions", "The main ladder runs K0 → KQ → KN → KW → KE, with KR and KM alternatives.")
    st.caption("Worked teaching example. It is not one of the study’s test prompts.")


def draw_graph(g, positions, *, key, anchors, target, highlights=None, arrows=False, height=360,
               frontier=(), joining_edges=()):
    fig = go.Figure()
    for a, b, edge in g.edges.data():
        x1, y1 = positions[a]
        x2, y2 = positions[b]
        if arrows:
            fig.add_annotation(x=x2, y=y2, ax=x1, ay=y1, xref="x", yref="y", axref="x", ayref="y",
                               text="", showarrow=True, arrowhead=2, arrowwidth=1.6, arrowcolor=TEAL,
                               standoff=13, startstandoff=13)
            fig.add_annotation(x=(x1+x2)/2, y=(y1+y2)/2, yshift=13, text=f"+{edge['difference']}", showarrow=False)
        else:
            joining = frozenset((a, b)) in joining_edges
            fig.add_scatter(x=[x1,x2], y=[y1,y2], mode="lines",
                            line=dict(color=BLUE if joining else "#688c87", width=4 if joining else 2),
                            hoverinfo="skip", showlegend=False)
    for index, nodes in enumerate(sorted(nx.connected_components(g.to_undirected()), key=lambda c: sorted(c))):
        points = sorted(nodes, key=lambda n: (positions[n], n))
        labels = [f"{n} · ${anchors[n]}" if n in anchors and anchors[n] else n for n in points]
        colors = [RUST if p == target else TEAL if p in anchors else
                  highlights.get(p, PALETTE[index % len(PALETTE)]) if highlights else PALETTE[index % len(PALETTE)]
                  for p in points]
        fig.add_scatter(x=[positions[p][0] for p in points], y=[positions[p][1] for p in points],
                        text=labels, textposition="bottom center", mode="markers+text",
                        marker=dict(color=colors, size=17, symbol=["diamond" if p in anchors else
                                                                  "square" if p == target else "circle" for p in points]),
                        hovertemplate="%{text}<extra>Component %{fullData.name}</extra>",
                        name=str(index+1), cliponaxis=False, showlegend=False)
    if frontier:
        x_frontier, y_frontier = zip(*(positions[node] for node in sorted(frontier)))
        fig.add_scatter(x=x_frontier, y=y_frontier, mode="markers",
                        marker=dict(symbol="circle-open", size=28, color=BLUE, line_width=2),
                        hoverinfo="skip", showlegend=False, name="Radius-two frontier")
    x, y = zip(*positions.values())
    fig.update_xaxes(visible=False, range=[min(x)-.48, max(x)+.48], fixedrange=True)
    fig.update_yaxes(visible=False, range=[min(y)-.48, max(y)+.48], fixedrange=True)
    plot(fig, key=key, height=height)


def arithmetic():
    header("Teaching example · Directed price differences", "Arithmetic Graph Explorer",
           "Follow the price differences from a fixed anchor, then replace one link to free the queried component.")
    cell = st.radio("Core graph state", ("K0-00 · Fixed", "K0-10 · Switched"), horizontal=True).split()[0]
    g = graph(cell)
    if cell == "K0-00":
        status("DETERMINATE", "Frame $43 → mirror $46 → bag $51. Every item in this component has a fixed price.")
    else:
        status("INDETERMINATE", "The frame stays at $43. The component containing the bag has no anchor.")
    positions = dict(zip(("frame", "mirror", "bag", "net", "scale", "coin", "kit", "hat", "jacket", "piano", "tray", "dress"),
                         ((0,3),(1,3),(2,3),(3,3),(0,2),(1,2),(2,2),(3,2),(0,1),(1,1),(2,1),(3,1)), strict=True))
    draw_graph(g, positions, key="arithmetic:price-graph", anchors=M5["anchors"], target="bag", arrows=True, height=325)
    st.caption("Diamond = price anchor. Square = queried bag. Arrows point from the cheaper to the dearer item.")
    groups = []
    for i, nodes in enumerate(sorted(nx.weakly_connected_components(g), key=lambda c: sorted(c)), 1):
        a = sorted(nodes & M5["anchors"].keys())
        groups.append({"Component": i, "Items": ", ".join(sorted(nodes)), "Price anchor": ", ".join(a) or "None"})
    with st.expander("Connected components and exact relationships"):
        table(groups)
        table([{"Cheaper item": a, "Dearer item": b, "Difference in dollars": data["difference"]}
               for a,b,data in g.edges.data()])
    if cell == "K0-10":
        st.subheader("Two verified positive assignments")
        w1, w2 = M5["witnesses"]
        if witness_valid(g, w1) and witness_valid(g, w2):
            table([{"Item": item, "Assignment A ($)": w1[item], "Assignment B ($)": w2[item]}
                   for item in ("mirror", "bag", "net")])
            st.write("Both assignments satisfy every equation. Increasing the entire free component by one dollar "
                     "changes the bag price from $105 to $106 while preserving all its differences.")
            with st.expander("Full positive witness assignments"):
                table([{"Item": n, "A ($)": w1[n], "B ($)": w2[n]} for n in sorted(g)])
    st.caption("Worked teaching example. It is not one of the study’s test prompts.")


def training():
    header("Designed, not run · No results", "Confirmatory Design",
           "A stricter version of the experiment was designed. It has not been run, so this page holds no result.")
    status("NOT_RUN", "Everything else in this Explorer comes from the exploratory study. Nothing here is a confirmatory result, and any later "
                      "report of this design must disclose that the exploratory results were seen first.")
    st.write("The design would use ten training panels, protected test data that stays unread until every choice is fixed, and a decision rule "
             "written in advance. One activation pool would feed three assignments of edits to labels. The exploratory study used twenty panels and "
             "added a 75 % condition. See Training Alignment for its results.")
    arm = st.radio("Training arm", ("Aligned", "Decorrelated", "Reversed"), horizontal=True).lower()
    descriptions = {
        "aligned": "Determinate cells use KE. Indeterminate cells use K0.",
        "decorrelated": "One K0 and one KE cell enter training for each label in every base.",
        "reversed": "Determinate cells use K0. Indeterminate cells use KE. This arm is compared descriptively.",
    }
    status("DESIGN", descriptions[arm])
    pattern = 0
    if arm == "decorrelated":
        pattern = st.selectbox("Example of the four allocation patterns", range(4), format_func=PATTERNS.__getitem__)
    table([{"Switch σ": s, "Query q": q, "Determinacy label": "Determinate" if s==q else "Indeterminate",
            "Available in shared pool": "K0 and KE", "Selected for this arm": assignment(arm,s,q,pattern)}
           for s in (0,1) for q in (0,1)])
    st.subheader("Ten planned training panels")
    st.write("The design conditions on ten realised panels. Each panel is designed for 192 F1 bases "
             "and 768 selected rows per arm. All eight K0 and KE cells are extracted once per base.")
    panel = st.selectbox("Inspect the planned balance in panel", range(10), format_func=lambda p: f"Panel {p}")
    table([{"Panel": panel, "Stratum": s, "Planned bases": n, "Bases per decorrelated pattern": n//4}
           for s,n in STRATUM_PLAN.items()])
    st.write("A seeded permutation allocates each of the four decorrelated patterns to exactly one quarter of "
             "every stratum. The table shows the design counts. Assignments of individual experimental bases "
             "are not shown.")
    st.caption("Design illustration. No data from this design exists.")


def structural_design(*, embedded=False):
    deck = "Switch the connection while holding the query fixed. Compare the shortcuts each family permits."
    if embedded:
        st.subheader("How the harder families differ")
        st.write(deck)
    else:
        header("Design demonstration · Structural transfer", "Structural Generalisation", deck)
    family = st.radio("Graph family", ("F1", "F2", "F2L"), horizontal=True)
    st.write({
        "F1": "A swap-slot change can break the path to the query. Predecessor degree remains a shortcut. "
              "The schematic F1 topology below illustrates the swap. See Price Graph Example for a complete construction.",
        "F2": "Swapping two endpoint names changes which suffix connects to the anchor. "
              "The determinate path has distance three or four, within reach of two-sided radius two.",
        "F2L": "The endpoint switch uses longer chains. The determinate path has distance six, "
               "beyond two radius-two searches even with one additional joining edge.",
    }[family])
    stratum = st.selectbox("Design stratum (s, m)" if family != "F1" else "Illustrative F1 path lengths",
                          STRATA[family], key=f"structure-{family}")
    switched = st.toggle("Switch endpoints" if family != "F1" else "Apply core swap")
    inspect_join = family != "F1" and st.toggle("Inspect the one-edge limit", key="join")
    g, positions = topology(family, switched, stratum)
    anchored = nx.has_path(g, "A", "Q")
    distance = nx.shortest_path_length(g, "A", "Q") if anchored else None
    distances_a = nx.single_source_shortest_path_length(g, "A", cutoff=2)
    distances_q = nx.single_source_shortest_path_length(g, "Q", cutoff=2)
    around_a, around_q = set(distances_a), set(distances_q)
    common = around_a & around_q
    frontier = {node for distances in (distances_a, distances_q)
                for node, hops in distances.items() if hops == 2} if inspect_join else set()
    joining_edges = {frozenset((a, b)) for a in around_a for b in around_q if g.has_edge(a, b)
                     } if inspect_join and not common else set()
    draw_graph(g, positions, key="structure:design:graph", anchors={"A": None}, target="Q",
               highlights={node: BLUE if node in common else TEAL if node in around_a else
                           RUST if node in around_q else "#95a6ab" for node in g}, height=235,
               frontier=frontier, joining_edges=joining_edges)
    status("DESIGN", f"Query Q {'connects' if anchored else 'does not connect'} to anchor A. "
           f"{'Path length: ' + str(distance) + '. ' if distance is not None else ''}"
           f"The radius-two neighbourhoods {'overlap' if common else 'are disjoint'}.")
    st.caption("Schematic teaching example. Diamond · anchor A. Square · query Q. Teal · anchor neighbourhood. "
               "Rust · query neighbourhood. Blue nodes · overlap. Numerical edge offsets are omitted.")
    if inspect_join:
        inspection = ("They already overlap." if common else
                      "A joining edge connects the two disjoint neighbourhoods." if joining_edges else
                      "No single edge joins the two disjoint neighbourhoods.")
        st.write(f"Rings mark nodes exactly two edges from A or Q. {inspection}")
        st.caption("Overlap can certify paths of at most four edges. One existing edge between disjoint "
                   "neighbourhoods extends that limit to five. Connected F2 paths use three or four "
                   "edges. Connected F2L paths use six.")
    with st.expander("What the switch preserves and which shortcuts remain", expanded=True):
        st.write("F2 and F2L preserve statement count, per-slot wording, degrees, raw and token unigram and bigram bags, "
                 "and the specified anonymous local views. Named views can expose the F2 switch at m = 1. "
                 "F2L also preserves paired named radius-two views and the existence of a single joining edge. "
                 "Longer lexical features, long-range names, wider joins and two-sided radius three remain possible. "
                 "F2L is longer and out of distribution for F1-trained readouts.")
        illustration("structural-generalisation", "Schematic family diagrams show how F1, F2 and F2L constrain particular graph shortcuts.")
    st.caption("Design illustration of the problem families.")
    return family
