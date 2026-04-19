import pandas as pd
import re
from pathlib import Path
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent
FB_DIR = ROOT / "Facebook"
OUT = ROOT / "投放分析报告_汇总.xlsx"

MD_REPORT = ROOT / "投放分析报告_2026-04-16_2026-04-19.md"

fb = pd.read_csv(FB_DIR / "FB系列广告 只看消耗 展示 点击4-月-16-2026-4-月-19-2026.csv")
fb = fb[fb["广告系列名称"].notna()].copy()
af = pd.read_csv(FB_DIR / "AF-16-19 系列广告数据.csv")

fb = fb.rename(columns={
    "广告系列名称": "Campaign", "广告名称": "Ad",
    "已花费金额 (USD)": "花费", "应用安装量": "FB安装",
    "购物次数": "FB购物次数", "购物转化价值": "FB收入",
})
af = af.rename(columns={
    "Total attributions appsflyer": "AF安装",
    "Unique users ltv days cumulative appsflyer purchase_value": "AF付费人数",
    "Revenue ltv days cumulative appsflyer purchase_value": "AF收入",
})

def is_fp(c): return "#FP" in c
def os_of(c): return "iOS" if "iOS" in c else ("Android" if "Android" in c else "")
def region_of(c):
    for r in ["SEA", "MY+SG", "TH", "PH", "MY", "ID"]:
        if f"-{r}-" in c: return r
    return ""
def goal_of(c):
    u = c.upper()
    if "RETARGETING" in u: return "MAI-Retargeting"
    if "-AEO" in u: return "AEO"
    if "-MAI" in u: return "MAI"
    if "PURCHASE" in u: return "Purchase"
    if "30MIN" in u: return "30min"
    return "其他"
def short_id(c):
    m = re.search(r"ROG-(\d+|FB-[A-Z+]+)", c)
    core = m.group(0) if m else c[:20]
    os_ = "iOS" if "iOS" in c else ("And" if "Android" in c else "")
    return f"{core}·{os_}·{goal_of(c)}"

merged = fb[["Campaign", "Ad", "花费", "FB安装", "FB收入"]].merge(
    af[["Campaign", "Ad", "AF安装", "AF付费人数", "AF收入"]],
    on=["Campaign", "Ad"], how="left")
merged["组别"] = merged["Campaign"].map(lambda c: "设计负责" if is_fp(c) else "投放负责")
merged["系统"] = merged["Campaign"].map(os_of)
merged["地区"] = merged["Campaign"].map(region_of)
merged["目标"] = merged["Campaign"].map(goal_of)
merged["系列"] = merged["Campaign"].map(short_id)

budget_rows = [
    {"项目": "iOS", "原规划": 6000, "实际分配": 6000,
     "实际花费": 2413.99, "执行率": 0.4023,
     "AF ROAS": 0.2916},
    {"项目": "Android · 投放负责", "原规划": 9000, "实际分配": 4000,
     "实际花费": 2702.00, "执行率": 0.6755,
     "AF ROAS": 0.0813},
    {"项目": "投放负责 小计", "原规划": 15000, "实际分配": 10000,
     "实际花费": 5115.99, "执行率": 0.5116,
     "AF ROAS": 0.1805},
    {"项目": "Android · 设计负责", "原规划": None, "实际分配": 5000,
     "实际花费": 1981.46, "执行率": 0.3963,
     "AF ROAS": 0.0262},
    {"项目": "总计", "原规划": 15000, "实际分配": 15000,
     "实际花费": 7097.45, "执行率": 0.4732,
     "AF ROAS": 0.1374},
]
budget_df = pd.DataFrame(budget_rows)

camp_agg = merged.groupby(
    ["组别", "系统", "地区", "目标", "Campaign", "系列"], as_index=False, dropna=False
).agg({"花费": "sum", "AF安装": "sum", "AF付费人数": "sum", "AF收入": "sum"})
camp_agg["安装单价"] = camp_agg["花费"] / camp_agg["AF安装"]
camp_agg["ROAS"] = camp_agg["AF收入"] / camp_agg["花费"]
camp_agg = camp_agg.sort_values(["组别", "花费"], ascending=[True, False])
camp_agg = camp_agg[["组别", "系列", "Campaign", "系统", "地区", "目标",
                     "花费", "AF安装", "安装单价", "AF付费人数",
                     "AF收入", "ROAS"]].rename(columns={
    "Campaign": "系列全名", "AF安装": "安装", "AF付费人数": "付费人数",
    "AF收入": "收入"})

