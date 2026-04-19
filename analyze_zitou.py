import pandas as pd
from pathlib import Path

FB_DIR = Path(__file__).resolve().parent / "Facebook"
fb = pd.read_csv(FB_DIR / "FB系列广告 只看消耗 展示 点击4-月-16-2026-4-月-19-2026.csv")
fb = fb[fb["广告系列名称"].notna()].copy()
af_ad = pd.read_csv(FB_DIR / "AF-16-19 系列广告数据.csv")
af_geo = pd.read_csv(FB_DIR / "AF设备地区.csv")

fb = fb.rename(columns={
    "广告系列名称": "Campaign", "广告名称": "Ad",
    "已花费金额 (USD)": "花费", "展示次数": "展示",
    "点击量（全部）": "点击", "应用安装量": "FB安装",
    "购物次数": "FB购物次数", "购物转化价值": "FB购物价值",
})
af_ad = af_ad.rename(columns={
    "Total attributions appsflyer": "AF安装",
    "Unique users ltv days cumulative appsflyer enter_server": "AF进服",
    "Unique users ltv days cumulative appsflyer purchase_value": "AF付费人数",
    "Count ltv days cumulative appsflyer purchase_value": "AF付费次数",
    "Revenue ltv days cumulative appsflyer purchase_value": "AF收入",
    "Retention rate 1 days on-period appsflyer": "AF 1日留存",
    "Retention rate 2 days on-period appsflyer": "AF 2日留存",
    "Unique users ltv days cumulative appsflyer play_time_30mins": "AF 30min人数",
})
af_geo = af_geo.rename(columns={
    "Geo": "国家",
    "Total attributions appsflyer": "AF安装",
    "Revenue ltv days cumulative appsflyer purchase_value": "AF收入",
    "Unique users ltv days cumulative appsflyer purchase_value": "AF付费人数",
})

def os_of(c): return "Android" if "Android" in c else ("iOS" if "iOS" in c else "")
def is_fp(c): return "#FP" in c
def goal(c):
    u = c.upper()
    if "RETARGETING" in u: return "MAI-Retargeting"
    if "-AEO" in u: return "AEO"
    if "-MAI" in u: return "MAI"
    if "PURCHASE" in u: return "Purchase"
    if "30MIN" in u: return "30min"
    return "其他"

fb["系统"] = fb["Campaign"].map(os_of)
fb["目标"] = fb["Campaign"].map(goal)
fb["组别"] = fb["Campaign"].map(lambda c: "FP" if is_fp(c) else "zitou/自投")
af_ad["系统"] = af_ad["Campaign"].map(os_of)
af_ad["组别"] = af_ad["Campaign"].map(lambda c: "FP" if is_fp(c) else "zitou/自投")
af_ad["目标"] = af_ad["Campaign"].map(goal)

merged = fb.merge(af_ad[["Campaign", "Ad", "AF安装", "AF进服",
                         "AF付费人数", "AF付费次数", "AF收入",
                         "AF 30min人数", "AF 1日留存"]],
                   on=["Campaign", "Ad"], how="left")

def agg(df):
    d = {
        "花费": df["花费"].sum(), "展示": df["展示"].sum(),
        "点击": df["点击"].sum(), "AF安装": df["AF安装"].sum(),
        "AF进服": df["AF进服"].sum(), "AF 30min": df["AF 30min人数"].sum(),
        "AF付费人数": df["AF付费人数"].sum(),
        "AF付费次数": df["AF付费次数"].sum(),
        "AF收入": df["AF收入"].sum(),
    }
    d["CTR"] = d["点击"] / d["展示"] if d["展示"] else 0
    d["CPC"] = d["花费"] / d["点击"] if d["点击"] else 0
    d["CPI"] = d["花费"] / d["AF安装"] if d["AF安装"] else 0
    d["点击->安装"] = d["AF安装"] / d["点击"] if d["点击"] else 0
    d["安装->进服"] = d["AF进服"] / d["AF安装"] if d["AF安装"] else 0
    d["进服->付费"] = d["AF付费人数"] / d["AF进服"] if d["AF进服"] else 0
    d["CPA付费"] = d["花费"] / d["AF付费人数"] if d["AF付费人数"] else 0
    d["ARPPU"] = d["AF收入"] / d["AF付费人数"] if d["AF付费人数"] else 0
    d["AF ROAS"] = d["AF收入"] / d["花费"] if d["花费"] else 0
    return d

