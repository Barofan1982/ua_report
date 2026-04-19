import json, urllib.request, sys
sys.stdout.reconfigure(encoding="utf-8")
URL = "https://raw.githubusercontent.com/datasets/geo-countries/master/data/countries.geojson"
with urllib.request.urlopen(URL, timeout=60) as resp:
    w = json.loads(resp.read().decode("utf-8"))
print("features:", len(w["features"]))
print("sample props keys:", list(w["features"][0].get("properties", {}).keys()))
print("first 3 props:")
for f in w["features"][:3]:
    print(" ", f.get("properties"))
# Search for Singapore
for f in w["features"]:
    p = f.get("properties", {})
    for k, v in p.items():
        if isinstance(v, str) and "Singapore" in v:
            print("SG match:", p)
            break
