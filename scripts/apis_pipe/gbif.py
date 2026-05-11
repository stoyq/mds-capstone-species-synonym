# APIs/planned_scripts/gbif.py

import requests
from .base import SpeciesAPI

class GBIFAPI(SpeciesAPI):
    """
    Concrete implementation of the SpeciesAPI for the Global Biodiversity 
    Information Facility (GBIF) API.

    This client interacts with the GBIF REST API to perform taxonomic backbone 
    matching, retrieve synonyms, and fetch occurrence records using standardized 
    Darwin Core fields.
    """
    
    BASE = "https://api.gbif.org/v1"

    def search(self, name: str):
        """
        Query the GBIF backbone taxonomy to find a precise match for a species.

        Uses the '/species/match' endpoint with strict matching enabled.

        Args:
            name (str): The scientific name to search for (e.g., "Amanita muscaria").

        Returns:
            dict: The JSON response from GBIF containing match details, including 
                the match type, taxonomic rank, and usage keys.
        """
        resp = requests.get(f"{self.BASE}/species/match", params={"name": name, "strict": "true"})
        resp.raise_for_status()
        return resp.json()

    def _resolve_usage_key(self, match_data: dict) -> int:
        """
        Helper method to extract the correct GBIF usage key from match data.

        If the matched taxon is classified as a synonym, GBIF provides an 
        'acceptedUsageKey' pointing to the currently accepted name. This method 
        prioritizes the accepted key to ensure downstream queries use the valid taxon.

        Args:
            match_data (dict): The dictionary returned by the `search` method.

        Returns:
            int: The optimal GBIF usage key.
        """
        if "acceptedUsageKey" in match_data:
            return match_data["acceptedUsageKey"]
        return match_data["usageKey"]

    def synonyms(self, name: str):
        """
        Retrieve species-level synonyms for a given scientific name.

        This method first resolves the name to its accepted usage key, then queries 
        the '/species/{key}/synonyms' endpoint. It filters the results to only include 
        taxa at the 'SPECIES' rank.

        Args:
            name (str): The scientific name to query.

        Returns:
            list[dict]: A list of dictionaries containing the canonical names. 
                The first item is always the currently accepted canonical name, 
                followed by any discovered synonyms. 
                Example: [{"canonicalName": "Amanita muscaria"}, ...]
        """
        match = self.search(name)
        if match.get("matchType") == "NONE":
            return []

        # Resolve accepted usage key
        usage_key = match.get("acceptedUsageKey") or match["usageKey"]

        resp = requests.get(
            f"{self.BASE}/species/{usage_key}/synonyms",
            params={"limit": 500},
        )
        resp.raise_for_status()

        results = []

        # Add accepted name
        accepted_name = (
            match.get("canonicalName")
            or match.get("species")
            or match.get("scientificName")
            or name
        )
        results.append({"canonicalName": accepted_name})

        # Add synonyms
        for item in resp.json().get("results", []):
            if item.get("rank") == "SPECIES" and item.get("canonicalName"):
                results.append({"canonicalName": item["canonicalName"]})

        return results

    def occurrences(self, name: str, limit: int = 20):
        """
        Retrieve occurrence records for a specific taxon from GBIF.

        Args:
            name (str): The scientific name of the species to search for.
            limit (int, optional): The maximum number of records to return. 
                Defaults to 20.

        Returns:
            list[dict]: A list of occurrence records, where each record is a 
                dictionary containing Darwin Core formatted fields (e.g., 
                decimalLatitude, decimalLongitude, basisOfRecord).
        """
        resp = requests.get(
            f"{self.BASE}/occurrence/search",
            params={"scientificName": name, "limit": limit},
        )
        resp.raise_for_status()
        return resp.json().get("results", [])