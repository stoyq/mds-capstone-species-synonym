# All API clients follow the same structure

# APIs/planned_scripts/base.py

from abc import ABC, abstractmethod

class SpeciesAPI(ABC):
    """
    Abstract base class defining a unified interface for all biodiversity APIs.

    This class enforces a standard contract for any API client (e.g., GBIF, 
    Tropicos, GenBank) used within the application. Subclasses must implement 
    all abstract methods to ensure consistent data retrieval, parsing, and 
    formatting across different external data sources.
    """

    @abstractmethod
    def search(self, name: str):
        """
        Search for a specific taxon by its scientific name.

        Args:
            name (str): The scientific name of the species or taxon 
                (e.g., "Amanita muscaria").

        Returns:
            dict: A structured dictionary containing basic taxonomic information
                such as the accepted name, taxonomic rank, and specific API ID.
        """
        pass

    @abstractmethod
    def occurrences(self, name: str, limit: int = 20):
        """
        Retrieve physical or observational occurrence records for a specific taxon.

        Args:
            name (str): The scientific name of the species to search for.
            limit (int, optional): The maximum number of occurrence records to 
                return from the API. Defaults to 20.

        Returns:
            list[dict]: A list of occurrence records. Each record is a dictionary 
                containing standardized Darwin Core terms (e.g., geolocation, 
                event date, publisher, and basis of record).
        """
        pass

    @abstractmethod
    def synonyms(self, name: str):
        """
        Retrieve a list of taxonomic synonyms for a given scientific name.

        Args:
            name (str): The currently accepted scientific name or target query.

        Returns:
            list[str]: A list of scientific names that are considered synonyms, 
                misspellings, or historical classifications of the provided taxon.
        """
        pass
