# APIs/planned_scripts/GBIF_Client.py

import requests
from .base import SpeciesAPI

# GBIF = synonyms + accepted names + occurrences + DwC fields
class GBIFAPI(SpeciesAPI):
    BASE = "https://api.gbif.org/v1"

    def search(self, name: str):
        resp = requests.get(f"{self.BASE}/species/match", params={"name": name, "strict": "true"})
        resp.raise_for_status()
        return resp.json()

    def _resolve_usage_key(self, match_data):
        # If the name is a synonym, use the acceptedUsageKey
        if "acceptedUsageKey" in match_data:
            return match_data["acceptedUsageKey"]
        return match_data["usageKey"]

    def synonyms(self, name: str):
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
        resp = requests.get(
            f"{self.BASE}/occurrence/search",
            params={"scientificName": name, "limit": limit},
        )
        resp.raise_for_status()
        return resp.json().get("results", [])
