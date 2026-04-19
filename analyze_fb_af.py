import pandas as pd
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FB_DIR = ROOT / "Facebook"
XLSX = ROOT / "FB_AF合并数据_2026-04-16_2026-04-19.xlsx"
REPORT = ROOT / "投放分析报告_2026-04-16_2026-04-19.md"

APP_OS = {"com.ggv.rogsea.aos": "Android", "id6740516890": "iOS"}

def parse_os(name: str) -> str:
    if not isinstance(name, str): return ""
    if "Android" in name: return "Android"
    if "iOS" in name: return "iOS"
    return ""

def parse_goal(name: str) -> str:
    if not isinstance(name, str): return "其他"
    n = name.upper()
    if "RETARGETING" in n: return "MAI-Retargeting"
    if "-AEO" in n: return "AEO"
    if "-MAI" in n: return "MAI"
    if "PURCHASE" in n: return "Purchase"
    if "30MIN" in n: return "30min"
    return "其他"

def parse_region(name: str) -> str:
    if not isinstance(name, str): return ""
    parts = name.split("-")
    for p in parts:
        if p in ("SEA", "TH", "PH", "MY", "ID"): return p
        if p == "MY+SG": return "MY+SG"
    return ""

fb = pd.read_csv(FB_DIR / "FB系列广告 只看消耗 展示 点击4-月-16-2026-4-月-19-2026.csv")
fb = fb[fb["广告系列名称"].notna()].copy()
af_ad = pd.read_csv(FB_DIR / "AF-16-19 系列广告数据.csv")
af_geo = pd.read_csv(FB_DIR / "AF设备地区.csv")
af_daily = pd.read_csv(FB_DIR / "AF设备按天.csv")
fb_country = pd.read_csv(FB_DIR / "FB系列国家4-月-16-2026-4-月-19-2026.csv")
fb_country = fb_country[fb_country["广告系列名称"].notna()].copy()
fb_ga = pd.read_csv(FB_DIR / "FB性别-年龄-4-月-16-2026-4-月-19-2026.csv")
fb_ga = fb_ga[fb_ga["性别"].notna() | fb_ga["年龄"].notna()].copy()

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
})
af_geo = af_geo.rename(columns={
    "Geo": "国家",
    "Total attributions appsflyer": "AF安装",
    "Unique users ltv days cumulative appsflyer enter_server": "AF进服",
    "Unique users ltv days cumulative appsflyer purchase_value": "AF付费人数",
    "Count ltv days cumulative appsflyer purchase_value": "AF付费次数",
    "Revenue ltv days cumulative appsflyer purchase_value": "AF收入",
    "Retention rate 1 days on-period appsflyer": "AF 1日留存",
})
af_daily = af_daily.rename(columns={
    "Date": "日期",
    "Total attributions appsflyer": "AF安装",
    "Unique users ltv days cumulative appsflyer enter_server": "AF进服",
    "Unique users ltv days cumulative appsflyer purchase_value": "AF付费人数",
    "Revenue ltv days cumulative appsflyer purchase_value": "AF收入",
    "Retention rate 1 days on-period appsflyer": "AF 1日留存",
    "Retention rate 2 days on-period appsflyer": "AF 2日留存",
})

fb["系统"] = fb["Campaign"].map(parse_os)
fb["目标"] = fb["Campaign"].map(parse_goal)
fb["地区"] = fb["Campaign"].map(parse_region)
af_ad["系统"] = af_ad["Campaign"].map(parse_os)
af_ad["目标"] = af_ad["Campaign"].map(parse_goal)
af_geo["系统"] = af_geo["App"].map(APP_OS)
af_daily["系统"] = af_daily["App"].map(APP_OS)
fb_country["系统"] = fb_country["广告系列名称"].map(parse_os)
fb_country["目标"] = fb_country["广告系列名称"].map(parse_goal)

ad_merged = fb[["系统", "目标", "地区", "Campaign", "Ad",
                "花费", "展示", "点击", "FB安装",
                "FB购物次数", "FB购物价值"]].merge(
    af_ad[["Campaign", "Ad", "AF安装", "AF进服", "AF付费人数",
           "AF付费次数", "AF收入", "AF 1日留存", "AF 2日留存"]],
    on=["Campaign", "Ad"], how="left")

