# APIs/planned_scripts/symbiota.py
import requests
import xml.etree.ElementTree as ET
from .base import SpeciesAPI

class SymbiotaAPI(SpeciesAPI):
    HEADERS = {"User-Agent": "Mozilla/5.0"}

    def __init__(self, base_url: str):
        self.base = base_url.rstrip("/")

    def _get(self, endpoint, params):
        resp = requests.get(
            f"{self.base}/{endpoint}",
            params=params,
            headers=self.HEADERS,
        )
        if resp.status_code == 403:
            raise RuntimeError(f"403 Forbidden from {self.base}")
        return resp

    def search(self, name: str):
        resp = self._get("taxa/taxasearch.php", {"taxon": name, "format": "json"})
        try:
            return resp.json()
        except ValueError:
            return ET.fromstring(resp.text)

    def synonyms(self, name: str):
        return []  # Symbiota does not expose synonyms via API

    def occurrences(self, name: str, limit: int = 20):
        resp = self._get(
            "occurrences/search.php",
            {"taxon": name, "limit": limit, "format": "json"},
        )

        text = resp.text.strip()

        # If response starts with "<" → it's HTML, not JSON
        if text.startswith("<!DOCTYPE html") or text.startswith("<html"):
            return []  # HTML error page, no data

        # Try JSON
        try:
            return resp.json()
        except ValueError:
            pass

        # Try XML
        try:
            return ET.fromstring(text)
        except ET.ParseError:
            return []
