# scripts/apis_pipe/call_apis.py

import json
from typing import Optional, List

# import API client implementations
from scripts.apis_pipe.gbif import GBIFAPI
from scripts.apis_pipe.tropicos import TropicosAPI
from scripts.apis_pipe.symbiota import SymbiotaAPI
from scripts.apis_pipe.index_fungorum import IndexFungorumAPI
from scripts.apis_pipe.col import COLAPI
from scripts.apis_pipe.genbank import GenBankAPI
from scripts.apis_pipe.mushroomobs import MushroomObserverAPI

# core pipeline
from scripts.core.router import TaxonRouter
from scripts.core.synonyms import SynonymEngine
from scripts.core.aggregator import SpeciesAggregator

# Flexible alias for source strings
Source = str  

def _make_clients() -> dict:
    """
    Initialize and return a dictionary of all active API clients.
    
    With the modern architecture, class constructors do not perform network 
    requests, so it is safe to instantiate them directly without a wrapper. 
    Network errors are handled gracefully during execution in the core engines.

    Returns:
        dict: A mapping of API string keys to their initialized client instances.
    """
    clients = {
        "gbif": GBIFAPI(),
        "col": COLAPI(),
        "tropicos": TropicosAPI(),
        "index_fungorum": IndexFungorumAPI(),
        "genbank": GenBankAPI(),
        "mushroomobs": MushroomObserverAPI(),
        
        # Symbiota Portals 
        "symbiota_mycoportal": SymbiotaAPI("https://mycoportal.org/portal"),
        "symbiota_lichen": SymbiotaAPI("https://lichenportal.org/portal"),
        "symbiota_bryophyte": SymbiotaAPI("https://bryophyteportal.org/portal"),
        "symbiota_cch2": SymbiotaAPI("https://cch2.org/portal"),
        "symbiota_sernec": SymbiotaAPI("https://sernecportal.org/portal"),
        "symbiota_nansh": SymbiotaAPI("https://nansh.org/portal"),
        "symbiota_swbiodiversity": SymbiotaAPI("https://swbiodiversity.org/portal"),
        "symbiota_macroalgae": SymbiotaAPI("https://macroalgae.org/portal"),
        "symbiota_pterido": SymbiotaAPI("https://pteridoportal.org/portal"),
        "symbiota_neherbaria": SymbiotaAPI("https://neherbaria.org/portal"),
        "symbiota_midatlantic": SymbiotaAPI("https://midatlanticherbaria.org/portal"),
        "symbiota_portals": SymbiotaAPI("https://symbiota.org/symbiota-portals") 
    }
    return clients

def call_apis(query: str, sources: Optional[List[Source]] = None, limit: int = 20) -> str:
    """
    Orchestrate the synonym and occurrence retrieval for requested sources.

    Initializes the required pipeline engines and routes the query. It strips 
    down the complex synonym dictionaries to feed plain strings into the aggregator, 
    and returns the final occurrence data as a JSON string.

    Args:
        query (str): The scientific name to search.
        sources (Optional[List[str]]): An explicit list of API keys to query. 
            If None, the TaxonRouter will dynamically determine the best sources.
        limit (int): The maximum number of occurrence records to retrieve per API.

    Returns:
        str: A JSON-formatted string containing the occurrence results, keyed by API.
    """
    clients = _make_clients()

    # Initialize engines with required clients
    router = TaxonRouter(clients["gbif"])
    syn_engine = SynonymEngine(
        clients["gbif"],
        clients["tropicos"],
        clients["index_fungorum"],
        clients["col"],
    )

    agg = SpeciesAggregator(clients=clients, router=router)

    # 1) Fetch Synonyms (Returns list of complex dictionaries)
    try:
        synonyms_data = syn_engine.get_synonyms(query)
    except Exception as e:
        return json.dumps({"status": "error", "message": f"Synonym lookup failed: {e}"}, indent=2)

    # Extract unique string names to feed to the aggregator
    # The aggregator only requires string names (e.g. ["Amanita muscaria"]), not the full metadata.
    synonyms_list = []
    seen = {query.lower()}
    for s in synonyms_data:
        nm = s.get("name")
        if nm and nm.lower() not in seen:
            seen.add(nm.lower())
            synonyms_list.append(nm)

    # 2) Decide which APIs to query
    selected = sources if sources else router.route(query)

    # 3) Fetch Occurrences
    # The aggregator handles errors natively per client and returns "status" blocks
    try:
        occurrences = agg.occurrences(query, synonyms=synonyms_list, apis=selected, limit=limit)
    except Exception as e:
        return json.dumps({"status": "error", "message": f"Occurrence lookup failed: {e}"}, indent=2)

    # 4) Return unified JSON 
    return json.dumps(occurrences, indent=2)