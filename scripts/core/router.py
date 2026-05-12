# API Route Determiner

def route_apis(match: dict, strict: bool = False) -> list[str]:
    """
    Determine the appropriate domain-specific APIs to query based on a taxon's lineage.

    This function acts as the central intelligence of the pipeline. It inspects a 
    taxonomic record (resolved via the GBIF backbone) and uses a series of rules 
    based on Kingdom, Phylum, Class, and specific keywords to generate a targeted 
    list of databases. This prevents the application from wasting time querying 
    plant databases for a fungal species.

    Args:
        match (dict): A taxonomic match dictionary, typically retrieved from the 
            GBIF species match API.
        strict (bool): If True, strictly limits databases to their exact taxonomic 
            domain. If False (default), includes large regional plant herbaria 
            in non-plant searches as a safeguard, because institutions frequently 
            upload historical fungi/lichen data into plant portals.

    Returns:
        list[str]: An ordered, deduplicated list of logical API keys.
    """

    kingdom = (match.get("kingdom") or "").lower()
    phylum = (match.get("phylum") or "").lower()
    class_ = (match.get("class") or "").lower()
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
            apis += ["symbiota_pterido"]

        # Bryophytes → Bryophyte Portal
        if phylum in ("bryophyta", "marchantiophyta", "anthocerotophyta"):
            apis += ["symbiota_bryophyte"]

        # Macroalgae → Macroalgae.org
        if "algae" in sci_name or "macroalgae" in sci_name:
            apis += ["symbiota_macroalgae"]

        # Regional Symbiota plant portals
        apis += [
            "symbiota_cch2",              # California
            "symbiota_sernec",            # SE US
            "symbiota_neherbaria",        # NE US
            "symbiota_midatlantic",       # Mid-Atlantic
            "symbiota_swbiodiversity",    # SW US
            "symbiota_nansh"              # Small Herbaria (Plants)
        ]

    # ----------------------
    # Fungi (incl. mushrooms, lichens)
    # ----------------------
    elif kingdom == "fungi":
        # Global fungal taxonomy
        apis += ["index_fungorum"]

        # Lichens (often lichenized fungi) → Lichen Portal
        if "lichen" in sci_name or "cladonia" in sci_name or "peltigera" in sci_name:
            apis += ["symbiota_lichen"]

        # Mycology collections
        apis += ["symbiota_mycoportal"]

        # Community / observation platforms
        apis += ["mushroomobs"]

    # ----------------------
    # Algae (Chromista / Protista)
    # ----------------------
    elif kingdom in ("chromista", "protista"):
        apis += ["symbiota_macroalgae"]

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
    # SAFEGUARD: The "Bycatch" Catchers
    # ----------------------
    # Large regional herbaria are notorious for containing millions of miscategorized 
    # or historically bundled records (like fungi filed under plants). If we are 
    # not in strict mode, we always query them just in case.
    if not strict:
        apis += [
            "symbiota_sernec",
            "symbiota_neherbaria",
            "symbiota_cch2",
            "symbiota_midatlantic",
            "symbiota_swbiodiversity",
            "symbiota_bryophyte" # Often contains fungi that grow on moss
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
    A high-level router that coordinates taxonomic name resolution and API selection.

    This class serves as a bridge. It takes a raw string input from the user, uses 
    the GBIF client to resolve it into a structured taxonomic dictionary, and then 
    passes that data into the routing logic to determine which APIs are relevant.
    """

    def __init__(self, gbif_client):
        """
        Initialize the TaxonRouter.

        Args:
            gbif_client (GBIFAPI): An initialized GBIF client instance. This is 
                required because the router relies on the GBIF backbone to identify 
                the higher-level taxonomy (Kingdom, Phylum) of a string name.
        """
        self.gbif = gbif_client

    def route(self, name: str, strict: bool = False) -> list[str]:
        """
        Resolve a scientific name and return the appropriate routing keys.

        Args:
            name (str): The scientific name to route (e.g., "Taraxacum officinale").
            strict (bool): Whether to enforce strict taxonomic domain separation.

        Returns:
            list[str]: An ordered list of API string keys mapping to the databases 
                that contain relevant data for this taxon.
        """
        match = self.gbif.search(name)
        return route_apis(match, strict=strict)