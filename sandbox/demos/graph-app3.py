import math
import sys
from pathlib import Path
from urllib.parse import quote

import requests
import streamlit as st
import streamlit.components.v1 as components
from pyvis.network import Network

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))
from APIs.GenBank import _efetch_taxa, _esearch_ids

# ── Palette ───────────────────────────────────────────────────────────────────
CENTER_COLOR  = "#EDE7F6"
CENTER_BORDER = "#7B1FA2"
CENTER_TEXT   = "#4A148C"

SOURCE_COLORS = {"gbif": "#1565C0", "genbank": "#2E7D32", "mushroomobs": "#BF360C"}
DB_BG         = {"gbif": "#90CAF9", "genbank": "#A5D6A7", "mushroomobs": "#FFCC80"}
BOX_BG        = {"gbif": "#E3F2FD", "genbank": "#E8F5E9", "mushroomobs": "#FFF3E0"}

SOURCE_LABELS = {
    "gbif":        "GBIF",
    "genbank":     "GenBank",
    "mushroomobs": "Mushroom Observer",
}

# ── Layout ────────────────────────────────────────────────────────────────────
DB_RADIUS  = 320
BOX_OFFSET = 380  # extra distance from DB node to data box

DB_ANGLES = {
    "gbif":        -math.pi / 2,
    "genbank":     -math.pi / 2 + 2 * math.pi / 3,
    "mushroomobs": -math.pi / 2 + 4 * math.pi / 3,
}

GBIF_RANKS   = ["kingdom", "phylum", "class", "order", "family", "genus", "species"]
MAX_PER_SECT = 10
SEP          = "─" * 22

# ── URL helpers ───────────────────────────────────────────────────────────────
_SEARCH_URLS = {
    "gbif":        "https://www.gbif.org/search?q={}",
    "genbank":     "https://www.ncbi.nlm.nih.gov/search/all/?term={}",
    "mushroomobs": None,
}


def _search_url(source: str, query: str) -> str | None:
    tmpl = _SEARCH_URLS.get(source)
    return tmpl.format(quote(query, safe="")) if tmpl else None


def _record_url(source: str, data: dict) -> str | None:
    """Most specific URL for the actual record — used on the data box node."""
    if source == "gbif":
        key = (data.get("match") or {}).get("usageKey")
        return f"https://www.gbif.org/species/{key}" if key else None
    if source == "genbank":
        tid = data.get("taxId")
        return f"https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id={tid}" if tid else None
    return None  # Mushroom Observer has no publicly accessible direct link


def _inject_click_handler(html: str) -> str:
    """Inject a vis.js click handler that opens node.url in a new tab."""
    handler = """
    network.on("click", function(params) {
        if (params.nodes.length > 0) {
            var node = data.nodes.get(params.nodes[0]);
            if (node && node.url) { window.open(node.url, "_blank"); }
        }
    });
    network.on("hoverNode", function(params) {
        var node = data.nodes.get(params.node);
        network.body.container.style.cursor = (node && node.url) ? "pointer" : "default";
    });
    network.on("blurNode", function() {
        network.body.container.style.cursor = "default";
    });
    """
    marker = "var network = new vis.Network(container, data, options);"
    return html.replace(marker, marker + "\n" + handler, 1)


# ── API fetch (full output) ───────────────────────────────────────────────────
def _fetch_gbif(species_name: str) -> dict:
    match_resp = requests.get(
        "https://api.gbif.org/v1/species/match",
        params={"name": species_name, "strict": "true"},
    )
    match_resp.raise_for_status()
    match_data = match_resp.json()

    if match_data.get("matchType") == "NONE":
        return {}

    usage_key    = match_data.get("usageKey")
    match_summary = {
        k: match_data.get(k)
        for k in ("usageKey", "canonicalName", "scientificName", "rank", "status",
                  "confidence", "matchType", "kingdom", "phylum", "class", "order",
                  "family", "genus", "species")
    }

    synonyms_resp = requests.get(
        f"https://api.gbif.org/v1/species/{usage_key}/synonyms",
        params={"limit": 100},
    )
    synonyms_resp.raise_for_status()

    synonyms = [
        {"canonicalName": r.get("canonicalName"), "rank": r.get("rank"),
         "authorship": r.get("authorship")}
        for r in synonyms_resp.json().get("results", [])
        if r.get("canonicalName")
    ]
    return {"match": match_summary, "synonyms": synonyms}


