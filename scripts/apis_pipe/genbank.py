# scripts/apis_pipe/genbank.py
"""
Simple GenBank (NCBI) client using E-utilities.
Provides:
- synonyms(name) -> dict{name: []}
- occurrences(name, limit=20, offset=0) -> list[dict]
Notes:
- This is a lightweight wrapper around NCBI ESearch + ESummary.
- For heavy use, use Biopython Entrez with an API key and email.
"""

import time
import requests
from typing import Dict, List, Optional

NCBI_ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
NCBI_ESUMMARY = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"


class GenBankAPI:
    def __init__(self, email: Optional[str] = None, api_key: Optional[str] = None, timeout: int = 30):
        self.email = email
        self.api_key = api_key
        self.timeout = timeout
        self.db = "nucleotide"  # or 'nuccore' depending on needs

    def _esearch(self, term: str, retmax: int = 20, retstart: int = 0) -> List[str]:
        params = {
            "db": self.db,
            "term": term,
            "retmax": retmax,
            "retstart": retstart,
            "retmode": "json",
        }
        if self.api_key:
            params["api_key"] = self.api_key
        if self.email:
            params["email"] = self.email

        r = requests.get(NCBI_ESEARCH, params=params, timeout=self.timeout)
        r.raise_for_status()
        data = r.json()
        ids = data.get("esearchresult", {}).get("idlist", [])
        return ids

    def _esummary(self, ids: List[str]) -> List[dict]:
        if not ids:
            return []
        params = {
            "db": self.db,
            "id": ",".join(ids),
            "retmode": "json",
        }
        if self.api_key:
            params["api_key"] = self.api_key
        r = requests.get(NCBI_ESUMMARY, params=params, timeout=self.timeout)
        r.raise_for_status()
        data = r.json()
        result = []
        for uid, item in (data.get("result", {}) or {}).items():
            if uid == "uids":
                continue
            result.append(item)
        return result

    def synonyms(self, name: str) -> Dict[str, List]:
        """
        Return a dict mapping found names to empty lists (same shape as other synonym clients).
        GenBank is sequence-centric; we treat exact name matches as 'synonyms' for UI purposes.
        """
        try:
            ids = self._esearch(name, retmax=10)
            if not ids:
                return {name: []}
            summaries = self._esummary(ids)
            names = set()
            for s in summaries:
                title = s.get("title") or s.get("caption") or ""
                if title:
                    names.add(title)
            # ensure query present
            names.add(name)
            return {n: [] for n in sorted(names)}
        except Exception:
            # On error, return the query as the only name (keeps UI stable)
            return {name: []}

    def occurrences(self, name: str, limit: int = 20, offset: int = 0) -> List[dict]:
        """
        Return a list of occurrence-like dicts derived from GenBank summaries.
        Each dict will include at least 'accession', 'title', 'uid', and 'source' keys.
        """
        try:
            ids = self._esearch(name, retmax=limit, retstart=offset)
            summaries = self._esummary(ids)
            records = []
            for s in summaries:
                rec = {
                    "uid": s.get("uid"),
                    "accession": s.get("accessionversion") or s.get("caption"),
                    "title": s.get("title"),
                    "source": "genbank",
                    "database": self.db,
                }
                records.append(rec)
            return records
        except Exception:
            return []