def agg_block(df, by):
    g = df.groupby(by, as_index=False).agg({
        "花费": "sum", "展示": "sum", "点击": "sum",
        "FB安装": "sum", "FB购物次数": "sum", "FB购物价值": "sum",
        "AF安装": "sum", "AF进服": "sum", "AF付费人数": "sum",
        "AF付费次数": "sum", "AF收入": "sum",
    })
    g["CTR(%)"] = g["点击"] / g["展示"] * 100
    g["CPC"] = g["花费"] / g["点击"]
    g["CPM"] = g["花费"] / g["展示"] * 1000
    g["CPI(FB)"] = g["花费"] / g["FB安装"]
    g["CPI(AF)"] = g["花费"] / g["AF安装"]
    g["点击->安装率"] = g["AF安装"] / g["点击"]
    g["安装->进服率"] = g["AF进服"] / g["AF安装"]
    g["进服->付费率"] = g["AF付费人数"] / g["AF进服"]
    g["CPA付费"] = g["花费"] / g["AF付费人数"]
    g["FB ROAS"] = g["FB购物价值"] / g["花费"]
    g["AF ROAS"] = g["AF收入"] / g["花费"]
    return g.sort_values("花费", ascending=False)

by_os = agg_block(ad_merged, ["系统"])
by_goal = agg_block(ad_merged, ["目标"])
by_os_goal = agg_block(ad_merged, ["系统", "目标"])
by_campaign = agg_block(ad_merged, ["系统", "目标", "Campaign"])

af_geo_sub = af_geo[["系统", "国家", "AF安装", "AF进服", "AF付费人数",
                      "AF付费次数", "AF收入"]]
fb_geo = fb_country.rename(columns={
    "国家/地区": "国家", "已花费金额 (USD)": "花费",
    "展示次数": "展示", "点击量（全部）": "点击",
    "应用安装量": "FB安装", "购物次数": "FB购物次数",
    "购物转化价值": "FB购物价值",
})[["系统", "国家", "花费", "展示", "点击", "FB安装",
    "FB购物次数", "FB购物价值"]].groupby(
    ["系统", "国家"], as_index=False).sum()
geo_merged = fb_geo.merge(af_geo_sub, on=["系统", "国家"], how="outer").fillna(0)
for col in ["花费", "展示", "点击", "FB安装", "FB购物次数", "FB购物价值",
            "AF安装", "AF进服", "AF付费人数", "AF付费次数", "AF收入"]:
    geo_merged[col] = pd.to_numeric(geo_merged[col], errors="coerce").fillna(0)
geo_merged["CTR(%)"] = geo_merged["点击"] / geo_merged["展示"].replace(0, pd.NA) * 100
geo_merged["CPI(AF)"] = geo_merged["花费"] / geo_merged["AF安装"].replace(0, pd.NA)
geo_merged["点击->安装率"] = geo_merged["AF安装"] / geo_merged["点击"].replace(0, pd.NA)
geo_merged["进服->付费率"] = geo_merged["AF付费人数"] / geo_merged["AF进服"].replace(0, pd.NA)
geo_merged["AF ROAS"] = geo_merged["AF收入"] / geo_merged["花费"].replace(0, pd.NA)
geo_merged["FB ROAS"] = geo_merged["FB购物价值"] / geo_merged["花费"].replace(0, pd.NA)
geo_merged = geo_merged.sort_values("花费", ascending=False)

creative = ad_merged.groupby("Ad", as_index=False).agg({
    "花费": "sum", "点击": "sum", "FB安装": "sum",
    "AF安装": "sum", "AF进服": "sum", "AF付费人数": "sum",
    "AF收入": "sum", "FB购物价值": "sum",
})
creative["CPI(AF)"] = creative["花费"] / creative["AF安装"].replace(0, pd.NA)
creative["AF ROAS"] = creative["AF收入"] / creative["花费"].replace(0, pd.NA)
creative["FB ROAS"] = creative["FB购物价值"] / creative["花费"].replace(0, pd.NA)
creative["综合ROAS"] = (creative["AF收入"].fillna(0) + creative["FB购物价值"].fillna(0)) / 2 / creative["花费"].replace(0, pd.NA)
creative = creative.sort_values("花费", ascending=False)