def _fetch_genbank(species_name: str) -> dict:
    primary_ids = _esearch_ids(species_name)
    if not primary_ids:
        return {}

    taxa = _efetch_taxa(primary_ids)
    if not taxa:
        return {}

    taxon  = taxa[0]
    tax_id = taxon.findtext("TaxId", "")
    result = {
        "taxId": tax_id,
        "scientificName": taxon.findtext("ScientificName"),
        "rank": taxon.findtext("Rank"),
        "division": taxon.findtext("Division"),
        "lineage": taxon.findtext("Lineage"),
        "commonNames": [], "synonyms": [], "misspellings": [], "includes": [],
        "infraspecificTaxa": [],
    }

    other_names = taxon.find("OtherNames")
    if other_names is not None:
        for el in other_names:
            text = el.text.strip() if el.text else None
            if el.tag == "CommonName" and text:
                result["commonNames"].append(text)
            elif el.tag == "Synonym" and text:
                result["synonyms"].append(text)
            elif el.tag == "Includes" and text:
                result["includes"].append(text)
            elif el.tag == "Name":
                cde  = el.findtext("ClassCDE", "")
                disp = (el.findtext("DispName") or "").strip()
                if cde == "misspelling" and disp:
                    result["misspellings"].append(disp)

    if tax_id:
        child_ids = _esearch_ids(f"txid{tax_id}[subtree] NOT txid{tax_id}[taxid]")
        if child_ids:
            for sub in _efetch_taxa(child_ids):
                name = sub.findtext("ScientificName")
                rank = sub.findtext("Rank")
                tid  = sub.findtext("TaxId")
                if name and rank and rank != "no rank":
                    result["infraspecificTaxa"].append(
                        {"scientificName": name, "rank": rank, "taxId": tid}
                    )
    return result


def _fetch_mushroomobs(species_name: str) -> dict:
    if not species_name or not species_name.strip():
        return {}

    resp = requests.get(
        "https://mushroomobserver.org/api2/names",
        params={"name": species_name, "format": "json", "detail": "high"},
    )
    resp.raise_for_status()
    data = resp.json()

    if data.get("number_of_records", 0) == 0:
        return {}

    records = []
    for record in data.get("results", []):
        records.append({
            "name": record.get("name"), "rank": record.get("rank"),
            "deprecated": record.get("deprecated"), "misspelled": record.get("misspelled"),
            "commonNames": record.get("common_names", []),
            "synonyms": [
                {"name": s.get("name"), "misspelled": s.get("misspelled"),
                 "deprecated": s.get("deprecated")}
                for s in record.get("synonyms", [])
            ],
        })
    return {"numberOfRecords": data.get("number_of_records"), "records": records}


@st.cache_data(ttl=3600)
def fetch(query: str) -> dict:
    out = {}
    for source, fn in [("gbif", _fetch_gbif), ("genbank", _fetch_genbank),
                        ("mushroomobs", _fetch_mushroomobs)]:
        try:
            out[source] = fn(query)
        except Exception as e:
            out[source] = f"Error: {e}"
    return out


# ── Data box label ────────────────────────────────────────────────────────────
def _section(header: str, items: list, fmt) -> str:
    """Format a labelled section with optional truncation."""
    lines = [f"<b>{header} ({len(items)})</b>"]
    for item in items[:MAX_PER_SECT]:
        lines.append(fmt(item))
    if len(items) > MAX_PER_SECT:
        lines.append(f"  … and {len(items) - MAX_PER_SECT} more")
    return "\n".join(lines)