MIN_CREATIVE_SPEND = 1
cre_main = merged[merged["花费"] >= MIN_CREATIVE_SPEND].copy()
cre_main["安装单价"] = cre_main["花费"] / cre_main["AF安装"]
cre_main["ROAS"] = cre_main["AF收入"] / cre_main["花费"]
cre_main = cre_main.sort_values(["组别", "花费"], ascending=[True, False])
cre_main = cre_main[["组别", "系列", "Ad", "系统", "地区", "目标",
                     "花费", "AF安装", "安装单价", "AF付费人数",
                     "AF收入", "ROAS"]].rename(columns={
    "Ad": "素材", "AF安装": "安装", "AF付费人数": "付费人数",
    "AF收入": "收入"})

small_rows = []
for grp in ["投放负责", "设计负责"]:
    sub = merged[(merged["组别"] == grp) & (merged["花费"] < MIN_CREATIVE_SPEND)]
    if len(sub):
        s_spend = sub["花费"].sum(); s_install = sub["AF安装"].sum()
        s_rev = sub["AF收入"].sum(); s_pay = sub["AF付费人数"].sum()
        small_rows.append({
            "组别": grp, "系列": f"小额聚合", "素材": f"其他 {len(sub)} 条 <${MIN_CREATIVE_SPEND}",
            "系统": "-", "地区": "-", "目标": "-",
            "花费": s_spend, "安装": s_install,
            "安装单价": s_spend/s_install if s_install else None,
            "付费人数": s_pay, "收入": s_rev,
            "ROAS": s_rev/s_spend if s_spend else None,
        })
cre_main = pd.concat([cre_main, pd.DataFrame(small_rows)], ignore_index=True)

report_lines = MD_REPORT.read_text(encoding="utf-8").splitlines()
report_df = pd.DataFrame({"内容": report_lines})

HEADER_FILL = PatternFill("solid", fgColor="2F5496")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
TOTAL_FILL = PatternFill("solid", fgColor="DDEBF7")
TOTAL_FONT = Font(bold=True)
GROUP_FILL = PatternFill("solid", fgColor="FFF2CC")
BORDER = Border(
    left=Side(style="thin", color="BFBFBF"),
    right=Side(style="thin", color="BFBFBF"),
    top=Side(style="thin", color="BFBFBF"),
    bottom=Side(style="thin", color="BFBFBF"),
)

def auto_width(ws, min_w=10, max_w=44):
    for col in ws.columns:
        col_letter = col[0].column_letter
        lens = []
        for c in col:
            v = c.value
            if v is None: continue
            s = str(v)
            asian = sum(1 for ch in s if ord(ch) > 127)
            lens.append(len(s) + asian)
        if lens:
            ws.column_dimensions[col_letter].width = min(max(max(lens) + 2, min_w), max_w)

def fmt_header(ws, row=1):
    for cell in ws[row]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = BORDER

def style_data(ws, start_row=2):
    for row in ws.iter_rows(min_row=start_row):
        for cell in row:
            cell.border = BORDER
            if cell.alignment.horizontal is None:
                cell.alignment = Alignment(vertical="center")

