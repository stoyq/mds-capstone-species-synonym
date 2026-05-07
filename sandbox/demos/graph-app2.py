import json
import math
import sys
from pathlib import Path
from urllib.parse import quote

import streamlit as st
import streamlit.components.v1 as components
from pyvis.network import Network

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))

from APIs.call_APIs import call_apis

SOURCE_LABELS = {
    "gbif": "GBIF",
    "genbank": "GenBank",
    "mushroomobs": "Mushroom Observer",
}

SOURCE_URLS = {
    "gbif": "https://www.gbif.org/search?q={}",
    "genbank": "https://www.ncbi.nlm.nih.gov/search/all/?term={}",
    "mushroomobs": None,
}

CENTER_COLOR = "#EDE7F6"
CENTER_BORDER = "#7B1FA2"
CENTER_TEXT = "#4A148C"

# Border / accent colour per source (used for borders and edges)
SOURCE_COLORS = {
    "gbif": "#1565C0",
    "genbank": "#2E7D32",
    "mushroomobs": "#BF360C",
}
# Lighter fill for DB nodes — dark text readable on all of these
DB_BG_COLORS = {
    "gbif": "#90CAF9",
    "genbank": "#A5D6A7",
    "mushroomobs": "#FFCC80",
}
# Even lighter fill for synonym nodes
SYNONYM_COLORS = {
    "gbif": "#E3F2FD",
    "genbank": "#E8F5E9",
    "mushroomobs": "#FFF3E0",
}
ERROR_COLOR = "#EEEEEE"
ERROR_BORDER = "#9E9E9E"

DB_RADIUS = 320
SYN_RADIUS = 240

DB_ANGLES = {
    "gbif": -math.pi / 2,
    "genbank": -math.pi / 2 + 2 * math.pi / 3,
    "mushroomobs": -math.pi / 2 + 4 * math.pi / 3,
}


def _synonym_positions(parent_x, parent_y, parent_angle, count):
    if count == 0:
        return []
    if count == 1:
        return [(
            parent_x + SYN_RADIUS * math.cos(parent_angle),
            parent_y + SYN_RADIUS * math.sin(parent_angle),
        )]
    positions = []
    for i in range(count):
        angle = parent_angle + math.pi * (i / (count - 1) - 0.5)
        positions.append((
            parent_x + SYN_RADIUS * math.cos(angle),
            parent_y + SYN_RADIUS * math.sin(angle),
        ))
    return positions


@st.cache_data(ttl=3600)
def fetch(query: str) -> dict:
    return json.loads(call_apis(query))