min_spend = 30
good_creative = creative[
    (creative["花费"] >= min_spend) &
    ((creative["AF ROAS"] >= 0.30) | (creative["FB ROAS"] >= 0.30))
].copy().sort_values("花费", ascending=False)

median_cpi = creative[creative["花费"] >= min_spend]["CPI(AF)"].median()
star_creative = creative[
    (creative["花费"] >= min_spend) &
    (creative["CPI(AF)"] <= median_cpi) &
    ((creative["AF ROAS"] >= 0.30) | (creative["FB ROAS"] >= 0.30))
].copy().sort_values(["AF ROAS", "FB ROAS"], ascending=False)

bad_creative = creative[
    (creative["花费"] >= 50) &
    (creative["AF ROAS"].fillna(0) < 0.05) &
    (creative["FB ROAS"].fillna(0) < 0.05)
].copy().sort_values("花费", ascending=False)

total_spend = fb["花费"].sum()
total_impr = fb["展示"].sum()
total_click = fb["点击"].sum()
total_fb_install = fb["FB安装"].sum()
total_af_install = af_ad["AF安装"].sum()
total_af_enter = af_ad["AF进服"].sum()
total_af_pay_users = af_ad["AF付费人数"].sum()
total_af_pay_cnt = af_ad["AF付费次数"].sum()
total_af_revenue = af_ad["AF收入"].sum()
total_fb_purchase_val = fb["FB购物价值"].sum()

def fmt(x, d=2):
    if pd.isna(x) or x is None: return "-"
    if isinstance(x, (int,)): return f"{x:,}"
    return f"{x:,.{d}f}"

def md_table(df, cols, headers=None, fmts=None):
    headers = headers or cols
    fmts = fmts or {}
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "|".join(["---"] * len(headers)) + "|"]
    for _, row in df.iterrows():
        cells = []
        for c in cols:
            v = row[c]
            f = fmts.get(c)
            if pd.isna(v):
                cells.append("-")
            elif isinstance(v, str):
                cells.append(v)
            elif isinstance(f, str):
                cells.append(f.format(v))
            else:
                cells.append(f"{v:,.0f}")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)

INT_FMT = "{:,.0f}"
MONEY_FMT = "${:,.2f}"
RATE_FMT = "{:.2%}"

kh_row = af_geo[(af_geo["系统"] == "iOS") & (af_geo["国家"] == "KH")]
kh_revenue = float(kh_row["AF收入"].sum()) if len(kh_row) else 0
kh_users = int(kh_row["AF付费人数"].sum()) if len(kh_row) else 0
kh_orders = int(kh_row["AF付费次数"].sum()) if len(kh_row) else 0
kh_share = kh_revenue / total_af_revenue if total_af_revenue else 0
af_revenue_ex_kh = total_af_revenue - kh_revenue
roas_ex_kh = af_revenue_ex_kh / total_spend if total_spend else 0

r = []
r.append("# 广告投放分析报告")
r.append(f"**投放周期**: 2026-04-16 ~ 2026-04-19(共 4 天)  ")
r.append(f"**渠道**: Facebook  |  **归因**: AppsFlyer\n")

r.append("## 执行摘要(结论先行)\n")
r.append(f"- **本次投放共花费 ${total_spend:,.2f}**,获得 "
         f"{int(total_af_install):,} 个安装(CPI ${total_spend/total_af_install:.2f})、"
         f"{int(total_af_pay_users):,} 个付费用户、AF 收入 ${total_af_revenue:,.2f},"
         f"**整体 AF ROAS {total_af_revenue/total_spend*100:.2f}%**,距 30% 目标仍有差距。")
