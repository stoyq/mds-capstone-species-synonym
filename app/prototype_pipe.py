"""
prototype_pipe.py — Streamlit app for species synonym search
"""
import streamlit as st
import pandas as pd
import re
import json

# --- NEW: Import the single, unified backend orchestrator ---
from scripts.apis_pipe.call_apis import call_apis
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

# Full list of sources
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

# Smart vs Manual Toggle
st.markdown("### Search Configuration")
search_mode = st.radio(
    "Database Selection Mode:",
    ["🧠 Smart Routing (Auto-detect by Kingdom)", "🛠️ Manual Selection"],
    horizontal=True
)

selected_sources = None # Default to None so call_apis uses the Router!
selected_labels = []

if search_mode == "🛠️ Manual Selection":
    with st.expander("Advanced filters (Source Databases)", expanded=True):
        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("### 🌍 Global Backbone")
            if st.checkbox(source_labels["gbif"], value=True):
                selected_labels.append(source_labels["gbif"])

        with col2:
            st.markdown("### 🌿 Symbiota Portals")
            for key, label in source_labels.items():
                if key.startswith("symbiota_"):
                    # Default Symbiota to False in manual mode so it isn't overwhelming
                    if st.checkbox(label, value=False): 
                        selected_labels.append(label)

        with col3:
            st.markdown("### 🔬 Independent APIs")
            independent_keys = ["col", "tropicos", "index_fungorum", "genbank", "mushroomobs"]
            for key in independent_keys:
                if st.checkbox(source_labels[key], value=False):
                    selected_labels.append(source_labels[key])

    selected_sources = [
        src for src, label in source_labels.items() if label in selected_labels
    ]
else:
    st.caption("The pipeline will automatically analyze the species and query the most relevant databases.")

def display_name_for(name: str) -> str:
    """Helper: normalize display of a name (capitalize first char)"""
    if not name: return name
    return name[0].upper() + name[1:]

def clean_occurrence_name(name: str) -> str:
    """Extracts a clean 'Genus species' binomial from messy occurrence strings."""
    if not name: return ""
    
    # 1. Strip out subspecies, varieties, and forms (and everything after them)
    name = re.sub(r'\b(var\.|subsp\.|ssp\.|f\.|fo\.).*', '', name, flags=re.IGNORECASE)
    
    # 2. Grab only the first two words
    words = name.split()
    if len(words) >= 2:
        return f"{words[0]} {words[1]}"
    return name.strip()

def extract_year(text: str) -> int:
    """Extracts a 4-digit year from a messy date or author string."""
    if not text: return 9999
    # Look for a year between 1700 and 2099
    match = re.search(r'\b(1[7-9]\d{2}|20\d{2})\b', str(text))
    return int(match.group(1)) if match else 9999