def build_graph(query: str, results: dict, expanded: set) -> str:
    net = Network(height="650px", width="100%", bgcolor="#fafafa")

    # vis.js options: rectangular boxes, HTML multi-labels, no physics
    net.set_options("""
    var options = {
      "nodes": {
        "shape": "box",
        "font": { "multi": "html", "face": "monospace", "color": "#111111" },
        "borderWidth": 2,
        "borderWidthSelected": 3,
        "shadow": { "enabled": true, "color": "rgba(0,0,0,0.2)", "size": 6, "x": 2, "y": 2 },
        "margin": { "top": 10, "right": 14, "bottom": 10, "left": 14 }
      },
      "edges": {
        "arrows": { "to": { "enabled": true, "scaleFactor": 0.6 } },
        "smooth": { "type": "curvedCW", "roundness": 0.15 },
        "color": { "color": "#aaaaaa", "opacity": 0.8 },
        "width": 1.5
      },
      "interaction": {
        "hover": true,
        "tooltipDelay": 150,
        "dragNodes": true,
        "zoomView": true,
        "navigationButtons": true
      },
      "physics": { "enabled": false }
    }
    """)

    # ── Center node ───────────────────────────────────────────────────────────
    net.add_node(
        "center",
        label=f"<b>{query}</b>\n<i>Search Query</i>",
        color={
            "background": CENTER_COLOR,
            "border": CENTER_BORDER,
            "highlight": {"background": "#D1C4E9", "border": "#7B1FA2"},
        },
        font={"color": CENTER_TEXT, "size": 16},
        widthConstraint={"minimum": 200, "maximum": 260},
        heightConstraint={"minimum": 64},
        x=0, y=0,
        title=f"Query: {query}",
    )

    # ── DB + synonym nodes ────────────────────────────────────────────────────
    for source, label in SOURCE_LABELS.items():
        data = results.get(source, {})
        is_error = isinstance(data, str)
        count = len(data) if isinstance(data, dict) else 0
        is_expanded = source in expanded

        angle = DB_ANGLES[source]
        db_x = int(DB_RADIUS * math.cos(angle))
        db_y = int(DB_RADIUS * math.sin(angle))

        if is_error:
            db_label = f"<b>{label}</b>\n<code>⚠ fetch error</code>"
            bg = ERROR_COLOR
            border = ERROR_BORDER
            tooltip = str(data)
        else:
            arrow = "▼" if is_expanded else "▶"
            noun = "name" if count == 1 else "names"
            db_label = (
                f"<b>{label}</b>\n"
                f"{count} {noun} found  {arrow}"
            )
            bg = DB_BG_COLORS[source]
            border = SOURCE_COLORS[source]
            tooltip = f"{label}: {count} {noun} found"

        net.add_node(
            source,
            label=db_label,
            color={
                "background": bg,
                "border": border,
                "highlight": {"background": bg, "border": "#FFF176"},
            },
            font={"color": "#111111", "size": 14},
            widthConstraint={"minimum": 180, "maximum": 240},
            heightConstraint={"minimum": 64},
            x=db_x, y=db_y,
            title=tooltip,
        )
        net.add_edge("center", source)

        if not is_expanded or not isinstance(data, dict):
            continue

        names = list(data.keys())
        positions = _synonym_positions(db_x, db_y, angle, len(names))

        for name, (sx, sy) in zip(names, positions):
            node_id = f"{source}|{name}"

            # Binomial names: genus on line 1, epithet(s) on line 2
            parts = name.split()
            if len(parts) >= 2:
                node_label = f"<b><i>{parts[0]}</i></b>\n<b><i>{' '.join(parts[1:])}</i></b>"
            else:
                node_label = f"<b>{name}</b>"
            node_label += f"\n<code>{label}</code>"

            url = SOURCE_URLS.get(source)
            tooltip = name
            if url:
                tooltip += f"\n{url.format(quote(name, safe=''))}"

            net.add_node(
                node_id,
                label=node_label,
                color={
                    "background": SYNONYM_COLORS[source],
                    "border": SOURCE_COLORS[source],
                    "highlight": {"background": "#FFF9C4", "border": SOURCE_COLORS[source]},
                },
                font={"color": "#111111", "size": 13},
                widthConstraint={"minimum": 160, "maximum": 220},
                heightConstraint={"minimum": 64},
                x=int(sx), y=int(sy),
                title=tooltip,
            )
            net.add_edge(source, node_id)

    return net.generate_html()


# ── Page setup ────────────────────────────────────────────────────────────────
st.set_page_config(page_title="Species Graph v2", layout="wide")

with st.sidebar:
    st.title("Species Graph")
    query = st.text_input("Species name", placeholder="e.g. Amanita muscaria")

if not query.strip():
    st.stop()

# Reset on new search
if st.session_state.get("last_query") != query.strip():
    st.session_state.last_query = query.strip()
    st.session_state.expanded = set()

with st.sidebar:
    with st.spinner("Querying databases…"):
        results = fetch(query.strip())

    st.divider()

    # Expand/collapse: sidebar multiselect (pyvis iframe can't send click events back)
    available = {
        src: label
        for src, label in SOURCE_LABELS.items()
        if isinstance(results.get(src), dict) and results[src]
    }
    expanded_labels = st.multiselect(
        "Expand sources",
        options=list(available.values()),
        default=list(available.values()),
        help="Choose which databases to show synonyms for.",
    )
    label_to_src = {v: k for k, v in SOURCE_LABELS.items()}
    expanded = {label_to_src[lbl] for lbl in expanded_labels}

    # ── External links for each expanded source ───────────────────────────────
    for src in expanded:
        url_template = SOURCE_URLS.get(src)
        if url_template is None:
            continue
        data = results.get(src, {})
        if not isinstance(data, dict):
            continue
        st.divider()
        st.caption(f"{SOURCE_LABELS[src]} links")
        for name in data:
            st.link_button(
                name,
                url_template.format(quote(name, safe="")),
                use_container_width=True,
            )

# ── Graph ─────────────────────────────────────────────────────────────────────
html = build_graph(query.strip(), results, expanded)
components.html(html, height=680, scrolling=False)
