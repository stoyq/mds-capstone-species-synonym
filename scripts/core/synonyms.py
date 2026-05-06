# Unified Synonym Engine
from datetime import datetime
from scripts.core.router import TaxonRouter

class SynonymEngine:
    def __init__(self, gbif, tropicos, index_fungorum, col):
        self.gbif = gbif
        self.tropicos = tropicos
        self.index_fungorum = index_fungorum
        self.col = col

        # NEW: dynamic API router
        self.router = TaxonRouter(gbif)

    def _wrap(self, name, source, raw, confidence):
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

    # Old version without provenance and unified
    # def get_synonyms(self, name: str):
    #     syns = set()

    #     # GBIF
    #     for s in self.gbif.synonyms(name):
    #         if s.get("canonicalName"):
    #             syns.add(s["canonicalName"])

    #     # Tropicos
    #     for s in self.tropicos.synonyms(name):
    #         if s.get("NameText"):
    #             syns.add(s["NameText"])

    #     # COL
    #     for s in self.col.synonyms(name):
    #         if s.get("name"):
    #             syns.add(s["name"])

    #     # Index Fungorum (XML parsing omitted)
    #     # syns.update(...)

    #     return sorted(syns)