r.append(f"- **⚠ 重要提示:柬埔寨(KH)1 位 iOS 超级付费玩家贡献 ${kh_revenue:,.2f}"
         f"(6 笔订单),占总 AF 收入 **{kh_share*100:.1f}%****。"
         f"剔除该用户后,真实 AF ROAS 仅 **{roas_ex_kh*100:.2f}%**,"
         f"需谨慎看待 iOS-AEO 的高 ROAS 表现(很可能是该大 R 贡献)。")
r.append(f"- **亮点**:Android 端买量效率高(CPI $1.16、点击→安装 20%);"
         f"iOS-AEO 系列 ROAS 表面亮眼但依赖单一大 R;"
         f"素材「端游交易迭代-6-改 logo」和「RORIM340 AI 生图」为吸量 + 高 ROAS 双优。")
r.append(f"- **不足**:AEO 花费占 61% 但扣除 KH 大 R 后 ROAS 不足 5%;"
         f"12 个素材合计花费超 $2,100 但 ROAS < 5%;"
         f"Retargeting 4 天 0 付费;iOS 整体 CPI 偏高($2.52)。")
r.append(f"- **下一步**:① 核实 KH 大 R 是否真实玩家 → 若是偶发,iOS ROAS 预期需下调;"
         f"② 扩量双优素材、淘汰 12 个低效素材;"
         f"③ MY/SG 变现稳定,预算继续倾斜;PH 只做装量不做付费;"
         f"④ Retargeting 暂停或重配受众。\n")

r.append("## 一、整体成效概览\n")
r.append(f"- **花费**: ${total_spend:,.2f}")
r.append(f"- **展示 / 点击**: {int(total_impr):,} / {int(total_click):,} (CTR {total_click/total_impr*100:.2f}%)")
r.append(f"- **CPM / CPC**: ${total_spend/total_impr*1000:.2f} / ${total_spend/total_click:.3f}")
r.append(f"- **安装 (FB / AF)**: {int(total_fb_install):,} / {int(total_af_install):,}")
r.append(f"  - **CPI**: FB ${total_spend/total_fb_install:.2f} | AF ${total_spend/total_af_install:.2f}")
r.append(f"  - **点击→安装率 (AF)**: {total_af_install/total_click*100:.2f}%")
r.append(f"- **AF 进服**: {int(total_af_enter):,} 人 (安装→进服 {total_af_enter/total_af_install*100:.1f}%)")
r.append(f"- **AF 付费**: {int(total_af_pay_users):,} 人 / {int(total_af_pay_cnt):,} 笔 (进服→付费 {total_af_pay_users/total_af_enter*100:.2f}%)")
r.append(f"- **AF 收入 / ROAS**: ${total_af_revenue:,.2f} / **{total_af_revenue/total_spend*100:.2f}%**")
r.append(f"  - 扣除 KH 大 R(${kh_revenue:,.2f})后 AF 收入 ${af_revenue_ex_kh:,.2f} / ROAS **{roas_ex_kh*100:.2f}%**")
r.append(f"- **FB 购物价值 / ROAS**: ${total_fb_purchase_val:,.2f} / **{total_fb_purchase_val/total_spend*100:.2f}%**")
r.append(f"- **CPA 付费用户**: ${total_spend/total_af_pay_users:.2f}\n")

r.append("## 二、分设备系统\n")
os_tbl = by_os.copy()
r.append(md_table(os_tbl,
    ["系统", "花费", "点击", "AF安装", "CPI(AF)", "点击->安装率",
     "AF进服", "AF付费人数", "AF ROAS"],
    headers=["系统", "花费", "点击", "AF安装", "CPI", "点击→安装",
             "进服", "付费人数", "AF ROAS"],
    fmts={"花费": MONEY_FMT, "点击": INT_FMT, "AF安装": INT_FMT,
          "CPI(AF)": MONEY_FMT, "点击->安装率": RATE_FMT,
          "AF进服": INT_FMT, "AF付费人数": INT_FMT,
          "AF ROAS": RATE_FMT}))
r.append("")