def p(title, d):
    print(f"\n==== {title} ====")
    print(f"  花费 ${d['花费']:,.2f} | 展示 {int(d['展示']):,} | 点击 {int(d['点击']):,} (CTR {d['CTR']*100:.2f}%)")
    print(f"  CPC ${d['CPC']:.3f} | CPI ${d['CPI']:.2f} | 点击->安装 {d['点击->安装']*100:.2f}%")
    print(f"  AF安装 {int(d['AF安装']):,} | 进服 {int(d['AF进服']):,} ({d['安装->进服']*100:.1f}%)"
          f" | 30min {int(d['AF 30min']):,}")
    print(f"  付费人数 {int(d['AF付费人数'])} | 进服->付费 {d['进服->付费']*100:.2f}% | CPA付费 ${d['CPA付费']:,.2f}")
    print(f"  AF收入 ${d['AF收入']:,.2f} | ARPPU ${d['ARPPU']:,.2f} | AF ROAS {d['AF ROAS']*100:.2f}%")

zitou = merged[merged["组别"] == "zitou/自投"]
fp = merged[merged["组别"] == "FP"]

print("=" * 70)
print("整体 vs zitou vs FP")
print("=" * 70)
p("【全量(含FP)】", agg(merged))
p("【zitou/自投(我的)】", agg(zitou))
p("【FP(剥除)】", agg(fp))

print("\n" + "=" * 70)
print("zitou 拆系统")
print("=" * 70)
for o in ["Android", "iOS"]:
    p(f"zitou × {o}", agg(zitou[zitou["系统"] == o]))

print("\n" + "=" * 70)
print("zitou × 系统 × 优化目标")
print("=" * 70)
for o in ["Android", "iOS"]:
    for g in ["MAI", "AEO", "MAI-Retargeting", "Purchase", "30min"]:
        sub = zitou[(zitou["系统"] == o) & (zitou["目标"] == g)]
        if len(sub) and sub["花费"].sum() > 0:
            p(f"zitou × {o} × {g}", agg(sub))

print("\n" + "=" * 70)
print("zitou 系列清单")
print("=" * 70)
camps = zitou.groupby(["系统", "目标", "Campaign"], as_index=False).agg({
    "花费": "sum", "AF安装": "sum", "AF付费人数": "sum", "AF收入": "sum"})
camps["CPI"] = camps["花费"] / camps["AF安装"]
camps["ROAS"] = camps["AF收入"] / camps["花费"]
camps = camps.sort_values(["系统", "花费"], ascending=[True, False])
for _, r in camps.iterrows():
    print(f"  [{r['系统']}|{r['目标']}] {r['Campaign']}")
    print(f"     花费 ${r['花费']:,.2f} | 安装 {int(r['AF安装'])} | CPI ${r['CPI']:.2f}"
          f" | 付费 {int(r['AF付费人数'])} | 收入 ${r['AF收入']:,.2f} | ROAS {r['ROAS']*100:.2f}%")

print("\n" + "=" * 70)
print("KH 大R归属核查")
print("=" * 70)
kh = af_geo[(af_geo["国家"] == "KH")]
print(kh[["App", "国家", "AF安装", "AF付费人数", "AF收入"]].to_string(index=False))
ios_aeo_zitou = zitou[(zitou["系统"] == "iOS") & (zitou["目标"] == "AEO")]
print(f"\nzitou × iOS × AEO 全部收入: ${ios_aeo_zitou['AF收入'].sum():,.2f}")
print(f"  KH 贡献: $585.88 (占比 {585.88/ios_aeo_zitou['AF收入'].sum()*100:.1f}%)")
print(f"  iOS AEO 剥除 KH 后剩 ${ios_aeo_zitou['AF收入'].sum()-585.88:,.2f}")
