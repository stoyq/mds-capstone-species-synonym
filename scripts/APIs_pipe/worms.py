"""
WoRMS API client.

SpeciesAPI implementation for WoRMS (World Register of Marine Species).

WoRMS returns HTTP 204 No Content when a name or synonym list is not found,
so both fetch methods check the status code before parsing JSON, rather than
delegating to ``_fetch_JSON`` from the base class.
"""

import requests

from .base import SpeciesAPI


class WormsAPI(SpeciesAPI):
    """
    Implementation of SpeciesAPI for WoRMS (World Register of Marine Species).
    """

    BASE_URL = "https://www.marinespecies.org/rest"
    _SPECIES_RANK_ID = 220

    def _fetch_query_data(self, name: str) -> dict:
        """
        Search WoRMS for a species name and return the first species-rank record.

        Queries the ``AphiaRecordsByName`` endpoint. Returns the first record
        whose ``taxonRankID`` matches the species rank. Works for both accepted
        names and synonyms; ``valid_AphiaID`` always points to the accepted taxon.

        Parameters
        ----------
        name : str
            The scientific name to search (e.g. ``"Macrocystis pyrifera"``).

        Returns
        -------
        dict
            The first species-rank AphiaRecord dict, or ``{}`` if not found.
        """
        try:
            resp = requests.get(
                f"{self.BASE_URL}/AphiaRecordsByName/{name}",
                params={"like": "false", "marine_only": "false", "offset": 1},
                headers=self.HEADERS,
                timeout=10,
            )
        except requests.RequestException as e:
            print(f"WormsAPI fetch error [{self.BASE_URL}/AphiaRecordsByName/]: {e}")
            return {}
        if resp.status_code == 204 or not resp.text:
            return {}
        resp.raise_for_status()
        for rec in resp.json():
            if rec.get("taxonRankID") == self._SPECIES_RANK_ID:
                return rec
        return {}

    def _extract_internal_accepted_id(self, raw_data: dict) -> str:
        """
        Extract the valid AphiaID from an AphiaRecord.

        Parameters
        ----------
        raw_data : dict
            An AphiaRecord dict as returned by ``_fetch_query_data``.

        Returns
        -------
        str
            The ``valid_AphiaID`` value, or ``""`` if absent.
        """
        return str(raw_data.get("valid_AphiaID", ""))

    def _fetch_synonym_data(self, raw_data: dict) -> list:
        """
        Fetch species-rank synonyms for the accepted taxon.

        Extracts the ``valid_AphiaID`` from the query record and queries the
        ``AphiaSynonymsByAphiaID`` endpoint. Filters results to species rank only.

        Parameters
        ----------
        raw_data : dict
            The AphiaRecord dict returned by ``_fetch_query_data``.

        Returns
        -------
        list
            The queried record, the accepted record (when the query was a synonym),
            and all species-rank synonym records. Returns ``[raw_data]`` on error
            or when the synonyms endpoint returns 204.
        """
        valid_aphia_id = self._extract_internal_accepted_id(raw_data)
        if not valid_aphia_id:
            return [raw_data]

        leading = [raw_data]

        # When the queried name is itself a synonym, also fetch the accepted record
        # so the accepted name appears in the final list.
        queried_name = raw_data.get("scientificname", "")
        valid_name = raw_data.get("valid_name", "")
        if valid_name and valid_name != queried_name:
            try:
                acc_resp = requests.get(
                    f"{self.BASE_URL}/AphiaRecordByAphiaID/{valid_aphia_id}",
                    headers=self.HEADERS,
                    timeout=10,
                )
                if acc_resp.status_code != 204 and acc_resp.text:
                    acc_resp.raise_for_status()
                    leading.append(acc_resp.json())
            except requests.RequestException as e:
                print(
                    f"WormsAPI fetch error [{self.BASE_URL}/AphiaRecordByAphiaID/]: {e}"
                )

        try:
            resp = requests.get(
                f"{self.BASE_URL}/AphiaSynonymsByAphiaID/{valid_aphia_id}",
                headers=self.HEADERS,
                timeout=10,
            )
        except requests.RequestException as e:
            print(
                f"WormsAPI fetch error [{self.BASE_URL}/AphiaSynonymsByAphiaID/]: {e}"
            )
            return leading
        if resp.status_code == 204 or not resp.text:
            return leading
        resp.raise_for_status()
        synonyms = [
            rec
            for rec in resp.json()
            if rec.get("taxonRankID") == self._SPECIES_RANK_ID
        ]
        return leading + synonyms

    def _compile_synonyms(self, synonym_data: list) -> list[dict]:
        """
        Convert raw WoRMS AphiaRecord synonym list into pipeline-standard synonym dicts.

        Parameters
        ----------
        synonym_data : list
            Species-rank AphiaRecord dicts as returned by ``_fetch_synonym_data``.

        Returns
        -------
        list of dict
            Pipeline-standard synonym records produced by ``_format_synonym``.
        """
        candidates = []
        seen = set()
        for rec in synonym_data:
            name = rec.get("scientificname", "")
            if not name or name in seen:
                continue
            seen.add(name)
            aphia_id = rec.get("AphiaID", "")
            candidates.append(
                self._format_synonym(
                    name=name,
                    author=rec.get("authority", "") or "U",
                    api_link=(
                        f"https://www.marinespecies.org/aphia.php?p=taxdetails&id={aphia_id}"
                        if aphia_id
                        else "U"
                    ),
                )
            )
        return candidates