r.append("## 三、分地区(系统+国家)\n")
geo_show = geo_merged[geo_merged["花费"] >= 20].copy()
r.append(md_table(geo_show,
    ["系统", "国家", "花费", "点击", "AF安装", "CPI(AF)", "点击->安装率",
     "AF付费人数", "AF收入", "AF ROAS"],
    headers=["系统", "国家", "花费", "点击", "AF安装", "CPI", "点击→安装",
             "付费人数", "AF收入", "AF ROAS"],
    fmts={"花费": MONEY_FMT, "点击": INT_FMT, "AF安装": INT_FMT,
          "CPI(AF)": MONEY_FMT, "点击->安装率": RATE_FMT,
          "AF付费人数": INT_FMT, "AF收入": MONEY_FMT,
          "AF ROAS": RATE_FMT}))
r.append("")

r.append("## 四、分优化目标(MAI / AEO / Purchase / Retargeting)\n")
goal_tbl = by_goal[by_goal["花费"] > 0].copy()
r.append(md_table(goal_tbl,
    ["目标", "花费", "点击", "AF安装", "CPI(AF)", "点击->安装率",
     "AF付费人数", "AF收入", "AF ROAS"],
    headers=["目标", "花费", "点击", "AF安装", "CPI", "点击→安装",
             "付费人数", "AF收入", "AF ROAS"],
    fmts={"花费": MONEY_FMT, "点击": INT_FMT, "AF安装": INT_FMT,
          "CPI(AF)": MONEY_FMT, "点击->安装率": RATE_FMT,
          "AF付费人数": INT_FMT, "AF收入": MONEY_FMT,
          "AF ROAS": RATE_FMT}))
r.append("")

r.append("### 4.1 系统 × 优化目标 交叉\n")
r.append(md_table(by_os_goal[by_os_goal["花费"] >= 10],
    ["系统", "目标", "花费", "AF安装", "CPI(AF)", "AF付费人数",
     "AF收入", "AF ROAS"],
    headers=["系统", "目标", "花费", "AF安装", "CPI", "付费人数",
             "AF收入", "AF ROAS"],
    fmts={"花费": MONEY_FMT, "AF安装": INT_FMT, "CPI(AF)": MONEY_FMT,
          "AF付费人数": INT_FMT, "AF收入": MONEY_FMT,
          "AF ROAS": RATE_FMT}))
r.append("")

r.append("## 五、分广告系列(Top 15 by 花费)\n")
camp_top = by_campaign.head(15)
r.append(md_table(camp_top,
    ["系统", "目标", "Campaign", "花费", "AF安装", "CPI(AF)",
     "AF付费人数", "AF收入", "AF ROAS"],
    headers=["系统", "目标", "Campaign", "花费", "AF安装", "CPI",
             "付费人数", "AF收入", "AF ROAS"],
    fmts={"花费": MONEY_FMT, "AF安装": INT_FMT, "CPI(AF)": MONEY_FMT,
          "AF付费人数": INT_FMT, "AF收入": MONEY_FMT,
          "AF ROAS": RATE_FMT}))
r.append("")

r.append("## 六、素材表现分析\n")
r.append(f"> 分析口径:聚合所有系列下同名素材(广告名称),"
         f"仅纳入花费 ≥ ${min_spend} 的素材;ROAS=收入/花费\n")

r.append(f"### 6.1 🌟 吸量+高ROAS双优素材(CPI ≤ 中位数 ${median_cpi:.2f} 且 ROAS ≥ 30%)\n")
if len(star_creative):
    r.append(md_table(star_creative.head(20),
        ["Ad", "花费", "AF安装", "CPI(AF)", "AF付费人数",
         "AF收入", "AF ROAS", "FB购物价值", "FB ROAS"],
        headers=["素材", "花费", "AF安装", "CPI", "付费人数",
                 "AF收入", "AF ROAS", "FB购物价值", "FB ROAS"],
        fmts={"花费": MONEY_FMT, "AF安装": INT_FMT, "CPI(AF)": MONEY_FMT,
              "AF付费人数": INT_FMT, "AF收入": MONEY_FMT,
              "FB购物价值": MONEY_FMT,
              "AF ROAS": RATE_FMT, "FB ROAS": RATE_FMT}))
else:
    r.append("_无符合条件素材_")
