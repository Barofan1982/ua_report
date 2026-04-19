"""Build 投放看板.html from CSVs + template + geojson.

Inputs (relative to this script's directory):
  - Facebook/*.csv (source data)
  - sea_geo.json (SEA GeoJSON, fetch via fetch_geojson.py if missing)
  - dashboard_template.html (HTML shell with /*__DATA__*/ and /*__GEOJSON__*/)
Output:
  - 投放看板.html (single-file dashboard)
"""
import json
import re
import sys
from pathlib import Path
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent
FB_DIR = ROOT / "Facebook" / "4-19"
OUT = ROOT / "投放看板.html"
TEMPLATE = ROOT / "dashboard_template.html"
GEOJSON = ROOT / "sea_geo.json"

APP_OS = {"com.ggv.rogsea.aos": "Android", "id6740516890": "iOS"}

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

def parse_os(c):
    if not isinstance(c, str): return ""
    if "Android" in c: return "Android"
    if "iOS" in c: return "iOS"
    return ""

def parse_goal(c):
    # Purchase merged into AEO;30min merged into 其他
    if not isinstance(c, str): return "其他"
    u = c.upper()
    if "RETARGETING" in u: return "MAI-Retargeting"
    if "-AEO" in u or "PURCHASE" in u: return "AEO"
    if "-MAI" in u: return "MAI"
    return "其他"

def parse_region(c):
    if not isinstance(c, str): return ""
    for r in ["SEA", "MY+SG", "TH", "PH", "MY", "ID"]:
        if f"-{r}-" in c: return r
    return ""

def parse_group(c):
    return "设计负责" if isinstance(c, str) and "#FP" in c else "投放负责"

def short_id(c):
    """精简系列名:去掉 ROG/FB/日期/类型等冗余,保留 序号·地区·变体·目标"""
    if not isinstance(c, str): return ""
    parts = []
    # 序号(ROG-01 ~ ROG-26)
    m = re.search(r"ROG-(\d+)-", c)
    if m: parts.append(m.group(1))
    # 地区
    for r in ["SEA", "MY+SG", "TH", "PH", "MY", "ID"]:
        if f"-{r}-" in c:
            parts.append(r)
            break
    # 变体标识(AI/Selected/UE)
    variant = []
    if "AIimage" in c: variant.append("AI")
    elif "Selected" in c: variant.append("Sel")
    if "MAI-UE" in c: variant.append("UE")
    if variant: parts.append("·".join(variant))
    # 目标(Retargeting 简写)
    goal = parse_goal(c)
    parts.append("Retgt" if goal == "MAI-Retargeting" else goal)
    return "·".join(parts)

def nz(v):
    try:
        f = float(v)
        if pd.isna(f) or f != f: return 0
        return f
    except Exception:
        return 0

# ------- Locate CSVs (tolerate minor filename variations) -------
def find_one(pattern):
    matches = list(FB_DIR.glob(pattern))
    if not matches:
        raise FileNotFoundError(f"No file matching {pattern} in {FB_DIR}")
    return matches[0]

print("Reading CSVs ...")
fb_path = find_one("FB系列广告*.csv")
af_path = find_one("*广告系列*.csv")  # "Apr 16 ... performance by 广告系列.csv"
fb_country_path = find_one("FB系列*国家*.csv")
fb_demo_path = None
for p in FB_DIR.glob("FB性别*.csv"):
    fb_demo_path = p
    break
# AF geo + AF daily both match my_dashboards_*; distinguish by inspecting header
af_geo_path = None
af_daily_path = None
for p in FB_DIR.glob("my_dashboards*.csv"):
    header = p.read_text(encoding="utf-8", errors="ignore").splitlines()[0]
    if "Geo" in header.split(","):
        af_geo_path = p
    elif "Date" in header.split(","):
        af_daily_path = p
if not af_geo_path or not af_daily_path:
    raise FileNotFoundError("AF geo or daily file missing in my_dashboards_*")

print(f"  FB ad-level:      {fb_path.name}")
print(f"  AF ad-level:      {af_path.name}")
print(f"  FB campaign×geo:  {fb_country_path.name}")
print(f"  AF geo:           {af_geo_path.name}")
print(f"  AF daily:         {af_daily_path.name}")
print(f"  FB demographics:  {fb_demo_path.name if fb_demo_path else '(none)'}")

