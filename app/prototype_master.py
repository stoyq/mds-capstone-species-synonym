"""
Prototype Master — Streamlit skeleton
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Ensure the project root is on sys.path so `scripts` is importable
# regardless of which directory Streamlit is launched from.
_PROJECT_ROOT = Path(__file__).parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from scripts.utils.normalize_strings import normalize_scientific_name  # noqa: E402
from scripts.utils.fuzzy_search import fuzzy_search  # noqa: E402
from scripts.utils.router import ANIMALIA_APIS, PLANTAE_APIS, FUNGI_APIS, TaxonRouter  # noqa: E402
from scripts.APIs_pipe.gbif import GBIFAPI  # noqa: E402
from scripts.APIs_pipe.ebird import eBirdAPI  # noqa: E402
from prototype_master_views import view_table, view_timeline, view_node, view_taxonomy, view_debug

# ── CLI flags ─────────────────────────────────────────────────────────────────
# Usage: streamlit run prototype_master.py -- --debug
_parser = argparse.ArgumentParser(add_help=False)
_parser.add_argument("--debug", action="store_true", default=False)
_cli_args, _ = _parser.parse_known_args()

# ── Search toggle ─────────────────────────────────────────────────────────────
USE_MOCK_DATA: bool = False

# ── Paths ─────────────────────────────────────────────────────────────────────
_APP_DIR = Path(__file__).parent
_SAMPLE_DIR = _APP_DIR.parent / "data" / "sample"

# ── Database sources ──────────────────────────────────────────────────────────
# All unique API keys across every kingdom, in declaration order.
_ALL_APIS: list[str] = list(dict.fromkeys(ANIMALIA_APIS + PLANTAE_APIS + FUNGI_APIS))

_API_LABELS: dict[str, str] = {
    "gbif":                   "GBIF",
    "col":                    "COL",
    "genbank":                "GenBank",
    "ebird":                  "eBird",
    "tropicos":               "Tropicos",
    "index_fungorum":         "Index Fungorum",
    "mushroomobs":            "Mushroom Observer",
    "symbiota_mycoportal":    "MycoPortal",
    "symbiota_lichen":        "Lichen Portal",
    "symbiota_bryophyte":     "Bryophyte Portal",
    "symbiota_cch2":          "CCH2",
    "symbiota_sernec":        "SERNEC",
    "symbiota_nansh":         "NANSH",
    "symbiota_swbiodiversity": "SW Biodiversity",
    "symbiota_macroalgae":    "Macroalgae Portal",
    "symbiota_pterido":       "Pteridophyte Portal",
    "symbiota_neherbaria":    "NE Herbaria",
    "symbiota_midatlantic":   "Mid-Atlantic Herbaria",
}


@st.cache_resource
def _get_router() -> TaxonRouter:
    return TaxonRouter(gbif_client=GBIFAPI())


@st.cache_resource
def _get_ebird() -> eBirdAPI:
    return eBirdAPI()


@st.cache_resource
def _get_gbif_pipeline() -> GBIFAPI:
    return GBIFAPI()


# Maps each router key to its cached client getter.
# Add an entry here whenever a new API is wired up for live search.
_LIVE_CLIENTS: dict[str, callable] = {
    "ebird": _get_ebird,
    "gbif": _get_gbif_pipeline,
}


# ── Search helpers ────────────────────────────────────────────────────────────
class SearchError(ValueError):
    """Raised when a search produces no results or cannot be executed."""


def _query_to_filename(query: str) -> str:
    """Convert a query string to the snake_case filename used in file names.

    Uses normalize_strings for whitespace/casing, then converts to filename format.

    'Amanita muscaria'  →  'amanita_muscaria'
    ' AMANITA  MUSCARIA '  →  'amanita_muscaria'
    """
    normalized = normalize_scientific_name(query)           # strip, collapse whitespace, capitalize first
    filename = normalized.lower().replace(" ", "_")      # lowercase + spaces → underscores
    filename = re.sub(r"[^a-z0-9_]", "", filename)      # strip any remaining non-alphanumeric chars
    return filename


def _list_available_samples() -> list[str]:
    """Return human-readable names for all available sample CSV files."""
    return [
        normalize_scientific_name(f.stem.removeprefix("sample_table_data_").replace("_", " "))
        for f in sorted(_SAMPLE_DIR.glob("sample_table_data_*.csv"))
    ]


def _mock_search(query: str, **kwargs) -> pd.DataFrame:
    """Read the pre-computed sample CSV that matches *query*.

    File naming: data/sample/sample_table_data_{filename}.csv
    e.g. 'Amanita muscaria' → sample_table_data_amanita_muscaria.csv
    """
    csv_path = _SAMPLE_DIR / f"sample_table_data_{_query_to_filename(query)}.csv"
    if not csv_path.exists():
        available = _list_available_samples()
        hint = f"  Available samples: {', '.join(available)}" if available else ""
        raise SearchError(f"No sample data found for '{query}'.{hint}")
    return pd.read_csv(csv_path)


def _live_search(query: str, on_progress=None, sources: list[str] | None = None) -> pd.DataFrame:
    """Call each API in sources (or all registered APIs if sources is None) and combine results."""
    candidates = sources if sources is not None else _ALL_APIS
    active_keys = [k for k in candidates if k in _LIVE_CLIENTS]
    total = len(active_keys)
    all_rows: list[dict] = []
    for done, key in enumerate(active_keys):
        if on_progress:
            on_progress(key, done, total)
        all_rows.extend(_LIVE_CLIENTS[key]().get_synonyms(query))
    if not all_rows:
        raise SearchError(f"No results found for '{query}' across all searched databases.")
    return pd.DataFrame(all_rows)


def run_search(query: str, on_progress=None, sources: list[str] | None = None, **kwargs) -> pd.DataFrame:
    """Dispatch to mock or live backend based on USE_MOCK_DATA."""
    query = normalize_scientific_name(query)
    if not query:
        raise SearchError("Search query must not be empty.")
    return _mock_search(query, **kwargs) if USE_MOCK_DATA else _live_search(query, on_progress=on_progress, sources=sources)

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Prototype Master B",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* Left search-panel: distinct background so it reads as a separate zone */
    [data-testid="stHorizontalBlock"]:first-child
        > [data-testid="stColumn"]:first-child {
        background-color: #eef2f9;
        border-radius: 0.5rem;
        padding: 0.75rem;
    }

    /* Restore visible border on text inputs inside the left panel so they
       don't blend into the coloured background */
    [data-testid="stHorizontalBlock"]:first-child
        > [data-testid="stColumn"]:first-child
        [data-baseweb="input"] {
        background-color: #ffffff;
        border: 1px solid #b0bccf !important;
        border-radius: 0.375rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Session state defaults ────────────────────────────────────────────────────
st.session_state.setdefault("search_results", None)      # pd.DataFrame | None
st.session_state.setdefault("selected_record", None)     # dict | None
st.session_state.setdefault("pinned_records", [])        # list[dict]
st.session_state.setdefault("search_panel_open", True)          # bool
st.session_state.setdefault("debug_mode", _cli_args.debug)      # bool — set via --debug flag
st.session_state.setdefault("active_tab", "Debug" if _cli_args.debug else "Table")
st.session_state.setdefault("last_search_query", "")     # str — backing store for the search field
st.session_state.setdefault("selected_sources", [])      # list[str] — APIs selected for last search
st.session_state.setdefault("_search_error", None)
st.session_state.setdefault("fuzzy_suggestions", None)
st.session_state.setdefault("fuzzy_message", None)
for _key in _ALL_APIS:
    st.session_state.setdefault(f"source_{_key}", True)

# Apply any checkbox state queued by the previous search handler, before widgets render.
if "_pending_source_updates" in st.session_state:
    for _k, _v in st.session_state.pop("_pending_source_updates").items():
        st.session_state[_k] = _v

# When a fuzzy suggestion was clicked, pre-fill the text input and schedule an auto-search.
_auto_search_query = st.session_state.pop("pending_fuzzy_query", None)
if _auto_search_query:
    st.session_state["search_query"] = _auto_search_query

# ── Top-level layout: left panel | right panel ───────────────────────────────
# Column ratio shrinks to a thin strip when the search panel is collapsed.
_panel_open = st.session_state["search_panel_open"]
left_col, right_col = st.columns([1, 3] if _panel_open else [0.07, 0.93])

# Deferred rerun flag — set to True anywhere in the script that needs a rerun,
# then st.rerun() is called once at the very end after all columns have rendered.
# This ensures right_col (and its widgets) always renders before the rerun,
# so widget state like view_mode is never wiped mid-run.
_rerun_needed = False

# ═══════════════════════════════════════════════════════════════════════════
# LEFT — Search panel
# ═══════════════════════════════════════════════════════════════════════════
with left_col:
    # Collapse / expand toggle button — always visible
    _toggle_icon = "◀" if _panel_open else "▶"
    if st.button(_toggle_icon, key="toggle_search_panel", help="Toggle search panel"):
        st.session_state["search_panel_open"] = not _panel_open
        _rerun_needed = True

    if _panel_open:
        st.header("Search")

        # Wrapping in a form means pressing Enter in the text field is
        # equivalent to clicking the Search button.
        #
        # Restore widget state from the backing store if it was wiped (e.g.
        # after the panel was collapsed and the widget didn't render).
        # We can't drop key= on a form input — without it, text typed before
        # submission would be lost on every rerun.
        if st.session_state["_search_error"]:
            st.error(st.session_state["_search_error"])
            st.session_state["_search_error"] = None

        if "search_query" not in st.session_state:
            st.session_state["search_query"] = st.session_state["last_search_query"]

        with st.form("search_form"):
            query = st.text_input(
                label="Search query",
                placeholder="Enter species name (e.g. Amanita muscaria)",
                key="search_query",
            )
            search_btn = st.form_submit_button("Search", width="stretch", type="primary")

        _status_placeholder = st.empty()

        # Error and suggestions sit below the form so the form's position never
        # shifts when they appear or disappear (which would cause a layout flash).
        _fuzzy_msg = st.session_state.get("fuzzy_message")
        _fuzzy_sugg = st.session_state.get("fuzzy_suggestions")
        if _fuzzy_msg:
            st.error(_fuzzy_msg)
        if _fuzzy_sugg:
            st.write("Did you mean?")
            for _sugg in _fuzzy_sugg:
                if st.button(_sugg, key=f"fuzzy_{_sugg}", use_container_width=True):
                    st.session_state["fuzzy_suggestions"] = None
                    st.session_state["fuzzy_message"] = None
                    st.session_state["pending_fuzzy_query"] = _sugg
                    st.rerun()

        with st.expander("Advanced options", expanded=False):
            use_routing = st.checkbox(
                "Choose databases based on kingdom",
                value=True,
                key="use_kingdom_routing",
                help="Powered by GBIF. Automatically selects databases based on the kingdom of the species you search for.",
            )
            st.caption("Databases to search:")
            if st.button("Select all", use_container_width=True, disabled=use_routing):
                st.session_state["_pending_source_updates"] = {
                    f"source_{k}": True for k in _ALL_APIS
                }
                _rerun_needed = True
            if st.button("Unselect all", use_container_width=True, disabled=use_routing):
                st.session_state["_pending_source_updates"] = {
                    f"source_{k}": False for k in _ALL_APIS
                }
                _rerun_needed = True
            for key in sorted(_ALL_APIS, key=lambda k: _API_LABELS.get(k, k)):
                st.checkbox(
                    _API_LABELS.get(key, key),
                    key=f"source_{key}",
                    disabled=use_routing,
                )

    # ── Search handler ────────────────────────────────────────────────────
    # Guard: search_btn / query are only defined when the panel is open.
    if _panel_open and ((search_btn and query) or _auto_search_query):
        # effective_query is either:
        #   - the species name carried over from a clicked "Did you mean?" suggestion
        #     (_auto_search_query, set via pending_fuzzy_query session state), or
        #   - the text the user typed and submitted via the search form (query).
        effective_query = _auto_search_query or query
        st.session_state["fuzzy_suggestions"] = None
        st.session_state["fuzzy_message"] = None
        _proceed_to_search = True

        # Pre-validate manual queries against GBIF before hitting all databases so
        # the progress indicator is never shown for names that don't exist.
        # Skipped for auto-search queries (suggestion clicks) — those came from GBIF.
        if not _auto_search_query:
            try:
                _fuzzy_result = fuzzy_search(effective_query)
                if isinstance(_fuzzy_result, list):
                    # Not an exact match — show suggestions and stop here.
                    _proceed_to_search = False
                    if _fuzzy_result:
                        st.session_state["fuzzy_suggestions"] = _fuzzy_result
                    st.session_state["fuzzy_message"] = (
                        f"No exact species match found for '{effective_query}'."
                    )
                # str return = GBIF exact match → fall through to database search
            except Exception:
                pass  # If the pre-check itself fails, attempt the search anyway.

        if _proceed_to_search:
            # Step 1: determine which databases to search.
            try:
                if st.session_state.get("use_kingdom_routing", False):
                    selected_sources = _get_router().route(effective_query)
                    st.session_state["_pending_source_updates"] = {
                        f"source_{key}": key in selected_sources for key in _ALL_APIS
                    }
                else:
                    selected_sources = [k for k in _ALL_APIS if st.session_state.get(f"source_{k}", True)]
            except Exception as e:
                st.warning(f"Kingdom lookup failed, using all databases. ({e})")
                selected_sources = list(_ALL_APIS)

            # Step 2: read from the selected databases.
            def _on_progress(key: str, done: int, total: int) -> None:
                label = _API_LABELS.get(key, key)
                _status_placeholder.info(f"Searching {label} ({done}/{total} databases searched)")

            try:
                df = run_search(effective_query, on_progress=_on_progress, sources=selected_sources)
                _status_placeholder.empty()
                st.session_state["search_results"] = df
                st.session_state["selected_record"] = None
                st.session_state["last_search_query"] = effective_query
            except SearchError as e:
                _status_placeholder.empty()
                st.session_state["_search_error"] = str(e)

            st.session_state["selected_sources"] = selected_sources

        _rerun_needed = True

# ═══════════════════════════════════════════════════════════════════════════
# RIGHT — Views
# ═══════════════════════════════════════════════════════════════════════════
with right_col:

    _debug_on = st.session_state["debug_mode"]
    _tab_options = (
        ["Debug", "Table", "Timeline", "Node", "Taxonomic"]
        if _debug_on
        else ["Table", "Timeline", "Node", "Taxonomic"]
    )

    # Clamp stored tab to a valid option (e.g. after debug mode is turned off)
    if st.session_state.get("active_tab") not in _tab_options:
        st.session_state["active_tab"] = _tab_options[0]

    active_tab = st.segmented_control(
        "View",
        options=_tab_options,
        key="active_tab",
        label_visibility="collapsed",
    )

    st.divider()

    if active_tab == "Debug":
        view_debug.render()
    elif active_tab == "Table":
        view_table.render()
    elif active_tab == "Timeline":
        view_timeline.render()
    elif active_tab == "Node":
        view_node.render()
    elif active_tab == "Taxonomic":
        view_taxonomy.render()

# ── Deferred rerun ────────────────────────────────────────────────────────────
# Called here — after both columns have fully rendered — so all keyed widgets
# (e.g. view_mode) are registered before the rerun wipes unrendered widget state.
if _rerun_needed:
    st.rerun()
