"""
Build taxonomy/ifrs/data.json from official IFRS Accounting Taxonomy packages.

Place each year's downloaded folder under taxonomy/ifrs/ as IFRSAT-YYYY
(e.g. taxonomy/ifrs/IFRSAT-2025/, taxonomy/ifrs/IFRSAT-2024/, etc.).

Download from:
  https://www.ifrs.org/issued-standards/ifrs-taxonomy/ifrs-accounting-taxonomy-2025/
  https://www.ifrs.org/issued-standards/ifrs-taxonomy/ifrs-accounting-taxonomy-2024/
  (same pattern for older years)

Output: taxonomy/ifrs/data.json  — same schema as gaap/data.json
  {
    "2025": { "Revenue": {"p": "ifrs-full", "fc": 0, "d": false, "label": "Revenue"}, ... },
    "2024": { ... },
    ...
  }

Run:  python3.11 taxonomy/ifrs/build_data.py
"""

import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET

TAXONOMY_DIR = Path(__file__).parent
OUT          = TAXONOMY_DIR / "data.json"

NS_LINK    = "http://www.xbrl.org/2003/linkbase"
NS_XLINK   = "http://www.w3.org/1999/xlink"
ROLE_LABEL = "http://www.xbrl.org/2003/role/label"


def _find_packages() -> list[tuple[str, Path, Path]]:
    """
    Scan for IFRSAT-YYYY folders. Returns list of (year_str, xsd_path, labels_path).
    """
    packages = []
    for folder in sorted(TAXONOMY_DIR.glob("IFRSAT-*")):
        year_str = folder.name.split("-", 1)[1]  # "IFRSAT-2025" → "2025"
        if not year_str.isdigit():
            continue
        # Find the core XSD and labels file
        xsd_files = list(folder.rglob("full_ifrs-cor_*.xsd"))
        lab_files = list((folder / "full_ifrs" / "labels").glob("lab_full_ifrs-en_*.xml")) \
                    if (folder / "full_ifrs" / "labels").exists() else []
        if xsd_files and lab_files:
            packages.append((year_str, xsd_files[0], lab_files[0]))
        else:
            print(f"  WARNING: {folder.name} — missing XSD or labels, skipping")
    return packages


def parse_xsd_tags(xsd_path: Path) -> list[str]:
    text = xsd_path.read_text(encoding="utf-8")
    return re.findall(r'<xsd:element[^>]+\bname="([^"]+)"', text)


def parse_labels(lab_path: Path) -> dict[str, str]:
    root = ET.fromstring(lab_path.read_bytes())

    def attr(el, ns, name):
        return el.get(f"{{{ns}}}{name}")

    locs: dict[str, str] = {}
    for el in root.iter(f"{{{NS_LINK}}}loc"):
        href  = attr(el, NS_XLINK, "href") or ""
        label = attr(el, NS_XLINK, "label") or ""
        if "#ifrs-full_" in href:
            locs[label] = href.split("#ifrs-full_", 1)[1]

    res: dict[str, str] = {}
    for el in root.iter(f"{{{NS_LINK}}}label"):
        role  = attr(el, NS_XLINK, "role") or ""
        label = attr(el, NS_XLINK, "label") or ""
        if role == ROLE_LABEL and el.text:
            res[label] = el.text.strip()

    concept_labels: dict[str, str] = {}
    for el in root.iter(f"{{{NS_LINK}}}labelArc"):
        frm     = attr(el, NS_XLINK, "from") or ""
        to      = attr(el, NS_XLINK, "to")   or ""
        concept = locs.get(frm)
        text    = res.get(to)
        if concept and text:
            concept_labels.setdefault(concept, text)

    return concept_labels


def build():
    packages = _find_packages()
    if not packages:
        print("No IFRSAT-YYYY folders found in taxonomy/. Download from:")
        print("  https://www.ifrs.org/issued-standards/ifrs-taxonomy/")
        return

    print(f"Found {len(packages)} IFRS taxonomy package(s): {[p[0] for p in packages]}\n")

    data = {}
    for year_str, xsd_path, lab_path in packages:
        print(f"Processing {year_str} …")
        print(f"  XSD:    {xsd_path.relative_to(TAXONOMY_DIR)}")
        print(f"  Labels: {lab_path.relative_to(TAXONOMY_DIR)}")

        tags   = parse_xsd_tags(xsd_path)
        labels = parse_labels(lab_path)
        print(f"  {len(tags)} tags, {len(labels)} labels")

        data[year_str] = {
            tag: {"p": "ifrs-full", "fc": 0, "d": False, "label": labels.get(tag, "")}
            for tag in tags
        }

    OUT.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False))
    years = sorted(data.keys())
    print(f"\nWritten {OUT.name}: years {years[0]}–{years[-1]}, "
          f"{sum(len(v) for v in data.values())} total entries")


if __name__ == "__main__":
    build()