def _box_label(source: str, data: dict) -> str:
    """Build the full multi-line vis.js HTML label for a data box node."""
    parts = []

    if source == "gbif":
        m    = data.get("match") or {}
        name = m.get("canonicalName", "?")
        mt   = m.get("matchType", "?")
        conf = m.get("confidence", "?")
        stat = m.get("status", "?")
        rank = m.get("rank", "?")
        parts.append(f"<b>{name}</b>\n<i>{mt} · {conf}% confidence · {stat} · {rank}</i>")

        cls = [(r, m[r]) for r in GBIF_RANKS if m.get(r)]
        if cls:
            lines = ["<b>Classification</b>"]
            for r, val in cls:
                lines.append(f"  {r.capitalize()}: {val}")
            parts.append("\n".join(lines))

        synonyms = data.get("synonyms", [])
        if synonyms:
            def fmt_syn(s):
                n = s.get("canonicalName", "?")
                r = s.get("rank") or ""
                a = s.get("authorship") or ""
                return f"  · {n}" + (f"  <i>[{r}]</i>" if r else "")
            parts.append(_section("Synonyms", synonyms, fmt_syn))

    elif source == "genbank":
        sci  = data.get("scientificName", "?")
        rank = data.get("rank", "?")
        div  = data.get("division", "?")
        tid  = data.get("taxId", "?")
        parts.append(f"<b>{sci}</b>\n<i>{rank} · {div} · taxId: {tid}</i>")

        for key, header in [("commonNames", "Common Names"), ("synonyms", "Synonyms"),
                             ("includes", "Includes"), ("misspellings", "Misspellings")]:
            items = data.get(key, [])
            if items:
                flag = " ⚠" if key == "misspellings" else ""
                parts.append(_section(header, items, lambda x, f=flag: f"  · {x}{f}"))

        infra = data.get("infraspecificTaxa", [])
        if infra:
            parts.append(_section(
                "Infraspecific Taxa", infra,
                lambda t: f"  · {t.get('scientificName', '?')}  <i>[{t.get('rank', '?')}]</i>",
            ))

    elif source == "mushroomobs":
        n_rec = data.get("numberOfRecords", 0)
        recs  = data.get("records", [])
        lines = [f"<b>{n_rec} record{'s' if n_rec != 1 else ''}</b>"]
        for rec in recs:
            dep = "  [deprecated]" if rec.get("deprecated") else ""
            lines.append(f"  {rec.get('name', '?')} · {rec.get('rank', '?')}{dep}")
        parts.append("\n".join(lines))

        seen, all_cn, all_syn = set(), [], []
        for rec in recs:
            for cn in rec.get("commonNames", []):
                if cn not in seen:
                    seen.add(cn); all_cn.append(cn)
            for syn in rec.get("synonyms", []):
                n = syn.get("name", "")
                if n and n not in seen:
                    seen.add(n); all_syn.append(syn)

        if all_cn:
            parts.append(_section("Common Names", all_cn, lambda x: f"  · {x}"))

        if all_syn:
            def fmt_syn(s):
                flags = []
                if s.get("deprecated"):  flags.append("deprecated")
                if s.get("misspelled"):  flags.append("⚠")
                tag = f"  <i>[{' · '.join(flags)}]</i>" if flags else ""
                return f"  · {s.get('name', '?')}{tag}"
            parts.append(_section("Synonyms", all_syn, fmt_syn))

    return f"\n{SEP}\n".join(parts)


# ── Graph builder ─────────────────────────────────────────────────────────────
def _node_style(bg, border, text="#111111", min_w=140, max_w=200, min_h=50, fsize=12):
    return dict(
        color={"background": bg, "border": border,
               "highlight": {"background": bg, "border": "#FFF176"}},
        font={"color": text, "size": fsize},
        widthConstraint={"minimum": min_w, "maximum": max_w},
        heightConstraint={"minimum": min_h},
    )