r.append("")

r.append("### 6.2 所有 ROAS ≥ 30% 的素材(花费 ≥ $30)\n")
r.append(md_table(good_creative.head(20),
    ["Ad", "花费", "AF安装", "CPI(AF)", "AF付费人数",
     "AF收入", "AF ROAS", "FB购物价值", "FB ROAS"],
    headers=["素材", "花费", "AF安装", "CPI", "付费人数",
             "AF收入", "AF ROAS", "FB购物价值", "FB ROAS"],
    fmts={"花费": MONEY_FMT, "AF安装": INT_FMT, "CPI(AF)": MONEY_FMT,
          "AF付费人数": INT_FMT, "AF收入": MONEY_FMT,
          "FB购物价值": MONEY_FMT,
          "AF ROAS": RATE_FMT, "FB ROAS": RATE_FMT}))
r.append("")

r.append("### 6.3 ⚠ 高花费低ROAS素材(花费 ≥ $50 且 ROAS < 5%)\n")
if len(bad_creative):
    r.append(md_table(bad_creative.head(15),
        ["Ad", "花费", "AF安装", "CPI(AF)", "AF付费人数",
         "AF收入", "AF ROAS", "FB购物价值", "FB ROAS"],
        headers=["素材", "花费", "AF安装", "CPI", "付费人数",
                 "AF收入", "AF ROAS", "FB购物价值", "FB ROAS"],
        fmts={"花费": MONEY_FMT, "AF安装": INT_FMT, "CPI(AF)": MONEY_FMT,
              "AF付费人数": INT_FMT, "AF收入": MONEY_FMT,
              "FB购物价值": MONEY_FMT,
              "AF ROAS": RATE_FMT, "FB ROAS": RATE_FMT}))
else:
    r.append("_无符合条件素材_")
r.append("")

r.append("## 七、特别关注:柬埔寨(KH)超级付费玩家\n")
r.append(f"AF 地区数据中,iOS 柬埔寨(KH)出现 **1 位异常高付费用户**,"
         f"当周付费 **{kh_orders} 笔、累计 ${kh_revenue:,.2f}**,"
         f"**LT ARPPU 高达 ${kh_revenue/max(kh_users,1):,.2f}**。\n")
r.append(f"该用户对整体数据的影响:")
r.append(f"- 贡献全部 AF 收入的 **{kh_share*100:.1f}%**(${kh_revenue:,.2f} / ${total_af_revenue:,.2f})")
r.append(f"- 扣除该用户后 AF ROAS 从 {total_af_revenue/total_spend*100:.2f}% 降至 **{roas_ex_kh*100:.2f}%**")
r.append(f"- iOS-AEO 系列 ROAS 63.76% 几乎全部由此人贡献(iOS-AEO 总 AF 收入 $693.90,"
         f"其中 ${kh_revenue:,.2f} 来自 KH)\n")
r.append(f"**风险与建议**:")
r.append(f"- 该用户为鲸鱼级大 R,具有偶发性,不宜以此推算 iOS 真实 ROAS 水平")
r.append(f"- 建议排查该用户画像(来源素材、设备、活跃度)以判断:")
r.append(f"  - 是否为真实玩家(反作弊需过一遍 AF 风控)")
r.append(f"  - 是否有机会主动维护(LTV 值得单独运营资源投入)")
r.append(f"- 做 ROAS 评估时建议同时看「含 KH」和「剔除 KH」两条口径\n")

r.append("## 八、每日趋势(AF 口径)\n")
daily = af_daily.groupby(["系统", "日期"], as_index=False).agg({
    "AF安装": "sum", "AF进服": "sum", "AF付费人数": "sum",
    "AF收入": "sum", "AF 1日留存": "mean",
}).sort_values(["系统", "日期"])
r.append(md_table(daily,
    ["系统", "日期", "AF安装", "AF进服", "AF付费人数", "AF收入", "AF 1日留存"],
    headers=["系统", "日期", "AF安装", "进服", "付费人数", "AF收入", "1日留存"],
    fmts={"AF安装": INT_FMT, "AF进服": INT_FMT, "AF付费人数": INT_FMT,
          "AF收入": MONEY_FMT, "AF 1日留存": RATE_FMT}))
