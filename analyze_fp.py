import pandas as pd
from pathlib import Path

FB_DIR = Path(__file__).resolve().parent / "Facebook"

fb = pd.read_csv(FB_DIR / "FB系列广告 只看消耗 展示 点击4-月-16-2026-4-月-19-2026.csv")
fb = fb[fb["广告系列名称"].notna()].copy()
af_ad = pd.read_csv(FB_DIR / "AF-16-19 系列广告数据.csv")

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

def tag(c):
    if "#FP" in c: return "FP"
    if "#zitou" in c: return "zitou"
    if "Retargeting" in c: return "Retargeting"
    return "其他"

def goal(c):
    u = c.upper()
    if "RETARGETING" in u: return "Retargeting"
    if "-AEO" in u: return "AEO"
    if "-MAI" in u: return "MAI"
    if "PURCHASE" in u: return "Purchase"
    if "30MIN" in u: return "30min"
    return "其他"

def region_os(c):
    reg = ""
    if "-SEA-" in c: reg = "SEA"
    elif "-TH-" in c: reg = "TH"
    elif "-PH-" in c: reg = "PH"
    elif "-MY+SG-" in c: reg = "MY+SG"
    elif "-MY-" in c: reg = "MY"
    os_ = "Android" if "Android" in c else ("iOS" if "iOS" in c else "")
    return reg, os_

merged = fb.merge(af_ad[["Campaign", "Ad", "AF安装", "AF进服", "AF付费人数",
                         "AF付费次数", "AF收入", "AF 1日留存", "AF 2日留存",
                         "AF 30min人数"]],
                   on=["Campaign", "Ad"], how="left")

merged["tag"] = merged["Campaign"].map(tag)
merged["goal"] = merged["Campaign"].map(goal)
merged[["region", "os"]] = merged["Campaign"].apply(
    lambda c: pd.Series(region_os(c)))

sea_android = merged[(merged["region"] == "SEA") & (merged["os"] == "Android")]

print("=" * 70)
print("SEA + Android 系列清单(按tag和goal分组)")
print("=" * 70)
camp_list = sea_android.groupby(
    ["tag", "goal", "Campaign"], as_index=False)["花费"].sum()
for tag_val in ["FP", "zitou", "Retargeting"]:
    sub = camp_list[camp_list["tag"] == tag_val]
    if not len(sub): continue
    print(f"\n[{tag_val}] 共 {len(sub)} 条系列, 总花费 ${sub['花费'].sum():,.2f}")
    for _, r in sub.sort_values("花费", ascending=False).iterrows():
        print(f"  - {r['Campaign']}  [{r['goal']}]  ${r['花费']:,.2f}")

def agg(df):
    d = {
        "系列数": df["Campaign"].nunique(),
        "花费": df["花费"].sum(),
        "展示": df["展示"].sum(),
        "点击": df["点击"].sum(),
        "AF安装": df["AF安装"].sum(),
        "AF进服": df["AF进服"].sum(),
        "AF 30min人数": df["AF 30min人数"].sum(),
        "AF付费人数": df["AF付费人数"].sum(),
        "AF收入": df["AF收入"].sum(),
    }
    d["CTR"] = d["点击"] / d["展示"] if d["展示"] else 0
    d["CPC"] = d["花费"] / d["点击"] if d["点击"] else 0
    d["CPI"] = d["花费"] / d["AF安装"] if d["AF安装"] else 0
    d["点击->安装"] = d["AF安装"] / d["点击"] if d["点击"] else 0
    d["安装->进服"] = d["AF进服"] / d["AF安装"] if d["AF安装"] else 0
    d["安装->30min"] = d["AF 30min人数"] / d["AF安装"] if d["AF安装"] else 0
    d["进服->付费"] = d["AF付费人数"] / d["AF进服"] if d["AF进服"] else 0
    d["付费人数/安装"] = d["AF付费人数"] / d["AF安装"] if d["AF安装"] else 0
    d["CPA付费"] = d["花费"] / d["AF付费人数"] if d["AF付费人数"] else 0
    d["AF ROAS"] = d["AF收入"] / d["花费"] if d["花费"] else 0
    return d

def p(title, d):
    print(f"\n【{title}】")
    print(f"  系列数: {d['系列数']} | 花费: ${d['花费']:,.2f}")
    print(f"  展示: {int(d['展示']):,} | 点击: {int(d['点击']):,} "
          f"(CTR {d['CTR']*100:.2f}%) | CPC ${d['CPC']:.3f}")
    print(f"  AF安装: {int(d['AF安装']):,} (CPI ${d['CPI']:.2f}) | "
          f"点击->安装 {d['点击->安装']*100:.2f}%")
    print(f"  AF进服: {int(d['AF进服']):,} | 安装->进服 {d['安装->进服']*100:.2f}%")
    print(f"  AF 30min: {int(d['AF 30min人数']):,} | 安装->30min {d['安装->30min']*100:.2f}%")
    print(f"  付费人数: {int(d['AF付费人数'])} | 进服->付费 {d['进服->付费']*100:.2f}% | "
          f"付费率(/安装) {d['付费人数/安装']*100:.2f}%")
    print(f"  AF收入: ${d['AF收入']:,.2f} | CPA付费 ${d['CPA付费']:,.2f} | "
          f"**AF ROAS {d['AF ROAS']*100:.2f}%**")

fp_all = sea_android[sea_android["tag"] == "FP"]
zt_all = sea_android[sea_android["tag"] == "zitou"]

print("\n" + "=" * 70)
print("SEA+Android #FP vs #zitou 整体对比")
print("=" * 70)
p("SEA Android #FP 全部", agg(fp_all))
p("SEA Android #zitou 全部", agg(zt_all))

print("\n" + "=" * 70)
print("拆优化目标对比")
print("=" * 70)
for g in ["MAI", "AEO"]:
    fp_g = fp_all[fp_all["goal"] == g]
    zt_g = zt_all[zt_all["goal"] == g]
    if len(fp_g): p(f"FP × {g}", agg(fp_g))
    if len(zt_g): p(f"zitou × {g}", agg(zt_g))

print("\n" + "=" * 70)
print("FP 单系列明细")
print("=" * 70)
for c in fp_all["Campaign"].unique():
    sub = fp_all[fp_all["Campaign"] == c]
    d = agg(sub)
    print(f"\n{c} [{sub['goal'].iloc[0]}]")
    print(f"  花费 ${d['花费']:,.2f} | 展示 {int(d['展示']):,} | 点击 {int(d['点击']):,}"
          f" | CTR {d['CTR']*100:.2f}% | CPC ${d['CPC']:.3f}")
    print(f"  AF安装 {int(d['AF安装'])} | CPI ${d['CPI']:.2f} | 点击->安装 {d['点击->安装']*100:.2f}%")
    print(f"  进服 {int(d['AF进服'])}({d['安装->进服']*100:.1f}%) | 付费 {int(d['AF付费人数'])}"
          f" | AF收入 ${d['AF收入']:,.2f} | ROAS {d['AF ROAS']*100:.2f}%")
