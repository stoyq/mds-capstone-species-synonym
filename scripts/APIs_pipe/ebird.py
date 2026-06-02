"""
eBird API client.

SpeciesAPI implementation for the eBird/Clements taxonomy. eBird is a bird
observation platform maintained by the Cornell Lab of Ornithology. Its public
taxonomy endpoint exposes the full eBird/Clements checklist, including named
subspecies groups (ISSFs — Identifiable Sub-Specific Forms) that serve as the
closest analog to synonyms.

The taxonomy endpoint is fully public — no API key is required.
eBird covers birds only; queries for non-bird taxa return an empty list.
"""

from scripts.utils.normalize_strings import normalize_scientific_name
from .base import SpeciesAPI


class eBirdAPI(SpeciesAPI):
    """
    Implementation of SpeciesAPI for the eBird/Clements taxonomy.
    """

    BASE_URL = "https://api.ebird.org/v2"

    def __init__(self):
        self._taxonomy: list | None = None

    def _get_taxonomy(self) -> list:
        """
        Return the full eBird taxonomy, downloading it once and caching it.

        The complete checklist is ~17,000 entries. Caching avoids a second
        download when ``_fetch_synonym_data`` is called immediately after
        ``_fetch_query_data`` within the same ``get_synonyms`` call.

        Returns
        -------
        list
            All eBird taxonomy entries as dicts, or ``[]`` on network error.
        """
        if self._taxonomy is None:
            result = self._fetch_JSON(
                f"{self.BASE_URL}/ref/taxonomy/ebird",
                params={"fmt": "json"},
                timeout=60,
            )
            self._taxonomy = result if isinstance(result, list) else []
        return self._taxonomy

    def _fetch_query_data(self, name: str) -> dict:
        """
        Look up a species in the eBird taxonomy by scientific name.

        Searches the cached taxonomy for a ``category=species`` entry whose
        ``sciName`` matches *name* (case-insensitive). Returns an empty dict
        when no match is found, which causes the base ``get_synonyms`` pipeline
        to short-circuit and return ``[]`` cleanly — this is the expected
        behaviour for non-bird taxa.

        Parameters
        ----------
        name : str
            The scientific name to search (e.g. ``"Melospiza melodia"``).

        Returns
        -------
        dict
            The species-level taxonomy entry, or ``{}`` if not found.
        """
        taxonomy = self._get_taxonomy()
        entry = next(
            (
                t for t in taxonomy
                if t.get("sciName", "").lower() == name.lower()
                and t.get("category") == "species"
            ),
            None,
        )
        return entry if entry is not None else {}

    def _fetch_synonym_data(self, raw_data: dict) -> list:
        """
        Return all ISSF entries that roll up to the given species.

        ISSFs are named subspecies groups eBird recognises as field-identifiable.
        They carry a ``reportAs`` field pointing to the parent ``speciesCode``
        and are the closest thing to synonyms the eBird taxonomy exposes.

        Parameters
        ----------
        raw_data : dict
            The species entry returned by ``_fetch_query_data``.

        Returns
        -------
        list of dict
            ISSF taxonomy entries for the species, or ``[]`` if none exist.
        """
        species_code = raw_data.get("speciesCode")
        if not species_code:
            return []
        taxonomy = self._get_taxonomy()
        return [
            t for t in taxonomy
            if t.get("reportAs") == species_code and t.get("category") == "issf"
        ]

    def _compile_synonyms(self, synonym_data: list) -> list[dict]:
        """
        Convert raw eBird ISSF records into pipeline-standard synonym dicts.

        ``author``, ``publication_year``, and ``publication_name`` are left as
        ``"U"`` (unknown) because the eBird taxonomy does not expose nomenclatural
        metadata.

        Parameters
        ----------
        synonym_data : list of dict
            ISSF entries as returned by ``_fetch_synonym_data``.

        Returns
        -------
        list of dict
            Pipeline-standard synonym records produced by ``_format_synonym``,
            deduplicated by ``sciName``.
        """
        candidates = []
        seen = set()
        for entry in synonym_data:
            sci_name = entry.get("sciName", "")
            if not sci_name or sci_name in seen:
                continue
            seen.add(sci_name)
            species_code = entry.get("speciesCode", "")
            candidates.append(
                self._format_synonym(
                    name=sci_name,
                    api_name="eBird",
                    kingdom="Animalia",
                    phylum="Chordata",
                    taxon_class="Aves",
                    family=entry.get("familySciName", ""),
                    api_internal_id=species_code,
                    api_link=f"https://ebird.org/species/{species_code}" if species_code else "",
                    status="ISSF",
                )
            )
        return candidates

    def get_synonyms(self, name: str) -> list[dict]:
        """Return the accepted species row plus any ISSF rows.

        Overrides the base class to always include the accepted entry even when
        no ISSFs exist.
        """
        name = normalize_scientific_name(name)
        raw = self._fetch_query_data(name)
        if not raw:
            return []
        species_code = raw.get("speciesCode", "")
        accepted = self._format_synonym(
            name=raw.get("sciName", name),
            api_name="eBird",
            kingdom="Animalia",
            phylum="Chordata",
            taxon_class="Aves",
            family=raw.get("familySciName", ""),
            api_internal_id=species_code,
            api_link=f"https://ebird.org/species/{species_code}" if species_code else "",
            status="Accepted",
        )
        issfs = self._compile_synonyms(self._fetch_synonym_data(raw))
        return [accepted] + issfs
