import json
import sys
from pathlib import Path

import anthropic
import requests
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))

from APIs.GenBank import _efetch_taxa, _esearch_ids

SOURCE_LABELS = {
    "gbif": "GBIF",
    "genbank": "GenBank",
    "mushroomobs": "Mushroom Observer",
}


def _fetch_gbif(species_name: str) -> dict:
    match_resp = requests.get(
        "https://api.gbif.org/v1/species/match",
        params={"name": species_name, "strict": "true"},
    )
    match_resp.raise_for_status()
    match_data = match_resp.json()

    if match_data.get("matchType") == "NONE":
        return {"match": None, "synonyms": []}

    usage_key = match_data.get("usageKey")
    match_summary = {
        k: match_data.get(k)
        for k in (
            "usageKey",
            "canonicalName",
            "scientificName",
            "rank",
            "status",
            "confidence",
            "matchType",
            "kingdom",
            "phylum",
            "class",
            "order",
            "family",
            "genus",
            "species",
        )
    }

    synonyms_resp = requests.get(
        f"https://api.gbif.org/v1/species/{usage_key}/synonyms",
        params={"limit": 100},
    )
    synonyms_resp.raise_for_status()

    synonyms = [
        {
            "canonicalName": r.get("canonicalName"),
            "scientificName": r.get("scientificName"),
            "rank": r.get("rank"),
            "authorship": r.get("authorship"),
        }
        for r in synonyms_resp.json().get("results", [])
    ]

    return {"match": match_summary, "synonyms": synonyms}


def _fetch_genbank(species_name: str) -> dict:
    primary_ids = _esearch_ids(species_name)
    if not primary_ids:
        return {}

    taxa = _efetch_taxa(primary_ids)
    if not taxa:
        return {}

    taxon = taxa[0]
    tax_id = taxon.findtext("TaxId", "")

    result = {
        "taxId": tax_id,
        "scientificName": taxon.findtext("ScientificName"),
        "rank": taxon.findtext("Rank"),
        "division": taxon.findtext("Division"),
        "lineage": taxon.findtext("Lineage"),
        "commonNames": [],
        "synonyms": [],
        "misspellings": [],
        "includes": [],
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
                cde = el.findtext("ClassCDE", "")
                disp = (el.findtext("DispName") or "").strip()
                if cde == "misspelling" and disp:
                    result["misspellings"].append(disp)

    if tax_id:
        child_ids = _esearch_ids(
            f"txid{tax_id}[subtree] NOT txid{tax_id}[taxid]"
        )
        if child_ids:
            for sub_taxon in _efetch_taxa(child_ids):
                name = sub_taxon.findtext("ScientificName")
                rank = sub_taxon.findtext("Rank")
                tid = sub_taxon.findtext("TaxId")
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
        records.append(
            {
                "name": record.get("name"),
                "rank": record.get("rank"),
                "deprecated": record.get("deprecated"),
                "misspelled": record.get("misspelled"),
                "commonNames": record.get("common_names", []),
                "synonyms": [
                    {
                        "name": s.get("name"),
                        "misspelled": s.get("misspelled"),
                        "deprecated": s.get("deprecated"),
                    }
                    for s in record.get("synonyms", [])
                ],
            }
        )

    return {"numberOfRecords": data.get("number_of_records"), "records": records}


@st.cache_data(ttl=3600)
def fetch(query: str) -> dict:
    results = {}
    for source, fn in [
        ("gbif", _fetch_gbif),
        ("genbank", _fetch_genbank),
        ("mushroomobs", _fetch_mushroomobs),
    ]:
        try:
            results[source] = fn(query)
        except Exception as e:
            results[source] = f"Error: {e}"
    return results


def build_system_prompt(query: str, results: dict) -> str:
    return f"""You are a taxonomic assistant helping museum curators interpret species search results.

The following data was retrieved from taxonomic databases for the query "{query}":

{json.dumps(results, indent=2)}

Answer questions based ONLY on this data. You may use general taxonomy knowledge to explain terms and concepts, but do not invent synonyms, sources, or classifications not present in the results. If the data does not contain the answer to a question, say so clearly."""


def stream_chat(messages: list, system_prompt: str):
    client = anthropic.Anthropic()
    with client.messages.stream(
        model="claude-opus-4-7",
        max_tokens=1024,
        system=[
            {
                "type": "text",
                "text": system_prompt,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=messages,
    ) as stream:
        for text in stream.text_stream:
            yield text


st.set_page_config(page_title="Species Search", layout="wide")
st.title("Species Search")

with st.sidebar:
    debug = st.checkbox("Debug mode")

query = st.text_input("Species name", placeholder="e.g. Amanita muscaria")

if not query.strip():
    st.stop()

if st.session_state.get("last_query") != query.strip():
    st.session_state.last_query = query.strip()
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Hi! I am a helpful museum curator assistant! Ask me anything about the results. "
                "For example: What common names are associated with this species?"
            ),
        }
    ]

