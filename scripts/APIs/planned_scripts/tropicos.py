import os
import requests
from .base import SpeciesAPI
from dotenv import load_dotenv

load_dotenv()

class TropicosAPI(SpeciesAPI):
    BASE = "http://services.tropicos.org"

    def __init__(self, api_key: str | None = None):
        """
        If api_key is provided explicitly, use it.
        Otherwise, load from environment variable TROPICOS_API_KEY.
        """
        self.key = api_key or os.getenv("TROPICOS_API_KEY")
        if not self.key:
            raise ValueError(
                "Tropicos API key not provided. "
                "Set TROPICOS_API_KEY in your environment or pass api_key explicitly."
            )

    def _params(self):
        return {"apikey": self.key, "format": "json"}

    def search(self, name: str):
        resp = requests.get(
            f"{self.BASE}/Name/Search",
            params={"name": name, "type": "wildcard", **self._params()},
        )
        resp.raise_for_status()
        return resp.json()

    def synonyms(self, name: str):
        results = self.search(name)

        # If Tropicos returns nothing or wrong structure → skip
        if not isinstance(results, list) or len(results) == 0:
            return []

        first = results[0]

        # Tropicos sometimes returns error objects without NameId
        name_id = first.get("NameId")
        if not name_id:
            return []

        resp = requests.get(
            f"{self.BASE}/Name/{name_id}/Synonyms",
            params=self._params(),
        )
        resp.raise_for_status()

        syns = resp.json()
        if not isinstance(syns, list):
            return []

        return syns

    def occurrences(self, name: str, limit: int = 20):
        return []