r.append("")

r.append("## 九、结论与改进建议\n")

by_os_dict = by_os.set_index("系统").to_dict("index")
by_goal_dict = by_goal.set_index("目标").to_dict("index")

android_roas = by_os_dict.get("Android", {}).get("AF ROAS", 0)
ios_roas = by_os_dict.get("iOS", {}).get("AF ROAS", 0)
android_cpi = by_os_dict.get("Android", {}).get("CPI(AF)", 0)
ios_cpi = by_os_dict.get("iOS", {}).get("CPI(AF)", 0)
mai_roas = by_goal_dict.get("MAI", {}).get("AF ROAS", 0)
aeo_roas = by_goal_dict.get("AEO", {}).get("AF ROAS", 0)

r.append("### ✅ 亮点\n")
bullets = []
top_geo = geo_merged.sort_values("AF ROAS", ascending=False, na_position="last")
top_geo = top_geo[top_geo["花费"] >= 30].head(3)
if len(top_geo):
    names = "、".join([f"{r_['系统']}-{r_['国家']}(ROAS {r_['AF ROAS']*100:.1f}%)"
                       for _, r_ in top_geo.iterrows()])
    bullets.append(f"**高ROAS地区**:{names}")
android_spend = by_os_dict.get("Android", {}).get("花费", 0)
ios_spend = by_os_dict.get("iOS", {}).get("花费", 0)
ios_af_revenue_true = by_os_dict.get("iOS", {}).get("AF收入", 0) - kh_revenue
ios_roas_true = ios_af_revenue_true / ios_spend if ios_spend else 0
if android_roas > ios_roas_true:
    bullets.append(f"**Android 为真实变现主力**:剔除 KH 大 R 后 iOS ROAS 降至 "
                   f"{ios_roas_true*100:.2f}%,低于 Android {android_roas*100:.2f}%;"
                   f"Android CPI 更便宜(${android_cpi:,.2f} vs ${ios_cpi:,.2f})、"
                   f"点击→安装更高")
if len(star_creative):
    bullets.append(f"**双优素材 {len(star_creative)} 个**:CPI 低于中位数且 ROAS ≥ 30%,"
                   f"Top: {star_creative.iloc[0]['Ad']} (ROAS {(star_creative.iloc[0]['AF ROAS'] or 0)*100:.1f}%)")
android_click_rate = by_os_dict.get("Android", {}).get("点击->安装率", 0)
if android_click_rate > 0.15:
    bullets.append(f"**Android 点击转化高效**:点击→安装 {android_click_rate*100:.1f}%,CPI 仅 ${android_cpi:,.2f}")
for b in bullets: r.append(f"- {b}")
r.append("")

r.append("### ⚠ 不足\n")
issues = []
overall_roas = total_af_revenue / total_spend
if overall_roas < 0.30:
    issues.append(f"**整体 ROAS 偏低**:仅 {overall_roas*100:.1f}%,距离 30% 目标差 "
                  f"{(0.30-overall_roas)*100:.1f} 个百分点,回本周期较长")
if aeo_roas < mai_roas and by_goal_dict.get("AEO", {}).get("花费", 0) > 500:
    issues.append(f"**AEO 花费大但 ROAS 低于 MAI**:AEO ROAS {aeo_roas*100:.1f}% vs MAI {mai_roas*100:.1f}%,"
                  f"AEO 应以付费事件为导向,结果反不如装量目标")
if len(bad_creative):
    bad_spend = bad_creative["花费"].sum()
    issues.append(f"**{len(bad_creative)} 个高花费低回收素材**:合计花费 ${bad_spend:,.0f},"
                  f"ROAS < 5%,代表:{bad_creative.iloc[0]['Ad']}(${bad_creative.iloc[0]['花费']:,.0f})")
low_geo = geo_merged[(geo_merged["花费"] >= 100) & (geo_merged["AF ROAS"] < 0.05)]
if len(low_geo):
    names = "、".join([f"{r_['系统']}-{r_['国家']}" for _, r_ in low_geo.iterrows()])
    issues.append(f"**低效地区**:{names} 花费过百但 AF ROAS < 5%")
