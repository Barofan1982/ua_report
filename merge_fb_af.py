import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FB_DIR = ROOT / "Facebook"
OUT = ROOT / "FB_AF合并数据_2026-04-16_2026-04-19.xlsx"

APP_OS = {
    "com.ggv.rogsea.aos": "Android",
    "id6740516890": "iOS",
}

def parse_os_from_campaign(name: str) -> str:
    if not isinstance(name, str):
        return ""
    if "Android" in name:
        return "Android"
    if "iOS" in name:
        return "iOS"
    return ""

fb_ad = pd.read_csv(FB_DIR / "FB系列广告 只看消耗 展示 点击4-月-16-2026-4-月-19-2026.csv")
fb_ad = fb_ad[fb_ad["广告系列名称"].notna()].copy()

af_ad = pd.read_csv(FB_DIR / "AF-16-19 系列广告数据.csv")

fb_ad_keep = fb_ad[[
    "广告系列名称", "广告名称", "投放状态",
    "已花费金额 (USD)", "展示次数", "千次展示费用",
    "点击量（全部）", "点击率（全部）",
    "应用安装量", "单次应用安装费用",
    "购物次数", "购物转化价值", "ROAS", "单次点击费用（全部）",
]].rename(columns={
    "广告系列名称": "Campaign", "广告名称": "Ad",
    "投放状态": "FB投放状态",
    "已花费金额 (USD)": "FB花费(USD)", "展示次数": "FB展示次数",
    "千次展示费用": "FB CPM",
    "点击量（全部）": "FB点击量", "点击率（全部）": "FB CTR(%)",
    "应用安装量": "FB应用安装量", "单次应用安装费用": "FB CPI",
    "购物次数": "FB购物次数", "购物转化价值": "FB购物转化价值",
    "ROAS": "FB ROAS", "单次点击费用（全部）": "FB CPC",
})

af_ad_keep = af_ad[[
    "Campaign", "Ad",
    "Total attributions appsflyer",
    "Unique users ltv days cumulative appsflyer enter_server",
    "Conversion rate ltv days cumulative appsflyer enter_server",
    "Unique users ltv days cumulative appsflyer purchase_value",
    "Count ltv days cumulative appsflyer purchase_value",
    "Revenue ltv days cumulative appsflyer purchase_value",
    "设备ARPU", "LT ARPPU",
    "Retention rate 1 days on-period appsflyer",
    "Retention rate 2 days on-period appsflyer",
    "Retention rate 6 days on-period appsflyer",
    "Unique users ltv days cumulative appsflyer play_time_30mins",
    "Conversion rate ltv days cumulative appsflyer play_time_30mins",
]].rename(columns={
    "Total attributions appsflyer": "AF归因安装",
    "Unique users ltv days cumulative appsflyer enter_server": "AF进服人数",
    "Conversion rate ltv days cumulative appsflyer enter_server": "AF进服率",
    "Unique users ltv days cumulative appsflyer purchase_value": "AF付费人数",
    "Count ltv days cumulative appsflyer purchase_value": "AF付费次数",
    "Revenue ltv days cumulative appsflyer purchase_value": "AF收入(USD)",
    "设备ARPU": "AF设备ARPU", "LT ARPPU": "AF LT ARPPU",
    "Retention rate 1 days on-period appsflyer": "AF 1日留存",
    "Retention rate 2 days on-period appsflyer": "AF 2日留存",
    "Retention rate 6 days on-period appsflyer": "AF 6日留存",
    "Unique users ltv days cumulative appsflyer play_time_30mins": "AF 30min游玩人数",
    "Conversion rate ltv days cumulative appsflyer play_time_30mins": "AF 30min游玩率",
})

merged_ad = fb_ad_keep.merge(af_ad_keep, on=["Campaign", "Ad"], how="outer")
merged_ad["系统"] = merged_ad["Campaign"].map(parse_os_from_campaign)
merged_ad["点击->安装(AF)转化率"] = merged_ad["AF归因安装"] / merged_ad["FB点击量"]
merged_ad["点击->进服转化率"] = merged_ad["AF进服人数"] / merged_ad["FB点击量"]
merged_ad["点击->付费转化率"] = merged_ad["AF付费人数"] / merged_ad["FB点击量"]
merged_ad["AF安装成本(USD)"] = merged_ad["FB花费(USD)"] / merged_ad["AF归因安装"]
merged_ad["AF付费用户成本(USD)"] = merged_ad["FB花费(USD)"] / merged_ad["AF付费人数"]
merged_ad["AF ROAS"] = merged_ad["AF收入(USD)"] / merged_ad["FB花费(USD)"]

