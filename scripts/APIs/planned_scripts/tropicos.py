import os
import requests
from .base import SpeciesAPI
from dotenv import load_dotenv

load_dotenv()

class TropicosAPI(SpeciesAPI):
    """
    Concrete implementation of the SpeciesAPI for the Tropicos database.

    Tropicos is maintained by the Missouri Botanical Garden and focuses heavily 
    on botanical (plant) data. Unlike open APIs, Tropicos requires a registered 
    API key for all requests. Furthermore, it operates on a relational model where 
    taxonomic data must be queried using a proprietary 'NameId' rather than just 
    a string name.
    """
    
    BASE = "http://services.tropicos.org"

    def __init__(self, api_key: str | None = None):
        """
        Initialize the Tropicos API client.

        Args:
            api_key (str | None, optional): A registered Tropicos API key. 
                If not provided, the client will attempt to load it from the 
                TROPICOS_API_KEY environment variable.

        Raises:
            ValueError: If no API key is provided and the TROPICOS_API_KEY 
                environment variable is missing.
        """
        self.key = api_key or os.getenv("TROPICOS_API_KEY")
        if not self.key:
            raise ValueError(
                "Tropicos API key not provided. "
                "Set TROPICOS_API_KEY in your environment or pass api_key explicitly."
            )

    def _params(self):
        """
        Internal helper to construct standard required query parameters.

        Tropicos requires the API key and desired output format to be passed 
        in the URL query string for every single request.

        Returns:
            dict: A dictionary of standard query parameters.
        """
        return {"apikey": self.key, "format": "json"}

    def search(self, name: str):
        """
        Search the Tropicos database for a botanical name.

        Uses a wildcard search to find matching names and returns their associated 
        Tropicos metadata, most importantly the 'NameId' required for further queries.

        Args:
            name (str): The scientific name to search for.

        Returns:
            list[dict]: A list of matching records. If no matches are found, 
                Tropicos typically returns a list containing a single error 
                dictionary (e.g., [{"Error": "No names found"}]).
        """
        resp = requests.get(
            f"{self.BASE}/Name/Search",
            params={"name": name, "type": "wildcard", **self._params()},
        )
        resp.raise_for_status()
        return resp.json()

    def synonyms(self, name: str):
        """
        Retrieve taxonomic synonyms for a given scientific name.

        Because Tropicos requires a 'NameId' to look up synonyms, this method 
        performs a two-step process: it first calls `search()` to resolve the 
        string name to an ID, and then hits the Synonyms endpoint.

        Args:
            name (str): The scientific name to search for.

        Returns:
            list[dict]: A list of synonym records. Returns an empty list if the 
                initial search fails, if no ID is found, or if the taxon has no 
                listed synonyms.
        """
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
        """
        Retrieve occurrence records for a specific taxon.

        Args:
            name (str): The scientific name of the species.
            limit (int, optional): Maximum records to return. Defaults to 20.

        Returns:
            list: Always returns an empty list. The primary Tropicos Name API 
                does not expose physical specimen occurrence data; it is strictly 
                a nomenclatural and taxonomic database.
        """
        return []