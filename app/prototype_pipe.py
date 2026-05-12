"""
prototype_pipe.py — Streamlit app for species synonym search
"""
import streamlit as st
import pandas as pd
import re

# Import your core pipeline modules
from scripts.apis_pipe.call_apis import _make_clients
from scripts.core.synonyms import SynonymEngine
from scripts.core.aggregator import SpeciesAggregator
from scripts.utils.fuzzy_search import fuzzy_search

st.set_page_config(page_title="Species Name Synonym Search", layout="wide")
st.title("Species Name Synonym Search")

# If a "Did you mean?" suggestion was clicked on the previous run, pre-fill it
if "pending_query" in st.session_state:
    st.session_state["query_input"] = st.session_state.pop("pending_query")

query = st.text_input(
    "Enter a species name", 
    placeholder="e.g. Amanita muscaria",
    key="query_input" 
)

# Full list of sources (Removed the broken "Symbiota Portals" info page)
source_labels = {
    # GBIF
    "gbif": "GBIF",
        
    # Symbiota portals
    "symbiota_mycoportal": "MyCoPortal", 
    "symbiota_lichen": "Lichen Portal",
    "symbiota_bryophyte": "Bryophyte Portal",
    "symbiota_sernec": "SERNEC",
    "symbiota_cch2": "CCH2",
    "symbiota_nansh": "NANSH",
    "symbiota_swbiodiversity": "SW Biodiversity",
    "symbiota_macroalgae": "Macroalgae.org",
    "symbiota_pterido": "PteridoPortal",
    "symbiota_neherbaria": "NE Herbaria Portal",
    "symbiota_midatlantic": "Mid-Atlantic Herbaria",

    # Independent APIs
    "col": "Catalogue of Life",
    "tropicos": "Tropicos",
    "index_fungorum": "Index Fungorum",
    "genbank": "GenBank",
    "mushroomobs": "Mushroom Observer"
}

with st.expander("Advanced filters"):
    st.write("Sources to query")
    selected_labels = [
        label for label in source_labels.values() if st.checkbox(label, value=True)
    ]

selected_sources = [
    src for src, label in source_labels.items() if label in selected_labels
]

def display_name_for(name: str) -> str:
    """Helper: normalize display of a name (capitalize first char)"""
    if not name: return name
    return name[0].upper() + name[1:]

def clean_occurrence_name(name: str) -> str:
    """Extracts a clean 'Genus species' binomial from messy occurrence strings."""
    if not name: return ""
    
    # 1. Strip out subspecies, varieties, and forms (and everything after them)
    name = re.sub(r'\b(var\.|subsp\.|ssp\.|f\.|fo\.).*', '', name, flags=re.IGNORECASE)
    
    # 2. Grab only the first two words (this naturally drops authors like 'Macbride, 1922')
    words = name.split()
    if len(words) >= 2:
        return f"{words[0]} {words[1]}"
    return name.strip()


