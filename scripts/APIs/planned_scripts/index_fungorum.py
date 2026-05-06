import requests
from .base import SpeciesAPI

class IndexFungorumAPI(SpeciesAPI):
    BASE = "http://www.indexfungorum.org/ixfwebservice/fungus.asmx"

    def search(self, name: str):
        resp = requests.get(f"{self.BASE}/NameSearch", params={"SearchText": name})
        resp.raise_for_status()
        return resp.text

    def synonyms(self, name: str):
        resp = requests.get(f"{self.BASE}/Synonymy", params={"Name": name})
        resp.raise_for_status()
        return resp.text

    def occurrences(self, name: str, limit: int = 20):
        return []
