# Unified Occurrence Aggregator

class SpeciesAggregator:
    """
    Aggregator for fetching and grouping occurrence records across multiple APIs.

    This class provides a unified interface to simultaneously query a primary 
    aggregator (GBIF) and specialized regional databases (Symbiota portals) 
    for physical occurrence data. It automatically expands searches to include 
    known synonyms, ensuring comprehensive data retrieval.
    """

    def __init__(self, gbif, symbiota_clients: dict):
        """
        Initialize the SpeciesAggregator.

        Args:
            gbif (GBIFAPI): An initialized GBIF API client.
            symbiota_clients (dict): A dictionary mapping a string label to an 
                initialized SymbiotaAPI client instance. 
                Example: {"lichen": LichenPortalClient, "myco": MycoPortalClient}
        """
        self.gbif = gbif
        self.symbiota = symbiota_clients

    def occurrences(self, name: str, synonyms: list[str]):
        """
        Retrieve occurrence records for a taxon and all of its known synonyms.

        This method iterates through the primary name and all provided synonyms,
        querying GBIF and every registered Symbiota portal. Because native 
        Symbiota APIs are prone to blocks or timeouts, this method catches 
        exceptions and appends them as error dictionaries within the results, 
        preventing a single portal failure from crashing the entire aggregation.

        Args:
            name (str): The primary accepted scientific name to search for.
            synonyms (list[str]): A list of string synonyms associated with the 
                primary name.

        Returns:
            dict: A dictionary grouping the occurrence records by source.
                The keys match the labels provided in `symbiota_clients` (plus 
                a guaranteed "gbif" key). The values are lists containing either 
                standardized occurrence dictionaries or localized error dictionaries.
                Example:
                {
                    "gbif": [{...}, {...}],
                    "lichen": [{...}],
                    "myco": [{"error": "403 Forbidden"}]
                }
        """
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