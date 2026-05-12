# scripts/apis_pipe/mushroomobs.py
"""
Mushroom Observer client (lightweight).
Provides:
- synonyms(name) -> dict{name: []}
- occurrences(name, limit=20, offset=0) -> list[dict]
Notes:
- Mushroom Observer has a public API (JSON endpoints). This client uses a simple search endpoint.
- If you have an API token, add support in __init__ and pass it in headers.
"""

import requests
from typing import Dict, List, Optional

MO_API_SEARCH = "https://mushroomobserver.org/observer/observations.json"  # endpoint for observations
MO_API_NAME_SEARCH = "https://mushroomobserver.org/observer/observations.json"  # same endpoint with name filter


class MushroomObserverAPI:
    def __init__(self, timeout: int = 30, api_key: Optional[str] = None):
        self.timeout = timeout
        self.api_key = api_key

    def synonyms(self, name: str) -> Dict[str, List]:
        """
        Mushroom Observer is observation-centric; it doesn't provide a synonym service.
        We return the query as the single name to keep the UI consistent.
        """
        return {name: []}

    def occurrences(self, name: str, limit: int = 20, offset: int = 0) -> List[dict]:
        """
        Query Mushroom Observer observations by taxon name.
        Returns a list of simplified occurrence dicts.
        """
        params = {
            "q": name,
            "per_page": limit,
            "page": (offset // limit) + 1 if limit else 1,
        }
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Token {self.api_key}"

        try:
            r = requests.get(MO_API_SEARCH, params=params, headers=headers, timeout=self.timeout)
            r.raise_for_status()
            data = r.json()
            records = []
            for item in data:
                rec = {
                    "id": item.get("id"),
                    "scientificName": item.get("taxon", {}).get("name") or name,
                    "commonName": item.get("taxon", {}).get("common_name"),
                    "eventDate": item.get("observed_on"),
                    "latitude": item.get("latitude"),
                    "longitude": item.get("longitude"),
                    "images": [{"full": img.get("url"), "thumbnail": img.get("thumb")} for img in item.get("images", [])] if item.get("images") else [],
                    "source": "mushroomobs",
                }
                records.append(rec)
            return records
        except Exception:
            return []

    # quick debug helper inside MushroomObserverAPI
    def debug_search(self, name: str, limit: int = 20, offset: int = 0):
        params = {
            "q": name,
            "per_page": limit,
            "page": (offset // limit) + 1 if limit else 1,
        }
        print("MO request URL:", MO_API_SEARCH)
        print("MO params:", params)
        r = requests.get(MO_API_SEARCH, params=params, timeout=self.timeout)
        print("status:", r.status_code)
        text = r.text[:4000]  # avoid huge prints
        print("response snippet:", text)
        try:
            j = r.json()
            print("json keys:", list(j[0].keys()) if isinstance(j, list) and j else j.keys() if isinstance(j, dict) else type(j))
            return j
        except Exception as e:
            print("JSON decode failed:", e)
            return None
