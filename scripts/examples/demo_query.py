import json
from scripts.APIs.planned_scripts.gbif import GBIFAPI
from scripts.APIs.planned_scripts.symbiota import SymbiotaAPI
from scripts.APIs.planned_scripts.tropicos import TropicosAPI
from scripts.APIs.planned_scripts.index_fungorum import IndexFungorumAPI
from scripts.APIs.planned_scripts.col import COLAPI

from scripts.core.synonyms import SynonymEngine
from scripts.core.aggregator import SpeciesAggregator

# Instantiate APIs
gbif = GBIFAPI()
tropicos = TropicosAPI()
index_fungorum = IndexFungorumAPI()
col = COLAPI()

symbiota_clients = {
    "lichen": SymbiotaAPI("https://lichenportal.org/portal/webservices"),
    "myco": SymbiotaAPI("https://mycoportal.org/portal/webservices"),
    "bryophyte": SymbiotaAPI("https://bryophyteportal.org/portal/webservices"),
    "sernec": SymbiotaAPI("https://sernecportal.org/portal/webservices"),
    "cch2": SymbiotaAPI("https://cch2.org/portal/webservices"),
    "nansh": SymbiotaAPI("https://nansh.org/portal/webservices"),
    "macroalgae": SymbiotaAPI("https://macroalgae.org/portal/webservices"),
}

# Build engines
syn_engine = SynonymEngine(gbif, tropicos, index_fungorum, col)
agg = SpeciesAggregator(gbif, symbiota_clients)

# Query
name = "Acarospora fuscata"
# name = "Cladonia cristatella"
syns = syn_engine.get_synonyms(name)
occ = agg.occurrences(name, syns)

# Write to file instead of printing
output = {
    "query": name,
    "synonyms": syns,
    "occurrences": occ
}

# with open("demo_output.json", "w") as f:
#     json.dump(output, f, indent=2)

with open("reports/demo_results/synonyms.json", "w") as f:
    json.dump(syns, f, indent=2)

with open("reports/demo_results/occurrences_gbif.json", "w") as f:
    json.dump(occ["gbif"], f, indent=2)

with open("reports/demo_results/occurrences_symbiota.json", "w") as f:
    json.dump({k: v for k, v in occ.items() if k != "gbif"}, f, indent=2)

print("Results written to multiple json files in the folder reports/demo_results/")