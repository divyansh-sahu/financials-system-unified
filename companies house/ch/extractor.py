"""
Companies House financial extractor.

Takes an iXBRL snapshot (local_tag → value) and maps it to the output fields
using the UK taxonomy map.
"""

from taxonomy.ch.map import MAP
from utils import fill_derived


class ChExtractor:

    def extract(self, snapshot: dict[str, float], fields: set[str]) -> dict:
        result: dict = {}
        for field in fields:
            tags = MAP.get(field, [])
            for tag in tags:
                if tag in snapshot:
                    result[field] = snapshot[tag]
                    break
        fill_derived(result)
        return result