cols_order = [
    "系统", "Campaign", "Ad", "FB投放状态",
    "FB花费(USD)", "FB展示次数", "FB CPM", "FB点击量", "FB CTR(%)", "FB CPC",
    "FB应用安装量", "FB CPI",
    "FB购物次数", "FB购物转化价值", "FB ROAS",
    "AF归因安装", "点击->安装(AF)转化率", "AF安装成本(USD)",
    "AF进服人数", "AF进服率", "点击->进服转化率",
    "AF 30min游玩人数", "AF 30min游玩率",
    "AF付费人数", "AF付费次数", "AF收入(USD)", "AF ROAS",
    "AF付费用户成本(USD)", "点击->付费转化率",
    "AF设备ARPU", "AF LT ARPPU",
    "AF 1日留存", "AF 2日留存", "AF 6日留存",
]
merged_ad = merged_ad[cols_order].sort_values("FB花费(USD)", ascending=False, na_position="last")

af_daily = pd.read_csv(FB_DIR / "AF设备按天.csv")
af_daily["系统"] = af_daily["App"].map(APP_OS).fillna(af_daily["App"])
af_daily = af_daily.rename(columns={
    "Date": "日期",
    "Total attributions appsflyer": "AF归因安装",
    "Unique users ltv days cumulative appsflyer enter_server": "AF进服人数",
    "Conversion rate ltv days cumulative appsflyer enter_server": "AF进服率",
    "Unique users ltv days cumulative appsflyer purchase_value": "AF付费人数",
    "Count ltv days cumulative appsflyer purchase_value": "AF付费次数",
    "Revenue ltv days cumulative appsflyer purchase_value": "AF收入(USD)",
    "LT ARPPU": "AF LT ARPPU", "单次付费收入": "AF单次付费收入",
    "Retention rate 1 days on-period appsflyer": "AF 1日留存",
    "Retention rate 2 days on-period appsflyer": "AF 2日留存",
    "Retention rate 6 days on-period appsflyer": "AF 6日留存",
})
af_daily_cols = ["系统", "日期", "AF归因安装", "AF进服人数", "AF进服率",
                 "AF付费人数", "AF付费次数", "AF收入(USD)",
                 "AF单次付费收入", "AF LT ARPPU",
                 "AF 1日留存", "AF 2日留存", "AF 6日留存"]
af_daily = af_daily[af_daily_cols].sort_values(["系统", "日期"])

af_geo = pd.read_csv(FB_DIR / "AF设备地区.csv")
af_geo["系统"] = af_geo["App"].map(APP_OS).fillna(af_geo["App"])
af_geo = af_geo.rename(columns={
    "Geo": "国家",
    "Total attributions appsflyer": "AF归因安装",
    "Unique users ltv days cumulative appsflyer enter_server": "AF进服人数",
    "Conversion rate ltv days cumulative appsflyer enter_server": "AF进服率",
    "Unique users ltv days cumulative appsflyer purchase_value": "AF付费人数",
    "Count ltv days cumulative appsflyer purchase_value": "AF付费次数",
    "Revenue ltv days cumulative appsflyer purchase_value": "AF收入(USD)",
    "LT ARPPU": "AF LT ARPPU", "单次付费收入": "AF单次付费收入",
    "Retention rate 1 days on-period appsflyer": "AF 1日留存",
    "Retention rate 2 days on-period appsflyer": "AF 2日留存",
})

fb_country = pd.read_csv(FB_DIR / "FB系列国家4-月-16-2026-4-月-19-2026.csv")
fb_country = fb_country[fb_country["广告系列名称"].notna()].copy()
fb_country["系统"] = fb_country["广告系列名称"].map(parse_os_from_campaign)
fb_country_agg = fb_country.groupby(["系统", "国家/地区"], as_index=False).agg({
    "已花费金额 (USD)": "sum",
    "展示次数": "sum",
    "点击量（全部）": "sum",
    "应用安装量": "sum",
    "购物次数": "sum",
    "购物转化价值": "sum",
}).rename(columns={
    "国家/地区": "国家",
    "已花费金额 (USD)": "FB花费(USD)",
    "展示次数": "FB展示次数",
    "点击量（全部）": "FB点击量",
    "应用安装量": "FB应用安装量",
    "购物次数": "FB购物次数",
    "购物转化价值": "FB购物转化价值",
})
fb_country_agg["FB CPM"] = fb_country_agg["FB花费(USD)"] / fb_country_agg["FB展示次数"] * 1000
fb_country_agg["FB CTR(%)"] = fb_country_agg["FB点击量"] / fb_country_agg["FB展示次数"] * 100
fb_country_agg["FB CPC"] = fb_country_agg["FB花费(USD)"] / fb_country_agg["FB点击量"]
fb_country_agg["FB CPI"] = fb_country_agg["FB花费(USD)"] / fb_country_agg["FB应用安装量"]
fb_country_agg["FB ROAS"] = fb_country_agg["FB购物转化价值"] / fb_country_agg["FB花费(USD)"]

