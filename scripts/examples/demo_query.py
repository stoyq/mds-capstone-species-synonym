import json
import os

# Import the centralized client builder
from scripts.apis_pipe.call_apis import _make_clients

# Core pipeline
from scripts.core.router import TaxonRouter
from scripts.core.synonyms import SynonymEngine
from scripts.core.aggregator import SpeciesAggregator

# change the species names to test and strictness to broad/narrow API search
q_name = "Amanita muscaria"
strictness = False

def run_demo():
    print("Initializing clients...")
    clients = _make_clients()
    
    # Extract the independent taxonomy backbones needed for the SynonymEngine
    gbif = clients.get("gbif")
    tropicos = clients.get("tropicos")
    index_fungorum = clients.get("index_fungorum")
    col = clients.get("col")

    # Build the engines
    print("Building engines...")
    router = TaxonRouter(gbif)
    syn_engine = SynonymEngine(gbif, tropicos, index_fungorum, col)
    agg = SpeciesAggregator(clients=clients, router=router)

    # Choose a query that spans both taxonomy and occurrence systems
    query_name = q_name
    print(f"\n--- Running Pipeline for: {query_name} ---")

    # 1. Route the query to determine appropriate databases
    print("Routing query...")
    selected_apis = router.route(query_name, strict=strictness)
    print(f"Databases selected: {selected_apis}")

    # 2. Get Synonyms (Returns the new rich dictionaries with metadata)
    print("Fetching synonyms and metadata...")
    synonyms_data = syn_engine.get_synonyms(query_name)
    
    # Extract just the string names to pass into the aggregator
    synonym_strings = []
    seen = {query_name.lower()}
    for s in synonyms_data:
        nm = s.get("name")
        if nm and nm.lower() not in seen:
            seen.add(nm.lower())
            synonym_strings.append(nm)

    # Fetch Unofficial Synonyms from Symbiota Portals ---
    print("Scraping unofficial synonyms from Symbiota portals...")
    symbiota_synonyms_data = {}
    for key, client in clients.items():
        if key.startswith("symbiota_") and hasattr(client, "synonyms"):
            try:
                # Call the scraper we built in symbiota.py
                s_syns = client.synonyms(query_name)
                # Only save it if it actually found something
                if s_syns:
                    symbiota_synonyms_data[key] = s_syns
            except Exception as e:
                symbiota_synonyms_data[key] = [{"error": f"Scrape failed: {e}"}]

    # 3. Get Occurrences (Returns the new {"status": "success", "data": [...]} format)
    print("Fetching occurrences and images...")
    occurrences_data = agg.occurrences(
        name=query_name, 
        synonyms=synonym_strings, 
        apis=selected_apis, 
        limit=5  # Keep the limit small for the demo output
    )

    # 4. Save the results for the team to review
    print("\nWriting results to JSON files...")
    
    # Ensure the output directory exists
    os.makedirs("reports/demo_results", exist_ok=True)

    # Save Official Synonyms
    with open("reports/demo_results/synonyms_official.json", "w", encoding="utf-8") as f:
        json.dump(synonyms_data, f, indent=2)

    # Save Symbiota Synonyms ---
    with open("reports/demo_results/synonyms_symbiota.json", "w", encoding="utf-8") as f:
        json.dump(symbiota_synonyms_data, f, indent=2)

    # Save GBIF Occurrences
    if "gbif" in occurrences_data:
        with open("reports/demo_results/occurrences_gbif.json", "w", encoding="utf-8") as f:
            json.dump(occurrences_data["gbif"], f, indent=2)

    # Save Symbiota Occurrences (Filter keys starting with "symbiota_")
    symbiota_results = {k: v for k, v in occurrences_data.items() if k.startswith("symbiota_")}
    with open("reports/demo_results/occurrences_symbiota.json", "w", encoding="utf-8") as f:
        json.dump(symbiota_results, f, indent=2)
        
    # Save Independent/Other API Occurrences
    independent_results = {k: v for k, v in occurrences_data.items() if k != "gbif" and not k.startswith("symbiota_")}
    with open("reports/demo_results/occurrences_independent.json", "w", encoding="utf-8") as f:
        json.dump(independent_results, f, indent=2)

    print("Success! Check the 'reports/demo_results/' folder to see the new data structures.")

if __name__ == "__main__":
    run_demo()