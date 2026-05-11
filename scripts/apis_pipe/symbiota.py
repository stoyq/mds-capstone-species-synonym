# APIs/planned_scripts/symbiota.py
import requests
import xml.etree.ElementTree as ET
from .base import SpeciesAPI

class SymbiotaAPI(SpeciesAPI):
    """
    Concrete implementation of the SpeciesAPI for Symbiota-based portals.

    Symbiota is the underlying software for many regional and taxon-specific 
    biodiversity portals (e.g., Lichen Portal, MyCoPortal, Bryophyte Portal). 
    Because each portal hosts its own instance of the API, this client requires 
    a specific base URL upon initialization.
    """
    
    # Symbiota portals frequently block default Python user agents to prevent 
    # server scraping. Spoofing a standard browser header bypasses basic blocks.
    HEADERS = {"User-Agent": "Mozilla/5.0"}

    def __init__(self, base_url: str):
        """
        Initialize the Symbiota API client for a specific portal.

        Args:
            base_url (str): The root API URL for the target Symbiota portal 
                (e.g., "https://lichenportal.org/portal/api").
        """
        self.base = base_url.rstrip("/")

    def _get(self, endpoint: str, params: dict):
        """
        Internal helper method to execute HTTP GET requests.

        Includes standard headers to bypass basic bot-blocking and catches 
        known Symbiota security firewalls (403 Forbidden).

        Args:
            endpoint (str): The specific API endpoint to append to the base URL 
                (e.g., "taxa/taxasearch.php").
            params (dict): URL query parameters.

        Returns:
            requests.Response: The raw response object from the API.

        Raises:
            RuntimeError: If the portal actively rejects the request (403 status), 
                which typically indicates a missing API token or an IP block.
        """
        resp = requests.get(
            f"{self.base}/{endpoint}",
            params=params,
            headers=self.HEADERS,
        )
        if resp.status_code == 403:
            raise RuntimeError(f"403 Forbidden from {self.base}")
        return resp

    def search(self, name: str):
        """
        Search for taxonomic information on a specific species.

        Symbiota APIs are historically inconsistent with content types. This 
        method attempts to parse the response as JSON first, falling back to 
        XML if the portal's specific version does not support JSON.

        Args:
            name (str): The scientific name to search for.

        Returns:
            dict | xml.etree.ElementTree.Element: The parsed response data, 
                either as a JSON dictionary or an XML Element tree.
        """
        resp = self._get("taxa/taxasearch.php", {"taxon": name, "format": "json"})
        try:
            return resp.json()
        except ValueError:
            return ET.fromstring(resp.text)

    def synonyms(self, name: str):
        """
        Retrieve taxonomic synonyms for a given scientific name.

        Args:
            name (str): The scientific name to search for.

        Returns:
            list: Always returns an empty list. The native Symbiota REST API 
                currently does not expose an endpoint for synonym resolution.
        """
        return []  # Symbiota does not expose synonyms via API

    def occurrences(self, name: str, limit: int = 20):
        """
        Retrieve occurrence records for a specific taxon.

        This method includes extensive error handling to manage Symbiota's 
        tendency to return raw HTML error pages instead of valid JSON or XML 
        when a query fails or times out.

        Args:
            name (str): The scientific name of the species.
            limit (int, optional): The maximum number of records to return. 
                Defaults to 20.

        Returns:
            list | dict | xml.etree.ElementTree.Element: The parsed occurrence 
                data. Returns an empty list if the API fails, returns an HTML 
                error page, or returns unparseable data.
        """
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