with pd.ExcelWriter(OUT, engine="openpyxl") as writer:
    report_df.to_excel(writer, sheet_name="01_投放分析报告", index=False)
    budget_df.to_excel(writer, sheet_name="02_预算执行概况", index=False)
    camp_agg.to_excel(writer, sheet_name="03_分系列数据", index=False)
    cre_main.to_excel(writer, sheet_name="04_分素材数据", index=False)

    wb = writer.book

    ws = wb["01_投放分析报告"]
    ws.column_dimensions["A"].width = 120
    ws.cell(row=1, column=1).fill = HEADER_FILL
    ws.cell(row=1, column=1).font = HEADER_FONT
    ws.cell(row=1, column=1).alignment = Alignment(horizontal="left")
    for r in range(2, ws.max_row + 1):
        cell = ws.cell(row=r, column=1)
        val = str(cell.value or "")
        cell.alignment = Alignment(wrap_text=False, vertical="center")
        if val.startswith("# "):
            cell.font = Font(bold=True, size=16, color="1F3864")
        elif val.startswith("## "):
            cell.font = Font(bold=True, size=13, color="2F5496")
        elif val.startswith("### "):
            cell.font = Font(bold=True, size=11, color="2F5496")
        elif val.startswith("**") or val.startswith("- **"):
            cell.font = Font(bold=True)
    ws.freeze_panes = "A2"

    BUDGET_COLORS = {
        "iOS": PatternFill("solid", fgColor="DEEBF7"),
        "Android · 投放负责": PatternFill("solid", fgColor="DEEBF7"),
        "投放负责 小计": PatternFill("solid", fgColor="9DC3E6"),
        "Android · 设计负责": PatternFill("solid", fgColor="FCE4D6"),
        "总计": PatternFill("solid", fgColor="BFBFBF"),
    }
    BOLD_ROWS = {"投放负责 小计", "总计"}

    ws = wb["02_预算执行概况"]
    fmt_header(ws)
    for r in range(2, ws.max_row + 1):
        proj = ws.cell(row=r, column=1).value
        fill = BUDGET_COLORS.get(proj)
        for c in range(1, ws.max_column + 1):
            ws.cell(row=r, column=c).border = BORDER
            if fill: ws.cell(row=r, column=c).fill = fill
            if proj in BOLD_ROWS:
                ws.cell(row=r, column=c).font = TOTAL_FONT
        for col_idx, col_name in enumerate(budget_df.columns, start=1):
            val = ws.cell(row=r, column=col_idx).value
            if val is None: continue
            if col_name in ("原规划", "实际分配", "实际花费"):
                ws.cell(row=r, column=col_idx).number_format = '"$"#,##0.00'
            elif col_name in ("执行率", "AF ROAS"):
                ws.cell(row=r, column=col_idx).number_format = "0.00%"
    auto_width(ws)
    ws.freeze_panes = "A2"

    def style_money_pct(ws, money_cols, pct_cols):
        header = [c.value for c in ws[1]]
        for col_name in money_cols:
            if col_name not in header: continue
            idx = header.index(col_name) + 1
            for r in range(2, ws.max_row + 1):
                ws.cell(row=r, column=idx).number_format = '"$"#,##0.00'
        for col_name in pct_cols:
            if col_name not in header: continue
            idx = header.index(col_name) + 1
            for r in range(2, ws.max_row + 1):
                ws.cell(row=r, column=idx).number_format = "0.00%"

    for sheet_name in ("03_分系列数据", "04_分素材数据"):
        ws = wb[sheet_name]
        fmt_header(ws)
        style_money_pct(ws,
            money_cols=["花费", "安装单价", "收入"],
            pct_cols=["ROAS"])
        header = [c.value for c in ws[1]]
        group_idx = header.index("组别") + 1
        last_group = None
        for r in range(2, ws.max_row + 1):
            cur_group = ws.cell(row=r, column=group_idx).value
            for c in range(1, ws.max_column + 1):
                ws.cell(row=r, column=c).border = BORDER
            if cur_group != last_group:
                for c in range(1, ws.max_column + 1):
                    ws.cell(row=r, column=c).fill = GROUP_FILL
                    ws.cell(row=r, column=c).font = TOTAL_FONT
                last_group = cur_group
        auto_width(ws, max_w=50)
        ws.freeze_panes = "B2"

print(f"已输出: {OUT}")
print(f"sheet 1: 投放分析报告 {len(report_df)} 行")
print(f"sheet 2: 预算执行概况 {len(budget_df)} 行")
print(f"sheet 3: 分系列数据 {len(camp_agg)} 行")
print(f"sheet 4: 分素材数据 {len(cre_main)} 行")
