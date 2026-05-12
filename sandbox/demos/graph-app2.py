import json
import sys
from pathlib import Path
from urllib.parse import quote

import streamlit as st
import streamlit.components.v1 as components
from pyvis.network import Network

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))

from APIs.call_APIs import call_apis

SOURCE_LABELS = {
    "gbif":           "GBIF",
    "genbank":        "GenBank",
    "mushroomobs":    "Mushroom Observer",
    "mycoportal":     "MyCoPortal",
    "bryophyteportal":"Bryophyte Portal",
    "macroalgae":     "Macroalgae Portal",
}

SOURCE_URLS = {
    "gbif":           "https://www.gbif.org/search?q={}",
    "genbank":        "https://www.ncbi.nlm.nih.gov/search/all/?term={}",
    "mushroomobs":    None,
    "mycoportal":     "https://mycoportal.org/portal/taxa/index.php?taxon={}",
    "bryophyteportal":"https://bryophyteportal.org/portal/taxa/index.php?taxon={}",
    "macroalgae":     "https://macroalgae.org/portal/taxa/index.php?taxon={}",
}

CENTER_COLOR = "#EDE7F6"
CENTER_BORDER = "#7B1FA2"
CENTER_TEXT = "#4A148C"

# Border / accent colour per source (used for borders and edges)
SOURCE_COLORS = {
    "gbif":           "#1565C0",
    "genbank":        "#2E7D32",
    "mushroomobs":    "#BF360C",
    "mycoportal":     "#00838F",
    "bryophyteportal":"#6A1B9A",
    "macroalgae":     "#558B2F",
}
# Lighter fill for DB nodes — dark text readable on all of these
DB_BG_COLORS = {
    "gbif":           "#90CAF9",
    "genbank":        "#A5D6A7",
    "mushroomobs":    "#FFCC80",
    "mycoportal":     "#80DEEA",
    "bryophyteportal":"#CE93D8",
    "macroalgae":     "#C5E1A5",
}
# Even lighter fill for synonym nodes
SYNONYM_COLORS = {
    "gbif":           "#E3F2FD",
    "genbank":        "#E8F5E9",
    "mushroomobs":    "#FFF3E0",
    "mycoportal":     "#E0F7FA",
    "bryophyteportal":"#F3E5F5",
    "macroalgae":     "#F1F8E9",
}
ERROR_COLOR = "#EEEEEE"
ERROR_BORDER = "#9E9E9E"

ROW_HEIGHT = 150      # vertical spacing between source rows
SYN_X_OFFSET = 280   # x of first synonym column (from source center)
SYN_X_SPACING = 110  # x spacing between synonym columns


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
        "smooth": false,
        "color": { "color": "#aaaaaa", "opacity": 0.8 },
        "width": 1.5
      },
      "interaction": {
        "hover": true,
        "tooltipDelay": 150,
        "dragNodes": false,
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
    row = 0
    for source, label in SOURCE_LABELS.items():
        data = results.get(source, {})
        is_error = isinstance(data, str)
        count = len(data) if isinstance(data, dict) else 0
        is_expanded = source in expanded

        if not is_error and count == 0:
            continue

        db_x = 0
        db_y = ROW_HEIGHT * (row + 1)
        row += 1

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
                f"{count} {noun} found"
            )
            bg = DB_BG_COLORS[source]
            border = SOURCE_COLORS[source]
            tooltip = f"{label}: {count} {noun} found"

        url_template = SOURCE_URLS.get(source)
        db_url = url_template.format(quote(query, safe="")) if url_template else None
        if not db_url and not is_error:
            tooltip += "\n(no direct link available for this source)"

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
            url=db_url,
        )
        net.add_edge("center", source)

        if not is_expanded or not isinstance(data, dict):
            continue

        names = list(data.keys())

        for j, name in enumerate(names):
            sx = SYN_X_OFFSET + SYN_X_SPACING * j
            sy = db_y
            node_id = f"{source}|{name}"

            # Binomial names: genus on line 1, epithet(s) on line 2
            parts = name.split()
            if len(parts) >= 2:
                node_label = f"<b><i>{parts[0]}</i></b>\n<b><i>{' '.join(parts[1:])}</i></b>"
            else:
                node_label = f"<b>{name}</b>"

            node_url = url_template.format(quote(name, safe="")) if url_template else None
            tooltip = name
            if node_url:
                tooltip += f"\n{node_url}"
            else:
                tooltip += "\n(no direct link available for this source)"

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
                url=node_url,
            )
            net.add_edge(source, node_id)

    html = net.generate_html()
    click_js = """<script>
(function() {
  var toast = document.createElement("div");
  toast.style.cssText = [
    "position:fixed", "bottom:24px", "left:50%", "transform:translateX(-50%)",
    "background:#333", "color:#fff", "padding:8px 18px", "border-radius:6px",
    "font:13px/1.4 sans-serif", "z-index:9999", "opacity:0",
    "transition:opacity 0.25s", "pointer-events:none"
  ].join(";");
  document.body.appendChild(toast);

  function showToast(msg) {
    toast.textContent = msg;
    toast.style.opacity = "1";
    clearTimeout(toast._t);
    toast._t = setTimeout(function() { toast.style.opacity = "0"; }, 2500);
  }

  network.on("click", function(params) {
    if (params.nodes.length > 0) {
      var node = nodes.get(params.nodes[0]);
      if (node && node.url) {
        window.open(node.url, "_blank");
      } else if (node) {
        showToast("No direct link available for this source");
      }
    }
  });
})();
</script>"""
    return html.replace("</body>", click_js + "\n</body>")


# ── Page setup ────────────────────────────────────────────────────────────────
st.set_page_config(page_title="Species Graph v2", layout="wide")

with st.sidebar:
    st.title("Species Graph")
    query = st.text_input("Species name", placeholder="e.g. Marchantia polymorpha")

if not query.strip():
    st.stop()

with st.sidebar:
    with st.spinner("Querying databases…"):
        results = fetch(query.strip())

expanded = {
    src for src in SOURCE_LABELS
    if isinstance(results.get(src), dict) and results[src]
}

# ── Graph ─────────────────────────────────────────────────────────────────────
html = build_graph(query.strip(), results, expanded)
components.html(html, height=680, scrolling=False)
