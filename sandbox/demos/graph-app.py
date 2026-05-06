import json
import math
import sys
from pathlib import Path
from urllib.parse import quote

import streamlit as st
import streamlit.components.v1 as components
from streamlit_agraph import Config, Edge, Node, agraph

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))

from APIs.call_APIs import call_apis

SOURCE_LABELS = {
    "gbif": "GBIF",
    "genbank": "GenBank",
    "mushroomobs": "Mushroom Observer",
}

# External search URL templates (None = no public link)
SOURCE_URLS = {
    "gbif":        "https://www.gbif.org/search?q={}",
    "genbank":     "https://www.ncbi.nlm.nih.gov/search/all/?term={}",
    "mushroomobs": None,
}

# Visual style
CENTER_COLOR = "#4A148C"
SOURCE_COLORS = {
    "gbif":        "#1565C0",
    "genbank":     "#2E7D32",
    "mushroomobs": "#E65100",
}
SYNONYM_COLORS = {
    "gbif":        "#90CAF9",
    "genbank":     "#A5D6A7",
    "mushroomobs": "#FFCC80",
}
ERROR_COLOR = "#9E9E9E"

# Layout geometry
DB_RADIUS = 250
SYN_RADIUS = 180

DB_ANGLES = {
    "gbif":        -math.pi / 2,
    "genbank":     -math.pi / 2 + 2 * math.pi / 3,
    "mushroomobs": -math.pi / 2 + 4 * math.pi / 3,
}


def _synonym_positions(parent_x: float, parent_y: float, parent_angle: float, count: int):
    if count == 0:
        return []
    if count == 1:
        return [(parent_x + SYN_RADIUS * math.cos(parent_angle),
                 parent_y + SYN_RADIUS * math.sin(parent_angle))]
    positions = []
    for i in range(count):
        angle = parent_angle + math.pi * (i / (count - 1) - 0.5)
        positions.append((
            parent_x + SYN_RADIUS * math.cos(angle),
            parent_y + SYN_RADIUS * math.sin(angle),
        ))
    return positions


def get_external_url(source: str, name: str) -> str | None:
    template = SOURCE_URLS.get(source)
    if template is None:
        return None
    return template.format(quote(name, safe=""))


@st.cache_data(ttl=3600)
def fetch(query: str) -> dict:
    return json.loads(call_apis(query))


def build_graph(query: str, results: dict, expanded: set) -> tuple[list, list]:
    nodes: list[Node] = []
    edges: list[Edge] = []

    nodes.append(Node(
        id="center",
        label=query,
        size=25,
        color=CENTER_COLOR,
        shape="box",
        font={"color": "white", "size": 14},
        title=f"Search: {query}",
        x=0, y=0,
        fixed=True,
    ))

    for source, label in SOURCE_LABELS.items():
        data = results.get(source, {})
        is_error = isinstance(data, str)
        is_expanded = source in expanded
        count = len(data) if isinstance(data, dict) else 0

        angle = DB_ANGLES[source]
        db_x = DB_RADIUS * math.cos(angle)
        db_y = DB_RADIUS * math.sin(angle)

        arrow = "▼" if is_expanded else "▶"
        db_label = f"{label} {arrow} ({count})" if not is_error else f"{label} ⚠"
        tooltip = data if is_error else f"{count} name(s) found — click to {'collapse' if is_expanded else 'expand'}"

        nodes.append(Node(
            id=source,
            label=db_label,
            size=18,
            color=SOURCE_COLORS[source] if not is_error else ERROR_COLOR,
            shape="box",
            font={"color": "white", "size": 12},
            title=tooltip,
            x=db_x, y=db_y,
            fixed=True,
        ))
        edges.append(Edge(source="center", target=source))

        if is_expanded and isinstance(data, dict):
            names = list(data.keys())
            positions = _synonym_positions(db_x, db_y, angle, len(names))
            has_link = SOURCE_URLS[source] is not None
            for name, (sx, sy) in zip(names, positions):
                node_id = f"{source}|{name}"
                nodes.append(Node(
                    id=node_id,
                    label=name,
                    size=8,
                    color=SYNONYM_COLORS[source],
                    shape="ellipse",
                    font={"color": "#1a1a1a", "size": 11},
                    title=name + (" — click to open externally" if has_link else ""),
                    x=sx, y=sy,
                    fixed=True,
                ))
                edges.append(Edge(source=source, target=node_id))

    return nodes, edges


# ── Page setup ────────────────────────────────────────────────────────────────
st.set_page_config(page_title="Species Graph", layout="wide")

if "expanded" not in st.session_state:
    st.session_state.expanded = set()
if "selected_synonym" not in st.session_state:
    st.session_state.selected_synonym = None

with st.sidebar:
    st.title("Species Graph Search")
    query = st.text_input("Species name", placeholder="e.g. Amanita muscaria")
    st.caption("Click a database node to expand/collapse. Click a synonym node to open it externally.")

    # Persist last-clicked synonym link across reruns
    if st.session_state.selected_synonym:
        source, name = st.session_state.selected_synonym
        url = get_external_url(source, name)
        st.divider()
        st.caption("Last selected synonym")
        st.write(f"**{name}**")
        if url:
            st.link_button(f"Open on {SOURCE_LABELS[source]}", url)
        else:
            st.info("Mushroom Observer requires an account — no public link available.")

if not query.strip():
    st.stop()

# Reset on new search
if st.session_state.get("last_query") != query.strip():
    st.session_state.last_query = query.strip()
    st.session_state.expanded = set()
    st.session_state.selected_synonym = None

with st.sidebar:
    with st.spinner("Querying databases…"):
        results = fetch(query.strip())

# ── Graph ─────────────────────────────────────────────────────────────────────
nodes, edges = build_graph(query.strip(), results, st.session_state.expanded)

config = Config(
    width="100%",
    height=650,
    directed=True,
    physics=False,
    hierarchical=False,
    nodeHighlightBehavior=True,
    highlightColor="#FFF176",
)

clicked = agraph(nodes=nodes, edges=edges, config=config)

if clicked in SOURCE_LABELS:
    # DB node → toggle expand/collapse
    if clicked in st.session_state.expanded:
        st.session_state.expanded.discard(clicked)
    else:
        st.session_state.expanded.add(clicked)
    st.rerun()

elif clicked and "|" in clicked:
    # Synonym node → open external URL
    source, name = clicked.split("|", 1)
    st.session_state.selected_synonym = (source, name)
    url = get_external_url(source, name)
    if url:
        components.html(
            f"<script>window.open('{url}', '_blank');</script>",
            height=0,
        )
    st.rerun()
