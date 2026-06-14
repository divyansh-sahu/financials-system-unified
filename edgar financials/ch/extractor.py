"""
Companies House financial extractor.

Takes an iXBRL snapshot (local_tag → value) and maps it to the 78 output fields
using the UK taxonomy map. Mirrors the pattern used by GAAPExtractor / IFRSExtractor.
"""

from taxonomy.ch.map import MAP
from edgar.utils import fill_derived


class ChExtractor:

    def extract(self, snapshot: dict[str, float], fields: set[str]) -> dict:
        """
        Map snapshot tags → output fields using the UK taxonomy.

        For each field, iterates the tag priority list and takes the first
        tag that is present in the snapshot.
        """
        result: dict = {}
        for field in fields:
            tags = MAP.get(field, [])
            for tag in tags:
                if tag in snapshot:
                    result[field] = snapshot[tag]
                    break
        fill_derived(result)
        return result