# New FB files have BOM; pandas handles with utf-8-sig
fb = pd.read_csv(fb_path, encoding="utf-8-sig")
fb = fb[fb["广告系列名称"].notna()].copy()
af = pd.read_csv(af_path, encoding="utf-8-sig")
af_geo = pd.read_csv(af_geo_path, encoding="utf-8-sig")
af_daily = pd.read_csv(af_daily_path, encoding="utf-8-sig")
fb_country = pd.read_csv(fb_country_path, encoding="utf-8-sig")
fb_country = fb_country[fb_country["广告系列名称"].notna()].copy()

fb = fb.rename(columns={
    "广告系列名称": "campaign", "广告名称": "ad",
    "已花费金额 (USD)": "spend", "展示次数": "impr",
    "点击量（全部）": "click", "应用安装量": "fb_install",
    "购物次数": "fb_purchase_cnt", "购物转化价值": "fb_purchase_val",
})
af = af.rename(columns={
    "Campaign": "campaign", "Ad": "ad",
    "Total attributions appsflyer": "af_install",
    "Unique users ltv days cumulative appsflyer enter_server": "af_login",
    "Unique users ltv days cumulative appsflyer purchase_value": "af_payers",
    "Count ltv days cumulative appsflyer purchase_value": "af_pay_cnt",
    "Revenue ltv days cumulative appsflyer purchase_value": "af_revenue",
    "Retention rate 1 days on-period appsflyer": "af_ret1",
    "Retention rate 2 days on-period appsflyer": "af_ret2",
})

# ------- Ad-level merge -------
ads = fb.merge(
    af[["campaign", "ad", "af_install", "af_login", "af_payers",
        "af_pay_cnt", "af_revenue", "af_ret1", "af_ret2"]],
    on=["campaign", "ad"], how="left")

ads["group"] = ads["campaign"].map(parse_group)
ads["system"] = ads["campaign"].map(parse_os)
ads["goal"] = ads["campaign"].map(parse_goal)
ads["region"] = ads["campaign"].map(parse_region)
ads["campaignShort"] = ads["campaign"].map(short_id)

num_cols = ["spend", "impr", "click", "fb_install", "fb_purchase_cnt", "fb_purchase_val",
            "af_install", "af_login", "af_payers", "af_pay_cnt", "af_revenue",
            "af_ret1", "af_ret2"]
for col in num_cols:
    if col in ads.columns:
        ads[col] = ads[col].apply(nz)

# skip rows where system parse fails (shouldn't happen)
ads = ads[ads["system"].isin(["Android", "iOS"])].copy()

ads_list = ads[[
    "group", "system", "goal", "region", "campaign", "campaignShort", "ad",
    "spend", "impr", "click", "fb_install", "fb_purchase_cnt", "fb_purchase_val",
    "af_install", "af_login", "af_payers", "af_pay_cnt", "af_revenue"
]].to_dict("records")

# ------- Geo (system x country) -------
af_geo = af_geo.rename(columns={
    "Geo": "country",
    "Total attributions appsflyer": "af_install",
    "Unique users ltv days cumulative appsflyer enter_server": "af_login",
    "Unique users ltv days cumulative appsflyer purchase_value": "af_payers",
    "Count ltv days cumulative appsflyer purchase_value": "af_pay_cnt",
    "Revenue ltv days cumulative appsflyer purchase_value": "af_revenue",
})
af_geo["system"] = af_geo["App"].map(APP_OS)
af_geo = af_geo[af_geo["system"].isin(["Android", "iOS"])].copy()

fb_country = fb_country.rename(columns={
    "广告系列名称": "campaign", "国家/地区": "country",
    "已花费金额 (USD)": "spend", "展示次数": "impr",
    "点击量（全部）": "click", "应用安装量": "fb_install",
    "购物转化价值": "fb_purchase_val", "购物次数": "fb_purchase_cnt",
})
fb_country["system"] = fb_country["campaign"].map(parse_os)
fb_country = fb_country[fb_country["system"].isin(["Android", "iOS"])].copy()

fb_geo_agg = fb_country.groupby(["system", "country"], as_index=False).agg({
    "spend": "sum", "impr": "sum", "click": "sum",
    "fb_install": "sum", "fb_purchase_val": "sum",
})

geo = af_geo[["system", "country", "af_install", "af_login", "af_payers",
              "af_pay_cnt", "af_revenue"]].merge(
    fb_geo_agg, on=["system", "country"], how="outer")

for col in ["spend", "impr", "click", "fb_install", "fb_purchase_val",
            "af_install", "af_login", "af_payers", "af_pay_cnt", "af_revenue"]:
    if col in geo.columns:
        geo[col] = geo[col].apply(nz)

