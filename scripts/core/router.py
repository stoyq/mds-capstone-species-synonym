# scripts/core/router.py

def route_apis(match: dict) -> list[str]:
    """
    Decide which APIs to use based on GBIF backbone classification.
    Returns a list of logical API keys (strings) that the rest of the
    pipeline can interpret (synonyms, occurrences, traits, etc.).
    """

    kingdom = (match.get("kingdom") or "").lower()
    phylum = (match.get("phylum") or "").lower()
    class_ = (match.get("class") or "").lower()
    order = (match.get("order") or "").lower()
    sci_name = (match.get("scientificName") or "").lower()

    apis: list[str] = []

    # --- Always include GBIF as the backbone / baseline ---
    apis.append("gbif")

    # ----------------------
    # Plants (Plantae)
    # ----------------------
    if kingdom == "plantae":
        # Global taxonomic backbones
        apis += ["col", "tropicos"]

        # Pteridophytes (ferns, lycophytes) → PteridoPortal
        if phylum in ("polypodiophyta", "lycophyta") or "pteridophyte" in sci_name:
            apis += ["pteridoportal"]

        # Bryophytes → Bryophyte Portal
        if phylum in ("bryophyta", "marchantiophyta", "anthocerotophyta"):
            apis += ["bryophyte_portal"]

        # Macroalgae → Macroalgae.org
        if "algae" in sci_name or "macroalgae" in sci_name:
            apis += ["macroalgae_portal", "algaebase"]

        # Regional Symbiota plant portals
        apis += [
            "cch2",              # California
            "sernec",            # SE US
            "ne_herbaria",       # NE US
            "midatlantic",       # Mid-Atlantic
            "swbiodiversity",    # SW US
        ]

    # ----------------------
    # Fungi (incl. mushrooms, lichens)
    # ----------------------
    elif kingdom == "fungi":
        # Global fungal taxonomy
        apis += ["index_fungorum"]

        # Lichens (often lichenized fungi) → Lichen Portal
        if "lichen" in sci_name or "cladonia" in sci_name or "peltigera" in sci_name:
            apis += ["lichen_portal"]

        # Mycology collections
        apis += ["mycoportal"]

        # Community / observation platforms
        apis += ["mushroom_observer", "mycomap"]

    # ----------------------
    # Algae (Chromista / Protista)
    # ----------------------
    elif kingdom in ("chromista", "protista"):
        apis += ["algaebase", "macroalgae_portal"]

    # ----------------------
    # Animals (Metazoa)
    # ----------------------
    elif kingdom == "animalia":
        # Fish
        if class_ in ("actinopterygii", "chondrichthyes"):
            apis += ["fishbase"]

        # Insects
        if class_ == "insecta":
            apis += ["antweb"]

        # Vertebrates
        if phylum == "chordata":
            apis += ["vertnet"]

    # ----------------------
    # Bacteria, Archaea, Viruses, etc.
    # ----------------------
    else:
        # For microbes / sequences, GenBank is often relevant
        apis += ["genbank"]

    # ----------------------
    # General occurrence aggregators (cross-cutting)
    # ----------------------
    # These are occurrence-only, not primary taxonomic backbones,
    # but can be queried for almost any group.
    apis += [
        "idigbio",
        "inaturalist",
    ]

    # Deduplicate while preserving order
    seen = set()
    ordered = []
    for a in apis:
        if a not in seen:
            seen.add(a)
            ordered.append(a)

    return ordered


class TaxonRouter:
    """
    Thin wrapper around GBIF backbone + route_apis().
    """

    def __init__(self, gbif_client):
        self.gbif = gbif_client

    def route(self, name: str) -> list[str]:
        match = self.gbif.search(name)
        return route_apis(match)
