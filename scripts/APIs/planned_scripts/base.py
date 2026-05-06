# All API clients follow the same structure

# APIs/planned_scripts/base.py

from abc import ABC, abstractmethod

class SpeciesAPI(ABC):
    """Unified interface for all biodiversity APIs."""

    @abstractmethod
    def search(self, name: str):
        """Return basic taxon search results."""
        pass

    @abstractmethod
    def occurrences(self, name: str, limit: int = 20):
        """Return occurrence records."""
        pass

    @abstractmethod
    def synonyms(self, name: str):
        """Return synonyms for a taxon."""
        pass