geo_list = geo.to_dict("records")

# ------- Daily -------
af_daily = af_daily.rename(columns={
    "Date": "date",
    "Total attributions appsflyer": "af_install",
    "Unique users ltv days cumulative appsflyer enter_server": "af_login",
    "Unique users ltv days cumulative appsflyer purchase_value": "af_payers",
    "Count ltv days cumulative appsflyer purchase_value": "af_pay_cnt",
    "Revenue ltv days cumulative appsflyer purchase_value": "af_revenue",
    "Retention rate 1 days on-period appsflyer": "af_ret1",
})
af_daily["system"] = af_daily["App"].map(APP_OS)
af_daily = af_daily[af_daily["system"].isin(["Android", "iOS"])].copy()

for col in ["af_install", "af_login", "af_payers", "af_pay_cnt", "af_revenue", "af_ret1"]:
    if col in af_daily.columns:
        af_daily[col] = af_daily[col].apply(nz)

daily_list = af_daily[["system", "date", "af_install", "af_login", "af_payers",
                        "af_revenue", "af_ret1"]].to_dict("records")

# ------- Demographics (FB gender x age) -------
demo_list = []
if fb_demo_path:
    fb_demo = pd.read_csv(fb_demo_path, encoding="utf-8-sig")
    fb_demo = fb_demo[fb_demo["性别"].notna() | fb_demo["年龄"].notna()].copy()
    fb_demo = fb_demo.rename(columns={
        "性别": "gender", "年龄": "age",
        "已花费金额 (USD)": "spend", "展示次数": "impr",
        "点击量（全部）": "click", "应用安装量": "fb_install",
        "购物次数": "fb_purchase_cnt", "购物转化价值": "fb_purchase_val",
    })
    fb_demo = fb_demo[fb_demo["gender"].notna() & fb_demo["age"].notna()].copy()
    for col in ["spend", "impr", "click", "fb_install",
                "fb_purchase_cnt", "fb_purchase_val"]:
        if col in fb_demo.columns:
            fb_demo[col] = fb_demo[col].apply(nz)
    demo_list = fb_demo[["gender", "age", "spend", "impr", "click",
                          "fb_install", "fb_purchase_cnt",
                          "fb_purchase_val"]].to_dict("records")

# ------- GeoJSON -------
if not GEOJSON.exists():
    print("  [!] sea_geo.json missing, run fetch_geojson.py first")
    sys.exit(1)
geojson = json.loads(GEOJSON.read_text(encoding="utf-8"))

# ------- Assemble DATA -------
DATA_OBJ = {
    "meta": {"start": "2026-04-16", "end": "2026-04-19", "days": 4},
    "ads": ads_list,
    "geo": geo_list,
    "daily": daily_list,
    "demo": demo_list,
    "countryName": COUNTRY_NAME,
}

# Sanity print
total_spend = sum(a["spend"] for a in ads_list)
total_install = sum(a["af_install"] for a in ads_list)
total_rev = sum(a["af_revenue"] for a in ads_list)
total_pay = sum(a["af_payers"] for a in ads_list)
total_login = sum(a["af_login"] for a in ads_list)
print(f"\nData summary (ad-level aggregate, unfiltered):")
print(f"  花费 ${total_spend:,.2f}")
print(f"  安装 {int(total_install):,}")
print(f"  登录 {int(total_login):,}")
print(f"  付费 {int(total_pay):,}")
print(f"  收入 ${total_rev:,.2f}")
print(f"  ROAS {total_rev/total_spend*100:.2f}%")

# ------- Inject into template -------
print("\nInjecting into template ...")
template = TEMPLATE.read_text(encoding="utf-8")
data_json = json.dumps(DATA_OBJ, ensure_ascii=False, separators=(",", ":"))
geojson_json = json.dumps(geojson, ensure_ascii=False, separators=(",", ":"))

# Replace placeholders
output = template.replace("/*__DATA__*/", data_json)
output = output.replace("/*__GEOJSON__*/", geojson_json)

OUT.write_text(output, encoding="utf-8")
size_kb = OUT.stat().st_size / 1024
print(f"\n[OK] {OUT}")
print(f"  Size: {size_kb:.1f} KB")
print(f"  ads: {len(ads_list)} records")
print(f"  geo: {len(geo_list)} records")
print(f"  daily: {len(daily_list)} records")
print(f"  geojson features: {len(geojson['features'])}")