rt = by_goal_dict.get("MAI-Retargeting", {})
if rt.get("花费", 0) > 100 and rt.get("AF ROAS", 0) < 0.02:
    issues.append(f"**Retargeting 基本无回流**:花费 ${rt['花费']:,.0f} AF ROAS {rt['AF ROAS']*100:.2f}%")
for b in issues: r.append(f"- {b}")
r.append("")

r.append("### 🎯 改进建议\n")
r.append("**1. 素材调优**")
r.append("- 加大「吸量+高 ROAS 双优素材」预算权重(见第六章 6.1 节),优先在高 ROAS 地区/系统复投,并做 1:1 衍生(同风格/同模板)")
r.append("- 立即暂停或减预算「高花费低回收素材」(见第六章 6.3 节),释放预算给优质素材")
r.append("- 素材更新节奏建议每周新增 3-5 条 AI 生图纯展示向,当前该类目吸量最强")
r.append("")
r.append("**2. 预算重配**")
r.append(f"- iOS ROAS 表面高(29.2%)但严重依赖 KH 大 R(见第七章),扣除后接近 Android 水平,不建议盲目倾斜 iOS")
r.append("- 地区层面:MY/SG 变现稳定可继续加码;PH 安装量大但付费薄弱,建议仅作装量渠道不做 ROAS 考核;TH 需再观察")
r.append("")
r.append("**3. 优化目标**")
if mai_roas > aeo_roas:
    r.append("- 重新评估 AEO 设置:当前 AEO 花费占比高但扣除大 R 后 ROAS 仍低于 MAI,建议小批量测试 VO (Value Optimization) 事件或提高出价下限")
r.append("- Retargeting 4 天 0 付费,建议暂停并核查受众包设置,或将预算移至 MAI 新量")
r.append("")
r.append("**4. 数据与监控**")
r.append("- 建议建立 CPI × ROAS 四象限素材排行榜,每日/周定期淘汰右下象限素材")
r.append("- 留存数据窗口较短(1日/2日),建议等数据完整后补看 7日/14日留存,再判断长期 ROI")
r.append("- ROAS 评估建议同时看「含 KH」和「剔除 KH」两条口径,避免被单一大 R 误导决策")
r.append("")

with open(REPORT, "w", encoding="utf-8") as f:
    f.write("\n".join(r))

with pd.ExcelWriter(XLSX, engine="openpyxl", mode="a",
                     if_sheet_exists="replace") as writer:
    by_os.to_excel(writer, sheet_name="分析_系统", index=False)
    by_goal.to_excel(writer, sheet_name="分析_优化目标", index=False)
    by_os_goal.to_excel(writer, sheet_name="分析_系统x目标", index=False)
    by_campaign.to_excel(writer, sheet_name="分析_广告系列", index=False)
    geo_merged.to_excel(writer, sheet_name="分析_地区", index=False)
    creative.to_excel(writer, sheet_name="分析_素材汇总", index=False)
    star_creative.to_excel(writer, sheet_name="分析_双优素材", index=False)
    good_creative.to_excel(writer, sheet_name="分析_ROAS≥30%素材", index=False)
    bad_creative.to_excel(writer, sheet_name="分析_低效素材", index=False)

print(f"报告: {REPORT}")
print(f"Excel (新增分析sheet): {XLSX}")
print(f"\n关键数据核对:")
print(f"  总花费 ${total_spend:,.2f}, FB安装 {int(total_fb_install)}, AF安装 {int(total_af_install)}")
print(f"  AF收入 ${total_af_revenue:,.2f}, AF ROAS {total_af_revenue/total_spend*100:.2f}%")
print(f"  FB购物价值 ${total_fb_purchase_val:,.2f}, FB ROAS {total_fb_purchase_val/total_spend*100:.2f}%")
print(f"  双优素材: {len(star_creative)}, ROAS≥30%素材: {len(good_creative)}, 低效: {len(bad_creative)}")
