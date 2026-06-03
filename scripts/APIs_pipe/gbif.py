"""
GBIF API client.

SpeciesAPI implementation for GBIF. GBIF is an international open-data infrastructure that aggregates occurrence records and taxonomic data from institutions worldwide, enabling free access to hundreds of millions of biodiversity observations.
"""

import re

from .base import SpeciesAPI


class GBIFAPI(SpeciesAPI):
    """
    Implementation of SpeciesAPI for GBIF.
    """

    BASE_URL = "https://api.gbif.org/v1"

    # Regular expression to extract a leading year from a GBIF "publishedIn" string.
    _PUBLISHED_IN_RE: re.Pattern = re.compile(r"^\((\d{4})\)\.\s*")

    def _fetch_query_data(self, name: str) -> dict:
        """
        Query the GBIF backbone taxonomy to find a precise match for a species.

        Uses the ``/species/match`` endpoint with strict matching enabled.
        Returns an empty dict when GBIF reports no match so that the base
        ``get_synonyms`` pipeline short-circuits cleanly.

        Parameters
        ----------
        name : str
            The scientific name to search (e.g. ``"Amanita muscaria"``).

        Returns
        -------
        dict
            Parsed JSON match response, or ``{}`` if no match is found.
        """
        data = self._fetch_JSON(
            f"{self.BASE_URL}/species/match",
            params={"name": name, "strict": "true"},
        )
        if data.get("matchType") == "NONE":
            return {}
        return data

    def _extract_internal_accepted_id(self, raw_data: dict) -> str:
        """
        Extract the accepted taxon's GBIF usage key from match data.

        If the matched taxon is a synonym, GBIF provides an
        ``acceptedUsageKey`` pointing to the currently accepted name.

        Parameters
        ----------
        raw_data : dict
            The dictionary returned by ``_fetch_query_data``.

        Returns
        -------
        str
            The GBIF usage key of the accepted taxon.
        """
        if "acceptedUsageKey" in raw_data:
            return str(raw_data["acceptedUsageKey"])
        return str(raw_data["usageKey"])

    def _fetch_synonym_data(self, raw_data: dict) -> list[dict]:
        """
        Return *raw_data* followed by any synonym records from GBIF.

        *raw_data* is always prepended so the list is never empty, which
        prevents the base ``get_synonyms`` from short-circuiting before
        ``_compile_synonyms`` can add the accepted row.

        Parameters
        ----------
        raw_data : dict
            The parsed response returned by ``_fetch_query_data``.

        Returns
        -------
        list of dict
            Match data at index 0, followed by the ``"results"`` array from
            the GBIF synonyms endpoint.
        """
        usage_key = self._extract_internal_accepted_id(raw_data)
        synonyms = self._fetch_JSON(
            f"{self.BASE_URL}/species/{usage_key}/synonyms",
            params={"limit": 500},
        ).get("results", [])
        return [raw_data] + synonyms

    def _extract_publication_year(self, string: str) -> str:
        """
        Extract the publication year from a GBIF ``publishedIn`` string.

        Parameters
        ----------
        string : str
            A GBIF ``publishedIn`` value, e.g.
            ``"(1788). Hist. Fung. Halifax (Huddersfield) 2: 46"``.

        Returns
        -------
        str
            Four-digit year string, or ``""`` if the pattern is absent.
        """
        m = self._PUBLISHED_IN_RE.match(string)
        return m.group(1) if m else ""

    def _extract_publication_name(self, string: str) -> str:
        """
        Extract the publication name from a GBIF ``publishedIn`` string.

        Strips the leading year prefix (e.g. ``"(1788). "``) and returns
        the remainder as the publication name.

        Parameters
        ----------
        string : str
            A GBIF ``publishedIn`` value.

        Returns
        -------
        str
            The publication name, or the original string if no prefix is found.
        """
        return self._PUBLISHED_IN_RE.sub("", string)

    def _compile_synonyms(self, synonym_data: list[dict]) -> list[dict]:
        """
        Convert raw GBIF synonym records into pipeline-standard synonym dicts.

        Filters to species-rank results only and deduplicates by canonical name.

        Parameters
        ----------
        synonym_data : list of dict
            Raw synonym records as returned by ``_fetch_synonym_data``.

        Returns
        -------
        list of dict
            Pipeline-standard synonym records produced by ``_format_synonym``.
        """
        candidates = []
        seen = set()
        for item in synonym_data:
            canonical_name = item.get("canonicalName")
            if not canonical_name:
                continue
            if canonical_name in seen:
                continue
            seen.add(canonical_name)

            # The accepted entry comes from _fetch_query_data (has usageKey, no key).
            # Synonym records from the synonyms endpoint always have key.
            is_accepted = "usageKey" in item and "key" not in item
            if is_accepted:
                taxon_id = str(item.get("usageKey", ""))
                candidates.append(
                    self._format_synonym(
                        name=canonical_name,
                        api_name="GBIF",
                        kingdom=item.get("kingdom", ""),
                        phylum=item.get("phylum", ""),
                        taxon_class=item.get("class", ""),
                        family=item.get("family", ""),
                        api_internal_id=taxon_id,
                        api_link=f"https://www.gbif.org/species/{taxon_id}",
                        status="Accepted",
                    )
                )
            elif item.get("rank") == "SPECIES":
                published_in = item.get("publishedIn", "")
                candidates.append(
                    self._format_synonym(
                        name=canonical_name,
                        author=item.get("authorship", ""),
                        publication_year=self._extract_publication_year(published_in),
                        publication_name=self._extract_publication_name(published_in),
                        api_name="GBIF",
                        kingdom=item.get("kingdom", ""),
                        phylum=item.get("phylum", ""),
                        taxon_class=item.get("class", ""),
                        family=item.get("family", ""),
                        api_internal_id=str(item.get("key", "")),
                        api_link=f"https://www.gbif.org/species/{item.get('key')}",
                        status="Synonym",
                    )
                )
        return candidates
