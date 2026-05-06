import requests
from .base import SpeciesAPI

class COLAPI(SpeciesAPI):
    BASE = "https://api.catalogueoflife.org"

    def search(self, name: str):
        resp = requests.get(f"{self.BASE}/nameusage/search", params={"q": name})
        resp.raise_for_status()
        return resp.json()

    def synonyms(self, name: str):
        data = self.search(name)

        # If COL returns no results → skip
        results = data.get("result", [])
        if not isinstance(results, list) or len(results) == 0:
            return []

        usage_id = results[0].get("id")
        if not usage_id:
            return []

        resp = requests.get(f"{self.BASE}/nameusage/{usage_id}/synonyms")
        if resp.status_code == 404:
            return []  # COL has no synonyms for this taxon

        resp.raise_for_status()

        syns = resp.json()
        if not isinstance(syns, list):
            return []

        return syns

    def occurrences(self, name: str, limit: int = 20):
        return []
