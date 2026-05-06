# Unified Occurrence Aggregator

class SpeciesAggregator:
    def __init__(self, gbif, symbiota_clients):
        self.gbif = gbif
        self.symbiota = symbiota_clients

    def occurrences(self, name: str, synonyms: list[str]):
        names = [name] + synonyms
        results = {}

        # GBIF
        results["gbif"] = []
        for n in names:
            results["gbif"] += self.gbif.occurrences(n)

        # Symbiota portals
        for label, client in self.symbiota.items():
            results[label] = []
            for n in names:
                try:
                    results[label] += client.occurrences(n)
                except Exception as e:
                    results[label].append({"error": str(e)})

        return results
