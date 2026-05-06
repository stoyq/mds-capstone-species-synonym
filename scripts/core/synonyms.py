# Unified Synonym Engine
from datetime import datetime
from scripts.core.router import TaxonRouter

class SynonymEngine:
    """
    Engine for aggregating and deduplicating taxonomic synonyms across multiple APIs.

    This class uses a dynamic taxon router to intelligently determine which
    databases (e.g., Tropicos for plants, Index Fungorum for fungi) should be
    queried based on the taxonomic lineage of the requested name. It normalizes
    the output into a unified format containing provenance data and confidence scores.
    """

    def __init__(self, gbif, tropicos, index_fungorum, col):
        """
        Initialize the SynonymEngine with concrete API client instances.

        Args:
            gbif (GBIFAPI): Initialized GBIF API client (used as the base authoritative router).
            tropicos (TropicosAPI): Initialized Tropicos API client (for plants).
            index_fungorum (IndexFungorumAPI): Initialized Index Fungorum API client (for fungi).
            col (COLAPI): Initialized Catalogue of Life API client (general fallback).
        """
        self.gbif = gbif
        self.tropicos = tropicos
        self.index_fungorum = index_fungorum
        self.col = col

        # NEW: dynamic API router
        self.router = TaxonRouter(gbif)

    def _wrap(self, name: str, source: str, raw, confidence: float):
        """
        Internal helper to wrap raw API synonym data into a standardized dictionary.

        Attaches metadata such as the source API, a confidence score, and a 
        timestamped provenance record to trace the origin of the data.

        Args:
            name (str): The extracted canonical synonym name.
            source (str): The name of the API source (e.g., "GBIF", "Tropicos").
            raw (dict | str): The raw data record returned by the source API.
            confidence (float): A score from 0.0 to 1.0 indicating the reliability 
                of the match (e.g., 1.0 for exact queried name matches).

        Returns:
            dict: A standardized dictionary containing the synonym and its metadata.
        """
        return {
            "name": name,
            "source": source,
            "confidence": confidence,
            "provenance": {
                "api": source,
                "raw": raw,
                "timestamp": datetime.utcnow().isoformat()
            }
        }

    def get_synonyms(self, name: str):
        """
        Retrieve, aggregate, and deduplicate synonyms for a given scientific name.

        Uses the TaxonRouter to determine the appropriate domain-specific APIs to query,
        fetches the data, wraps each result in a standardized provenance format, and 
        deduplicates the final list based on the canonical name. First-seen records 
        (prioritizing GBIF) are retained during deduplication.

        Args:
            name (str): The scientific name to search for (e.g., "Amanita muscaria").

        Returns:
            list[dict]: A list of unified synonym dictionaries. Each dictionary contains 
                'name', 'source', 'confidence', and 'provenance' keys.
        """
        synonyms = []

        # Determine which APIs to use
        apis = self.router.route(name)

        # ---------------------------------------------------------
        # 1. GBIF (always authoritative, always included)
        # ---------------------------------------------------------
        gbif_syns = self.gbif.synonyms(name)
        for s in gbif_syns:
            synonyms.append(self._wrap(
                s["canonicalName"],
                "GBIF",
                raw=s,
                confidence=1.0 if s["canonicalName"] == name else 0.9
            ))

        # ---------------------------------------------------------
        # 2. Tropicos (plants only)
        # ---------------------------------------------------------
        if "tropicos" in apis:
            for s in self.tropicos.synonyms(name):
                if s.get("NameText"):
                    synonyms.append(self._wrap(
                        s["NameText"],
                        "Tropicos",
                        raw=s,
                        confidence=0.9
                    ))

        # ---------------------------------------------------------
        # 3. Index Fungorum (fungi only)
        # ---------------------------------------------------------
        if "index_fungorum" in apis:
            # XML parsing omitted for now
            pass

        # ---------------------------------------------------------
        # 4. COL (fallback for most groups)
        # ---------------------------------------------------------
        if "col" in apis:
            for s in self.col.synonyms(name):
                if s.get("name"):
                    synonyms.append(self._wrap(
                        s["name"],
                        "COL",
                        raw=s,
                        confidence=0.7
                    ))

        # ---------------------------------------------------------
        # Deduplicate by canonical name
        # ---------------------------------------------------------
        seen = set()
        unique = []
        for s in synonyms:
            if s["name"] not in seen:
                seen.add(s["name"])
                unique.append(s)

        return unique
        