def build_graph(query: str, results: dict, expanded: set) -> str:
    net = Network(height="720px", width="100%", bgcolor="#fafafa")
    net.set_options("""
    var options = {
      "nodes": {
        "shape": "box",
        "font": { "multi": "html", "face": "monospace", "color": "#111111" },
        "borderWidth": 2, "borderWidthSelected": 3,
        "shadow": { "enabled": true, "color": "rgba(0,0,0,0.15)", "size": 5, "x": 2, "y": 2 },
        "margin": { "top": 10, "right": 14, "bottom": 10, "left": 14 }
      },
      "edges": {
        "arrows": { "to": { "enabled": true, "scaleFactor": 0.5 } },
        "smooth": { "type": "curvedCW", "roundness": 0.15 },
        "color": { "color": "#bbbbbb", "opacity": 0.8 },
        "width": 1.5
      },
      "interaction": {
        "hover": true, "tooltipDelay": 150,
        "dragNodes": true, "zoomView": true, "navigationButtons": true
      },
      "physics": { "enabled": false }
    }
    """)

    net.add_node(
        "center",
        label=f"<b>{query}</b>\n<i>Search Query</i>",
        x=0, y=0, title=f"Query: {query}",
        **_node_style(CENTER_COLOR, CENTER_BORDER, CENTER_TEXT, 200, 280, 64, 16),
    )

    for source in ["gbif", "genbank", "mushroomobs"]:
        data   = results.get(source, {})
        slabel = SOURCE_LABELS[source]
        is_err = isinstance(data, str)
        angle  = DB_ANGLES[source]
        db_x   = round(DB_RADIUS * math.cos(angle))
        db_y   = round(DB_RADIUS * math.sin(angle))

        # DB summary node
        if is_err or not data:
            db_label = f"<b>{slabel}</b>\n<i>{'error' if is_err else 'no match'}</i>"
            db_title = str(data) if is_err else "No result found"
            bg, border = "#EEEEEE", "#9E9E9E"
        else:
            db_url = _search_url(source, query)
            link_hint = f"\n🔗 {db_url}" if db_url else ""
            if source == "gbif":
                m    = data.get("match") or {}
                mt   = m.get("matchType", "?")
                conf = m.get("confidence", "?")
                n    = len(data.get("synonyms", []))
                db_label = f"<b>{slabel}</b>\n{mt} · {conf}% · {n} synonym{'s' if n != 1 else ''}"
                db_title = f"Click to search {slabel}{link_hint}"
            elif source == "genbank":
                rank = data.get("rank", "?")
                div  = data.get("division", "?")
                n    = len(data.get("synonyms", []))
                db_label = f"<b>{slabel}</b>\n{rank} · {div} · {n} synonym{'s' if n != 1 else ''}"
                db_title = f"Click to search {slabel}{link_hint}"
            else:
                n_rec = data.get("numberOfRecords", 0)
                n_syn = sum(len(r.get("synonyms", [])) for r in data.get("records", []))
                db_label = f"<b>{slabel}</b>\n{n_rec} record{'s' if n_rec != 1 else ''} · {n_syn} synonym{'s' if n_syn != 1 else ''}"
                db_url   = None
                db_title = "Mushroom Observer — no public direct link"
            bg, border = DB_BG[source], SOURCE_COLORS[source]

        net.add_node(
            source, label=db_label, x=db_x, y=db_y, title=db_title,
            url=db_url if (not is_err and data) else None,
            **_node_style(bg, border, "#111111", 180, 280, 64, 14),
        )
        net.add_edge("center", source)

        if source not in expanded or is_err or not data:
            continue

        # Data box — single node containing all returned data
        box_x   = round(db_x + BOX_OFFSET * math.cos(angle))
        box_y   = round(db_y + BOX_OFFSET * math.sin(angle))
        rec_url = _record_url(source, data)
        box_title = (
            f"Click to open {slabel} record\n{rec_url}"
            if rec_url else f"Full {slabel} data (no direct link available)"
        )

        net.add_node(
            f"{source}|box",
            label=_box_label(source, data),
            x=box_x, y=box_y,
            title=box_title,
            url=rec_url,
            **_node_style(BOX_BG[source], SOURCE_COLORS[source], "#111111", 320, 460, 60, 11),
        )
        net.add_edge(source, f"{source}|box")

    return _inject_click_handler(net.generate_html())


# ── Streamlit UI ──────────────────────────────────────────────────────────────
st.set_page_config(page_title="Species Graph v3", layout="wide")

with st.sidebar:
    st.title("Species Graph")
    query = st.text_input("Species name", placeholder="e.g. Amanita muscaria")

if not query.strip():
    st.stop()

if st.session_state.get("last_query") != query.strip():
    st.session_state.last_query = query.strip()

with st.sidebar:
    with st.spinner("Querying databases…"):
        results = fetch(query.strip())

    st.divider()
    st.caption("Expand data boxes")
    expanded = set()
    for src, slabel in SOURCE_LABELS.items():
        data = results.get(src, {})
        if isinstance(data, dict) and data:
            if st.checkbox(slabel, value=True):
                expanded.add(src)

    # ── Source links ──────────────────────────────────────────────────────────
    for src in ["gbif", "genbank", "mushroomobs"]:
        data = results.get(src, {})
        if not isinstance(data, dict) or not data:
            continue
        st.divider()
        st.caption(f"{SOURCE_LABELS[src]} source")
        rec_url    = _record_url(src, data)
        search_url = _search_url(src, query.strip())
        if rec_url:
            st.link_button("Open record", rec_url, use_container_width=True)
        if search_url:
            st.link_button("Open search result", search_url, use_container_width=True)
        if not rec_url and not search_url:
            st.info("No public link available.")

html = build_graph(query.strip(), results, expanded)
components.html(html, height=750, scrolling=False)
