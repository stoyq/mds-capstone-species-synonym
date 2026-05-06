import requests
import streamlit as st

GBIF_BASE = "https://api.gbif.org/v1"
CONFIDENCE_THRESHOLD = 75


@st.cache_data(ttl=3600)
def _species_match(name: str) -> dict:
    resp = requests.get(
        f"{GBIF_BASE}/species/match",
        params={"name": name, "strict": "false"},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


@st.cache_data(ttl=3600)
def _species_suggest(q: str, limit: int = 10) -> list[dict]:
    resp = requests.get(
        f"{GBIF_BASE}/species/suggest",
        params={"q": q, "limit": limit, "rank": "SPECIES"},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def _match_label(match_type: str, confidence: int) -> str:
    if match_type == "EXACT":
        return f"Exact match · {confidence}% confidence"
    if match_type == "FUZZY":
        return f"Fuzzy match · {confidence}% confidence"
    return f"{match_type} · {confidence}% confidence"


def _pick_suggestion(name: str) -> None:
    st.session_state.search_query = name


# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(page_title="GBIF Species Search", page_icon="🍄", layout="centered")
st.title("GBIF Species Search")
st.caption(
    "Search the GBIF Backbone Taxonomy. Supports misspellings, partial names, and common names."
)

# ── Session state ─────────────────────────────────────────────────────────────
if "search_query" not in st.session_state:
    st.session_state.search_query = ""

# ── Search bar ────────────────────────────────────────────────────────────────
query: str = st.text_input(
    "Species name",
    key="search_query",
    placeholder="e.g. Amanita muscaria",
    label_visibility="collapsed",
)

# ── Search logic ──────────────────────────────────────────────────────────────
if not query.strip():
    st.stop()

with st.spinner("Searching GBIF…"):
    try:
        match = _species_match(query.strip())
        suggestions = _species_suggest(query.strip())
    except requests.RequestException as exc:
        st.error(f"GBIF API error: {exc}")
        st.stop()

match_type: str = match.get("matchType", "NONE")
confidence: int = match.get("confidence", 0)
has_good_match: bool = match_type in ("EXACT", "FUZZY") and confidence >= CONFIDENCE_THRESHOLD

st.divider()

# ── Match result ──────────────────────────────────────────────────────────────
if has_good_match:
    usage_key = match.get("usageKey")
    species_name = match.get("species", "Unknown")
    authorship = match.get("authorship", "")

    left, right = st.columns([3, 2])
    with left:
        st.subheader(f"*{species_name}*")
        if authorship:
            st.caption(authorship)
    with right:
        color = "green" if match_type == "EXACT" else "orange"
        st.markdown(
            f":{color}[**{_match_label(match_type, confidence)}**]",
            unsafe_allow_html=False,
        )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Kingdom", match.get("kingdom") or "—")
    c2.metric("Phylum", match.get("phylum") or "—")
    c3.metric("Family", match.get("family") or "—")
    c4.metric("Status", match.get("status") or "—")

    if usage_key:
        st.link_button("View on GBIF", f"https://www.gbif.org/species/{usage_key}")

elif match_type == "HIGHERRANK":
    st.info(
        f"No species-level match found. "
        f"Closest hit: **{match.get('canonicalName', '?')}** "
        f"({match.get('rank', '?').lower()}, {confidence}% confidence)."
    )
else:
    st.warning(f"No match found for **{query}** in the GBIF Backbone Taxonomy.")

# ── Suggestions ───────────────────────────────────────────────────────────────
if suggestions:
    # Deduplicate by canonical name; prefer ACCEPTED entries
    seen: set[str] = set()
    unique: list[dict] = []
    for s in sorted(suggestions, key=lambda x: x.get("status") != "ACCEPTED"):
        name = s.get("canonicalName", "")
        if name and name not in seen:
            seen.add(name)
            unique.append(s)

    heading = "Other species you might mean:" if has_good_match else "Did you mean?"
    st.subheader(heading)

    for s in unique:
        name = s.get("canonicalName", "")
        family = s.get("family", "")
        status = s.get("status", "")
        key = s.get("key")

        btn_col, meta_col = st.columns([2, 3])
        with btn_col:
            if st.button(name, key=f"sug_{key}", use_container_width=True):
                _pick_suggestion(name)
                st.rerun()
        with meta_col:
            parts = [p for p in (family, status) if p]
            st.caption(" · ".join(parts) if parts else "")

elif not has_good_match:
    st.info("No suggestions available for this query.")