if query:
    if not selected_sources:
        st.warning("Select at least one source to query.")
    else:
        with st.spinner("Resolving taxonomy and querying all sources..."):
            clients = _make_clients()
            
            # 1. Get authoritative synonyms using the new Engine
            syn_engine = SynonymEngine(
                clients.get("gbif"), 
                clients.get("tropicos"), 
                clients.get("index_fungorum"), 
                clients.get("col")
            )
            
            try:
                synonyms_data = syn_engine.get_synonyms(query)
            except Exception as e:
                st.error(f"Error fetching synonyms: {e}")
                synonyms_data = []

            # Initialize master lists for the table rows
            unique_names = [query]
            seen_lower = {query.lower()}
            display_names_map = {query.lower(): query}
            
            for s in synonyms_data:
                name = s.get("name")
                if name and name.lower() not in seen_lower:
                    seen_lower.add(name.lower())
                    unique_names.append(name)
                    display_names_map[name.lower()] = name
            
            # 2. Use Aggregator to check which occurrence databases have these names
            agg = SpeciesAggregator(clients=clients)
            syns_only = [n for n in unique_names if n.lower() != query.lower()]
            occ_results = agg.occurrences(name=query, synonyms=syns_only, apis=selected_sources)
            
            # 3. Map names and dynamically add cleanly discovered ones
            source_names_found = {src: set() for src in selected_sources}
            
            for src in selected_sources:
                client = clients.get(src)
                
                # --- Display API Warnings in the App ---
                raw_occ = occ_results.get(src, {})
                if isinstance(raw_occ, dict):
                    if raw_occ.get("status") == "warning":
                        st.warning(raw_occ.get("message"))
                    elif raw_occ.get("status") == "error":
                        st.error(raw_occ.get("message"))
                
                # Check A: Did the SynonymEngine explicitly supply this?
                for s in synonyms_data:
                    if s.get("source", "").lower() in [src.lower(), source_labels.get(src, "").lower()]:
                        source_names_found[src].add(s.get("name", "").lower())

                # Check B: Check the client's native .synonyms() method
                if client and hasattr(client, "synonyms"):
                    try:
                        res = client.synonyms(query)
                        names_to_add = []
                        if isinstance(res, dict):
                            names_to_add = list(res.keys())
                        elif isinstance(res, list):
                            for item in res:
                                if isinstance(item, dict):
                                    nm = item.get("canonicalName") or item.get("name") or item.get("NameText")
                                    if nm: names_to_add.append(nm)
                                elif isinstance(item, str):
                                    names_to_add.append(item)
                        
                        for nm in names_to_add:
                            clean_nm = clean_occurrence_name(nm)
                            if not clean_nm: continue
                            
                            nm_lower = clean_nm.lower()
                            source_names_found[src].add(nm_lower)
                            
                            # If GenBank/MO has a clean new name, create a row for it
                            if nm_lower not in seen_lower:
                                seen_lower.add(nm_lower)
                                unique_names.append(clean_nm)
                                display_names_map[nm_lower] = clean_nm
                    except:
                        pass
                
                # Check C: Check Occurrence Data using the Cleaner
                if isinstance(raw_occ, dict) and "data" in raw_occ:
                    records = raw_occ["data"]
                else:
                    records = raw_occ if isinstance(raw_occ, list) else []

                if isinstance(records, list) and len(records) > 0:
                    source_names_found[src].add(query.lower()) 
                    
                    for rec in records:
                        raw_name = rec.get("scientificName") or rec.get("name") or rec.get("canonicalName") or ""
                        
                        # Clean the garbage off the name before we process it!
                        clean_name = clean_occurrence_name(raw_name)
                        if not clean_name: continue
                        
                        nm_lower = clean_name.lower()
                        source_names_found[src].add(nm_lower)
                        
                        # Match clean occurrence names to our synonym list
                        matched = False
                        for known_name in unique_names:
                            if known_name.lower() == nm_lower: 
                                source_names_found[src].add(known_name.lower())
                                matched = True
                                break
                        
                        # Add completely novel clean names from occurrences as new rows
                        if not matched and nm_lower not in seen_lower:
                            seen_lower.add(nm_lower)
                            unique_names.append(clean_name)
                            display_names_map[nm_lower] = clean_name

                # Check D: Fallback for exact query using search()
                if query.lower() not in source_names_found[src] and client and hasattr(client, "search"):
                    try:
                        res = client.search(query)
                        if res is not None and (not isinstance(res, list) or len(res) > 0): 
                            source_names_found[src].add(query.lower())
                    except:
                        pass

        # 4. Build the UI Table or Trigger Fuzzy Search
        if len(unique_names) == 1 and all(len(s) == 0 for s in source_names_found.values()):
            
            suggestions = fuzzy_search(query)
            
            if not suggestions:
                st.write("No results found, and no spelling suggestions available.")
            elif isinstance(suggestions, str):
                st.write(f"Recognized as **{suggestions}**, but no records were found in the selected databases.")
            else:
                st.write("No exact match found. Did you mean:")
                for suggestion in suggestions:
                    if st.button(suggestion):
                        st.session_state.pending_query = suggestion
                        st.rerun()
        else:
            rows = []
            for name in unique_names:
                name_lower = name.lower()
                is_query = (name_lower == query.lower())
                display_name = display_name_for(display_names_map.get(name_lower, name))
                
                checks = {
                    label: (
                        "✓" if name_lower in source_names_found.get(src, set()) else ""
                    )
                    for src, label in source_labels.items() if label in selected_labels
                }
                
                count = sum(1 for v in checks.values() if v)
                rows.append({
                    "Name": display_name,
                    **checks,
                    "_count": count,
                    "_is_query": is_query,
                })

            rows.sort(key=lambda r: (not r.pop("_is_query"), -r.pop("_count")))
            df = pd.DataFrame(rows)

            def bold_query_row(row):
                style = "font-weight: bold" if row.name == 0 else ""
                return [style] * len(row)

            col_config = {"Name": st.column_config.TextColumn(width="large")}
            for label in selected_labels:
                col_config[label] = st.column_config.TextColumn(width="small")

            st.dataframe(
                df.style.apply(bold_query_row, axis=1),
                hide_index=True,
                width="stretch",
                column_config=col_config,
            )