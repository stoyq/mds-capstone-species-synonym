# import requests

# def download_dwc_archive(taxon_key):
#     url = f"https://api.gbif.org/v1/occurrence/download/request"
#     payload = {
#         "creator": "your_email@example.com",
#         "notificationAddresses": ["your_email@example.com"],
#         "predicate": {
#             "type": "equals",
#             "key": "TAXON_KEY",
#             "value": str(taxon_key)
#         }
#     }
#     resp = requests.post(url, json=payload)
#     resp.raise_for_status()
#     return resp.json()  # returns download key


# apis/darwincore.py
import requests
from .API_base import SpeciesAPI

class DarwinCoreAPI(SpeciesAPI):
    BASE = "https://api.gbif.org/v1"

    def search(self, name: str):
        return {"message": "Darwin Core is a data standard, not a search API."}

    def synonyms(self, name: str):
        return []

    def occurrences(self, name: str, limit: int = 20):
        # Use GBIF occurrence API to retrieve DwC fields
        resp = requests.get(
            f"{self.BASE}/occurrence/search",
            params={"scientificName": name, "limit": limit},
        )
        resp.raise_for_status()
        return resp.json().get("results", [])
