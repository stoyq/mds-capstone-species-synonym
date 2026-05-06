import requests
from .base import SpeciesAPI

class IndexFungorumAPI(SpeciesAPI):
    """
    Concrete implementation of the SpeciesAPI for Index Fungorum.

    Index Fungorum is the global nomenclatural database for fungi. 
    Note: This API relies on an older ASP.NET Web Service (.asmx) architecture. 
    Unlike modern REST APIs that return JSON, these endpoints typically return 
    raw XML strings which must be parsed by the calling function.
    """
    
    BASE = "http://www.indexfungorum.org/ixfwebservice/fungus.asmx"

    def search(self, name: str):
        """
        Search the Index Fungorum database for a specific fungal name.

        Args:
            name (str): The scientific name of the fungus to search for 
                (e.g., "Amanita muscaria").

        Returns:
            str: The raw XML response string from the web service containing 
                matching nomenclatural records, including author citations 
                and Index Fungorum record IDs.
        """
        resp = requests.get(f"{self.BASE}/NameSearch", params={"SearchText": name})
        resp.raise_for_status()
        return resp.text

    def synonyms(self, name: str):
        """
        Retrieve taxonomic synonyms for a given fungal name.

        Args:
            name (str): The scientific name of the fungus.

        Returns:
            str: The raw XML response string from the web service detailing 
                the synonymy (both homotypic/obligate and heterotypic/taxonomic 
                synonyms) for the requested taxon.
        """
        resp = requests.get(f"{self.BASE}/Synonymy", params={"Name": name})
        resp.raise_for_status()
        return resp.text

    def occurrences(self, name: str, limit: int = 20):
        """
        Retrieve occurrence records for a specific taxon.

        Args:
            name (str): The scientific name of the fungus.
            limit (int, optional): Maximum records to return. Defaults to 20.

        Returns:
            list: Always returns an empty list. Index Fungorum is strictly a 
                nomenclatural database detailing the naming of fungi; it does 
                not store or expose physical specimen or observational data.
        """
        return []