with st.spinner("Querying databases…"):
    results = fetch(query.strip())

system_prompt = build_system_prompt(query.strip(), results)

if debug:
    with st.expander("Debug — query, results & prompt", expanded=True):
        st.subheader("query")
        st.code(query.strip())
        st.subheader("results")
        st.json(results)
        st.subheader("system prompt")
        st.text_area("", system_prompt, height=300, disabled=True)

st.divider()

col_chat, col_results = st.columns(2)

with col_chat:
    st.subheader("Ask about these results")

    chat_window = st.container(height=500)

    with chat_window:
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    if user_input := st.chat_input("Ask a question about the results…"):
        st.session_state.messages.append({"role": "user", "content": user_input})

        with chat_window:
            with st.chat_message("user"):
                st.markdown(user_input)

            api_messages = [
                {"role": m["role"], "content": m["content"]}
                for m in st.session_state.messages
            ]

            with st.chat_message("assistant"):
                response_text = st.write_stream(stream_chat(api_messages, system_prompt))

        st.session_state.messages.append({"role": "assistant", "content": response_text})

with col_results:
    st.subheader("Database Results")

    # ── GBIF ─────────────────────────────────────────────────────────────────
    gbif_data = results.get("gbif")
    if isinstance(gbif_data, dict):
        match = gbif_data.get("match")
        n_syn = len(gbif_data.get("synonyms", []))
        if match:
            confidence = match.get("confidence", "?")
            match_type = match.get("matchType", "FUZZY")
            gbif_header = (
                f"GBIF — {match_type} match ({confidence}% confidence), "
                f"{n_syn} synonym{'s' if n_syn != 1 else ''}"
            )
        else:
            gbif_header = "GBIF — no match found"
    else:
        gbif_header = "GBIF — error"

    with st.expander(gbif_header):
        if isinstance(gbif_data, dict):
            st.json(gbif_data)
        else:
            st.error(gbif_data or "No data returned.")

    # ── GenBank ───────────────────────────────────────────────────────────────
    genbank_data = results.get("genbank")
    if isinstance(genbank_data, dict) and genbank_data:
        n_syn = len(genbank_data.get("synonyms", []))
        n_infra = len(genbank_data.get("infraspecificTaxa", []))
        rank = genbank_data.get("rank", "unknown rank")
        sci_name = genbank_data.get("scientificName", "?")
        genbank_header = (
            f"GenBank — {rank}: {sci_name}, "
            f"{n_syn} synonym{'s' if n_syn != 1 else ''}, "
            f"{n_infra} infraspecific taxon{'a' if n_infra != 1 else ''}"
        )
    elif isinstance(genbank_data, dict):
        genbank_header = "GenBank — no match found"
    else:
        genbank_header = "GenBank — error"

    with st.expander(genbank_header):
        if isinstance(genbank_data, dict):
            st.json(genbank_data)
        else:
            st.error(genbank_data or "No data returned.")

    # ── Mushroom Observer ─────────────────────────────────────────────────────
    mo_data = results.get("mushroomobs")
    if isinstance(mo_data, dict) and mo_data:
        n_records = mo_data.get("numberOfRecords", 0)
        total_syn = sum(len(r.get("synonyms", [])) for r in mo_data.get("records", []))
        mo_header = (
            f"Mushroom Observer — {n_records} record{'s' if n_records != 1 else ''}, "
            f"{total_syn} synonym{'s' if total_syn != 1 else ''}"
        )
    elif isinstance(mo_data, dict):
        mo_header = "Mushroom Observer — no match found"
    else:
        mo_header = "Mushroom Observer — error"

    with st.expander(mo_header):
        if isinstance(mo_data, dict):
            st.json(mo_data)
        else:
            st.error(mo_data or "No data returned.")