if query:
    if search_mode == "🛠️ Manual Selection" and not selected_sources:
        st.warning("Select at least one source to query.")
    else:
        with st.spinner("Executing centralized pipeline (fetching synonyms & occurrences)..."):
            
            # --- 1. CALL THE MASTER BACKEND ---
            # If Smart Routing is on, selected_sources is None!
            raw_json = call_apis(query=query, sources=selected_sources, limit=20)
            master_data = json.loads(raw_json)
            
            # Read the Router's mind!
            # If the user used Smart Routing, we dynamically rebuild the UI columns 
            # based on whichever databases the backend actually queried.
            if not selected_sources:
                selected_sources = list(master_data.get("occurrences", {}).keys())
                selected_labels = [source_labels.get(src, src) for src in selected_sources]

            syn_data = master_data.get("synonyms", {})
            occ_data = master_data.get("occurrences", {})

            # --- 2. SETUP TRACKING LISTS ---
            query_clean = clean_occurrence_name(query) or query
            unique_names = [query_clean]
            seen_lower = {query_clean.lower()}
            display_names_map = {query_clean.lower(): query_clean}
            
            source_names_found = {src: set() for src in selected_sources}
            
            # NEW: Track the earliest date and link for each name
            earliest_tracker = {} 

            # NEW: Track the earliest date, author, and link for each name
            earliest_tracker = {} 

            def update_earliest(nm_lower, date_str, author_str, url):
                """Helper to check if a new date is older than our saved date."""
                if not nm_lower or not date_str: return
                year = extract_year(date_str)
                if year == 9999: return # Couldn't find a valid year
                
                current_oldest = earliest_tracker.get(nm_lower, {}).get("year", 9999)
                if year < current_oldest:
                    # FIX: Streamlit LinkColumn breaks if the URL is empty or missing 'http'
                    clean_url = url if (url and isinstance(url, str) and url.startswith("http")) else None
                    
                    earliest_tracker[nm_lower] = {
                        "year": year, 
                        "display_date": date_str, 
                        "author": author_str or "Unknown",
                        "url": clean_url # MUST be None if invalid, not ""
                    }

            def register_name(raw_nm, src_key=None):
                """Helper to clean, track, and map names to their sources."""
                clean_nm = clean_occurrence_name(raw_nm)
                if not clean_nm: return None
                nm_lower = clean_nm.lower()
                
                if nm_lower not in seen_lower:
                    seen_lower.add(nm_lower)
                    unique_names.append(clean_nm)
                    display_names_map[nm_lower] = clean_nm
                    
                if src_key and src_key in source_names_found:
                    source_names_found[src_key].add(nm_lower)
                return nm_lower

            # --- 3. PROCESS THE JSON PAYLOAD ---
            official_accepted_name = None 

            # A. Process Official Synonyms
            for s in syn_data.get("official", []):
                if isinstance(s, dict) and "error" not in s:
                    nm_lower = register_name(s.get("name"))
                    if nm_lower and not official_accepted_name:
                        official_accepted_name = nm_lower

                    # Try to extract a year from the Author or Date string
                    author_val = s.get("author", "")
                    date_val = s.get("date") or author_val
                    url = s.get("url", "")
                    update_earliest(nm_lower, date_val, author_val, url)

                    src_str = s.get("source", "").lower()
                    for active_src in selected_sources:
                        if active_src.lower() in src_str or source_labels.get(active_src, "").lower() in src_str:
                            if nm_lower: source_names_found[active_src].add(nm_lower)

            if not official_accepted_name:
                official_accepted_name = query_clean.lower()

            # B. Process Symbiota Synonyms
            for src, records in syn_data.get("symbiota", {}).items():
                if src in selected_sources:
                    for rec in records:
                        if isinstance(rec, dict) and "error" not in rec:
                            nm_lower = register_name(rec.get("canonicalName"), src)
                            author_val = rec.get("author", "")
                            date_val = rec.get("date") or author_val
                            update_earliest(nm_lower, date_val, author_val, rec.get("url", ""))

            # C. Process Independent Synonyms
            for src, records in syn_data.get("independent", {}).items():
                if src in selected_sources:
                    for rec in records:
                        if isinstance(rec, dict) and "error" not in rec:
                            nm_lower = register_name(rec.get("canonicalName"), src)
                            author_val = rec.get("author", "")
                            date_val = rec.get("date") or author_val
                            update_earliest(nm_lower, date_val, author_val, rec.get("url", ""))

            # Master list to hold image URLs for the gallery
            gallery_images = []

            # D. Process Occurrences & Warnings
            for src in selected_sources:
                raw_occ = occ_data.get(src, {})
                if isinstance(raw_occ, dict):
                    if raw_occ.get("status") == "warning":
                        st.warning(f"{source_labels.get(src)}: {raw_occ.get('message')}")
                    elif raw_occ.get("status") == "error":
                        st.error(f"{source_labels.get(src)}: {raw_occ.get('message')}")
                    records = raw_occ.get("data", [])
                else:
                    records = raw_occ if isinstance(raw_occ, list) else []

                if records and len(records) > 0:
                    source_names_found[src].add(query_clean.lower()) 
                    for rec in records:
                        raw_name = rec.get("scientificName") or rec.get("name") or rec.get("canonicalName")
                        if raw_name: 
                            nm_lower = register_name(raw_name, src)
                            evt_date = str(rec.get("eventDate", ""))
                            occ_url = rec.get("occurrenceID") or rec.get("url") or ""
                            update_earliest(nm_lower, evt_date, "Observation Data", occ_url)

                            # Extract images from the occurrence record!
                            images = rec.get("top_3_images", [])
                            for img_url in images:
                                if img_url and img_url not in gallery_images:
                                    gallery_images.append(img_url)

        # --- 4. BUILD THE SPLIT UI TABLES OR FALLBACK ---
        
        # If we found literally nothing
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
            # Separate the rows into Accepted vs Synonyms ---
            accepted_rows = []
            synonym_rows = []

            for name in unique_names:
                name_lower = name.lower()
                display_name = display_name_for(display_names_map.get(name_lower, name))
                
                checks = {
                    label: ("✓" if name_lower in source_names_found.get(src, set()) else "")
                    for src, label in source_labels.items() if label in selected_labels
                }
                
                count = sum(1 for v in checks.values() if v)
                
                # Fetch the earliest data for this specific row
                historical_data = earliest_tracker.get(name_lower, {})
                earliest_date = historical_data.get("display_date", "Unknown")
                author = historical_data.get("author", "Unknown")
                record_url = historical_data.get("url", None) # Safely pulls None if invalid

                row_data = {
                    "Name": display_name,
                    "Earliest Date": earliest_date, 
                    "Author": author,
                    "Source Link": record_url, 
                    **checks,
                    "_count": count
                }

                if name_lower == official_accepted_name:
                    accepted_rows.append(row_data)
                else:
                    synonym_rows.append(row_data)

            synonym_rows.sort(key=lambda r: -r.pop("_count"))
            for r in accepted_rows: r.pop("_count", None) 

            # Define column configurations
            col_config = {
                "Name": st.column_config.TextColumn(width="medium"),
                "Earliest Date": st.column_config.TextColumn(width="small"),
                "Author": st.column_config.TextColumn(width="medium"),
                "Source Link": st.column_config.LinkColumn(width="small", display_text="View Record")
            }
            
            for label in selected_labels:
                col_config[label] = st.column_config.TextColumn(width="small")

            # Render the Image Gallery
            if gallery_images:
                st.markdown("### 📸 Recent Field Observations")
                # Limit to 3 or 4 images so we don't overwhelm the page
                display_images = gallery_images[:3] 
                
                # Create dynamic columns based on how many images we found
                # By creating 7 columns but only using 3, we force the images to be much smaller!
                cols = st.columns(7)
                for i, img_url in enumerate(display_images):
                    with cols[i]:
                        # Use use_container_width to make them scale beautifully
                        st.image(img_url, use_container_width=True)
                st.divider() # Add a neat line to separate photos from the taxonomy tables

            # Render Accepted Name Table
            st.markdown("### 🟢 Accepted Species Name")
            if accepted_rows:
                df_acc = pd.DataFrame(accepted_rows)
                st.dataframe(df_acc, hide_index=True, width="stretch", column_config=col_config)
            
            # Render Synonyms Table
            if synonym_rows:
                st.markdown("### 📝 Known Synonyms & Aliases")
                df_syn = pd.DataFrame(synonym_rows)
                st.dataframe(df_syn, hide_index=True, width="stretch", column_config=col_config)
            else:
                st.info("No historical synonyms found for this species.")