merged_geo = fb_country_agg.merge(af_geo.drop(columns=["App"]),
                                   on=["系统", "国家"], how="outer")
merged_geo["点击->安装(AF)转化率"] = merged_geo["AF归因安装"] / merged_geo["FB点击量"]
merged_geo["点击->进服转化率"] = merged_geo["AF进服人数"] / merged_geo["FB点击量"]
merged_geo["点击->付费转化率"] = merged_geo["AF付费人数"] / merged_geo["FB点击量"]
merged_geo["AF安装成本(USD)"] = merged_geo["FB花费(USD)"] / merged_geo["AF归因安装"]
merged_geo["AF ROAS"] = merged_geo["AF收入(USD)"] / merged_geo["FB花费(USD)"]

geo_cols = [
    "系统", "国家",
    "FB花费(USD)", "FB展示次数", "FB CPM", "FB点击量", "FB CTR(%)", "FB CPC",
    "FB应用安装量", "FB CPI", "FB购物次数", "FB购物转化价值", "FB ROAS",
    "AF归因安装", "点击->安装(AF)转化率", "AF安装成本(USD)",
    "AF进服人数", "AF进服率", "点击->进服转化率",
    "AF付费人数", "AF付费次数", "AF收入(USD)", "AF ROAS",
    "点击->付费转化率",
    "AF LT ARPPU", "AF单次付费收入",
    "AF 1日留存", "AF 2日留存",
]
merged_geo = merged_geo[geo_cols].sort_values(
    "FB花费(USD)", ascending=False, na_position="last")

fb_ga = pd.read_csv(FB_DIR / "FB性别-年龄-4-月-16-2026-4-月-19-2026.csv")
fb_ga = fb_ga[fb_ga["性别"].notna() | fb_ga["年龄"].notna()].copy()
fb_ga = fb_ga.rename(columns={
    "已花费金额 (USD)": "FB花费(USD)",
    "展示次数": "FB展示次数", "千次展示费用": "FB CPM",
    "点击量（全部）": "FB点击量", "点击率（全部）": "FB CTR(%)",
    "应用安装量": "FB应用安装量", "单次应用安装费用": "FB CPI",
    "购物次数": "FB购物次数", "购物转化价值": "FB购物转化价值",
    "ROAS": "FB ROAS", "单次购物费用": "FB单次购物费用",
    "单次点击费用（全部）": "FB CPC",
})
fb_ga_cols = ["性别", "年龄", "FB花费(USD)", "FB展示次数", "FB CPM",
              "FB点击量", "FB CTR(%)", "FB CPC",
              "FB应用安装量", "FB CPI",
              "FB购物次数", "FB购物转化价值", "FB ROAS", "FB单次购物费用",
              "报告开始日期", "报告结束日期"]
fb_ga = fb_ga[fb_ga_cols].sort_values("FB花费(USD)", ascending=False)

with pd.ExcelWriter(OUT, engine="openpyxl") as writer:
    merged_ad.to_excel(writer, sheet_name="系列x广告(FB+AF)", index=False)
    af_daily.to_excel(writer, sheet_name="系统x日期(AF)", index=False)
    merged_geo.to_excel(writer, sheet_name="系统x地区(FB+AF)", index=False)
    fb_ga.to_excel(writer, sheet_name="性别x年龄(FB)", index=False)

    for sheet in writer.sheets.values():
        for col_cells in sheet.columns:
            max_len = max((len(str(c.value)) if c.value is not None else 0)
                          for c in col_cells)
            sheet.column_dimensions[col_cells[0].column_letter].width = min(
                max(max_len + 2, 10), 40)
        sheet.freeze_panes = "A2"

print(f"已输出: {OUT}")
print(f"  - 系列x广告(FB+AF): {len(merged_ad)} 行")
print(f"  - 系统x日期(AF):    {len(af_daily)} 行")
print(f"  - 系统x地区(FB+AF): {len(merged_geo)} 行")
print(f"  - 性别x年龄(FB):    {len(fb_ga)} 行")
