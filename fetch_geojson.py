"""One-time SEA GeoJSON fetch + filter. Caches to sea_geo.json next to this script."""
import json
import sys
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

OUT = Path(__file__).resolve().parent / "sea_geo.json"

COUNTRY_NAME = {
    "PH": "Philippines", "TH": "Thailand", "MY": "Malaysia",
    "SG": "Singapore", "ID": "Indonesia", "KH": "Cambodia",
    "VN": "Vietnam", "LA": "Laos", "MM": "Myanmar",
    "BN": "Brunei", "TL": "Timor-Leste",
    "HK": "Hong Kong", "TW": "Taiwan", "JP": "Japan", "KR": "South Korea",
    "US": "United States", "AU": "Australia",
    "AE": "United Arab Emirates", "SA": "Saudi Arabia",
    "QA": "Qatar", "KW": "Kuwait", "UK": "United Kingdom", "DE": "Germany",
    "CA": "Canada", "CY": "Cyprus", "FI": "Finland", "HU": "Hungary",
    "MO": "Macao", "PG": "Papua New Guinea",
    "IN": "India", "PK": "Pakistan", "BD": "Bangladesh", "NP": "Nepal",
}
ALL_ISO2 = set(COUNTRY_NAME.keys())

URL = "https://raw.githubusercontent.com/datasets/geo-countries/master/data/countries.geojson"

print(f"Fetching {URL} ...")
with urllib.request.urlopen(URL, timeout=60) as resp:
    world = json.loads(resp.read().decode("utf-8"))
print(f"  Got {len(world['features'])} features")

filtered = []
for f in world["features"]:
    props = f.get("properties", {})
    iso2 = (props.get("ISO3166-1-Alpha-2") or props.get("ISO_A2") or "").upper()
    name = props.get("name") or props.get("ADMIN") or ""
    if iso2 == "GB":
        iso2 = "UK"
    if iso2 in ALL_ISO2:
        f["properties"] = {
            "iso2": iso2,
            "name": iso2,
            "label": COUNTRY_NAME.get(iso2, name),
        }
        filtered.append(f)

print(f"  Matched {len(filtered)} countries by ISO_A2")
have_iso2 = {f["properties"]["iso2"] for f in filtered}
missing = ALL_ISO2 - have_iso2
if missing:
    print(f"  [!] Missing: {sorted(missing)}")

def round_coords(obj, digits=3):
    if isinstance(obj, list):
        if obj and isinstance(obj[0], (int, float)):
            return [round(x, digits) for x in obj]
        return [round_coords(x, digits) for x in obj]
    return obj

MAP_KEEP = {
    "PH", "TH", "MY", "SG", "ID", "KH", "VN", "LA", "MM", "BN", "TL",
}
filtered = [f for f in filtered if f["properties"]["iso2"] in MAP_KEEP]
print(f"  After SEA-focus filter: {len(filtered)} features")

for f in filtered:
    iso2 = f["properties"]["iso2"]
    digits = 3 if iso2 in {"SG", "BN", "HK"} else 2
    geom = f.get("geometry") or {}
    coords = geom.get("coordinates")
    if coords is not None:
        geom["coordinates"] = round_coords(coords, digits)

out_obj = {"type": "FeatureCollection", "features": filtered}
OUT.write_text(json.dumps(out_obj, ensure_ascii=False, separators=(",", ":")),
               encoding="utf-8")
print(f"\n[OK] Saved {OUT} ({OUT.stat().st_size / 1024:.1f} KB)")
