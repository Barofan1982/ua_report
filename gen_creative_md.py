import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FB_DIR = ROOT / "Facebook"
OUT = ROOT / "分素材数据.md"

fb = pd.read_csv(FB_DIR / "FB系列广告 只看消耗 展示 点击4-月-16-2026-4-月-19-2026.csv")
fb = fb[fb["广告系列名称"].notna()].copy()
af = pd.read_csv(FB_DIR / "AF-16-19 系列广告数据.csv")

fb = fb.rename(columns={
    "广告系列名称": "Campaign", "广告名称": "Ad",
    "已花费金额 (USD)": "花费", "应用安装量": "FB安装",
    "购物转化价值": "FB收入",
})
af = af.rename(columns={
    "Total attributions appsflyer": "AF安装",
    "Unique users ltv days cumulative appsflyer purchase_value": "AF付费人数",
    "Revenue ltv days cumulative appsflyer purchase_value": "AF收入",
})

def short_camp(c):
    if "#FP" in c: return "设计负责"
    return "投放负责"

def short_id(c):
    import re
    m = re.search(r"ROG-(\d+|FB-[A-Z+]+)", c)
    core = m.group(0) if m else c[:20]
    os_ = "iOS" if "iOS" in c else ("And" if "Android" in c else "")
    goal = ""
    u = c.upper()
    if "RETARGETING" in u: goal = "Retgt"
    elif "-AEO" in u: goal = "AEO"
    elif "-MAI" in u: goal = "MAI"
    elif "PURCHASE" in u: goal = "Purchase"
    elif "30MIN" in u: goal = "30min"
    return f"{core}·{os_}·{goal}"

merged = fb[["Campaign", "Ad", "花费", "FB安装", "FB收入"]].merge(
    af[["Campaign", "Ad", "AF安装", "AF付费人数", "AF收入"]],
    on=["Campaign", "Ad"], how="left")

merged["组"] = merged["Campaign"].map(short_camp)
merged["系列"] = merged["Campaign"].map(short_id)

MIN_SPEND = 1
keep = merged[merged["花费"] >= MIN_SPEND].copy()

keep["CPI"] = keep["花费"] / keep["AF安装"]
keep["ROAS"] = keep["AF收入"] / keep["花费"]

def fmt_money(v): return "-" if pd.isna(v) else f"${v:,.2f}"
def fmt_int(v):
    if pd.isna(v): return "-"
    return f"{int(v):,}"
def fmt_pct(v):
    if pd.isna(v): return "-"
    return f"{v*100:.2f}%"

def gen_table(df_full, df_show, group_name):
    df_show = df_show.sort_values("花费", ascending=False)
    lines = [f"## {group_name}(素材花费 ≥ ${MIN_SPEND})\n"]
    lines.append("| 系列 | 素材 | 花费 | 安装 | 安装单价 | 收入 | ROAS |")
    lines.append("|---|---|---|---|---|---|---|")
    for _, r in df_show.iterrows():
        lines.append(
            f"| {r['系列']} | {r['Ad']} | {fmt_money(r['花费'])} "
            f"| {fmt_int(r['AF安装'])} | {fmt_money(r['CPI'])} "
            f"| {fmt_money(r['AF收入'])} | {fmt_pct(r['ROAS'])} |")
    small = df_full[df_full["花费"] < MIN_SPEND]
    if len(small):
        s_spend = small["花费"].sum()
        s_install = small["AF安装"].sum()
        s_rev = small["AF收入"].sum()
        s_cpi = s_spend / s_install if s_install else 0
        s_roas = s_rev / s_spend if s_spend else 0
        lines.append(
            f"| *其他 {len(small)} 条小额素材(<${MIN_SPEND})* | — "
            f"| ${s_spend:,.2f} | {int(s_install):,} "
            f"| ${s_cpi:,.2f} | ${s_rev:,.2f} | {s_roas*100:.2f}% |")
    total_spend = df_full["花费"].sum()
    total_install = df_full["AF安装"].sum()
    total_rev = df_full["AF收入"].sum()
    lines.append(
        f"| **合计** | — | **${total_spend:,.2f}** "
        f"| **{int(total_install):,}** | **${total_spend/total_install:.2f}** "
        f"| **${total_rev:,.2f}** | **{total_rev/total_spend*100:.2f}%** |")
    return "\n".join(lines)

investor_all = merged[merged["组"] == "投放负责"]
designer_all = merged[merged["组"] == "设计负责"]
investor = keep[keep["组"] == "投放负责"]
designer = keep[keep["组"] == "设计负责"]

grand_spend = merged["花费"].sum()
grand_install = merged["AF安装"].sum()
grand_rev = merged["AF收入"].sum()

out = ["# 分素材数据(系列 × 素材)\n",
       f"> 筛选口径:主表按花费 ≥ ${MIN_SPEND} 展示,花费 < ${MIN_SPEND} 的小额素材合并为一行,保证合计对得上投放总额",
       f"> 总计:花费 **${grand_spend:,.2f}** / 安装 **{int(grand_install):,}** "
       f"/ 收入 **${grand_rev:,.2f}** / ROAS **{grand_rev/grand_spend*100:.2f}%**\n",
       gen_table(investor_all, investor, "投放负责"), "",
       gen_table(designer_all, designer, "设计负责"), ""]

star = keep[(keep["ROAS"].fillna(0) >= 0.30) | (
    (keep["AF收入"].fillna(0) >= 5) & (keep["CPI"] <= keep["CPI"].median()))]
star = star.sort_values("ROAS", ascending=False).head(10)

out.append("## 🌟 双优素材(ROAS ≥ 30% 或 CPI 偏低 + 有付费)\n")
out.append("| 系列 | 素材 | 花费 | 安装 | 安装单价 | 收入 | ROAS |")
out.append("|---|---|---|---|---|---|---|")
for _, r in star.iterrows():
    out.append(
        f"| {r['系列']} | {r['Ad']} | {fmt_money(r['花费'])} "
        f"| {fmt_int(r['AF安装'])} | {fmt_money(r['CPI'])} "
        f"| {fmt_money(r['AF收入'])} | {fmt_pct(r['ROAS'])} |")

bad = keep[(keep["花费"] >= 50) & (keep["ROAS"].fillna(0) < 0.05)]
bad = bad.sort_values("花费", ascending=False)

out.append("\n## ⚠ 高花费低回报素材(花费 ≥ $50 且 ROAS < 5%)\n")
out.append("| 系列 | 素材 | 花费 | 安装 | 安装单价 | 收入 | ROAS |")
out.append("|---|---|---|---|---|---|---|")
for _, r in bad.iterrows():
    out.append(
        f"| {r['系列']} | {r['Ad']} | {fmt_money(r['花费'])} "
        f"| {fmt_int(r['AF安装'])} | {fmt_money(r['CPI'])} "
        f"| {fmt_money(r['AF收入'])} | {fmt_pct(r['ROAS'])} |")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(out))

print(f"已输出: {OUT}")
print(f"投放负责 {len(investor)} 条素材 / 设计负责 {len(designer)} 条素材")
print(f"双优: {len(star)}, 低效: {len(bad)}")
