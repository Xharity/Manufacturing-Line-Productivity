"""
Generate the Power BI report (PBIR) for the Manufacturing Line Productivity PBIP project.
Design: a wine banner naming the data set on every page, white cards with a thin rose edge on a warm grey page,
wine for favourable answers and greys for unfavourable ones. Insight text sits below each visual, in Aptos.
Run after build_semantic_model.py; validate with: powerbi-report-author validate powerbi/project/Manufacturing.Report
"""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REP = ROOT / "powerbi" / "project" / "Manufacturing.Report"
DEFN = REP / "definition"
PAGES = DEFN / "pages"
RES = REP / "StaticResources" / "RegisteredResources"
VC_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
INK, SUB, WINE, ROSE, BLUSH = "#14262C", "#3B4D54", "#0F4C5C", "#E7B48F", "#FFFFFF"
ORANGE = "#C0652A"
PETROL_DEEP, PETROL_SOFT = "#0A3440", "#7FA6AE"
GREY_DARK, GREY_LIGHT, PAGE_BG, EDGE = "#5B6E74", "#C5D5D8", "#F3EFE8", "#FFFFFF"
FONT = "Aptos, 'Segoe UI', sans-serif"  # Aptos first; Segoe UI only if Aptos is not installed on the machine
W, H = 1600, 1000
THEME = "LinePetrol.json"
DATASET = "Manufacturing Line Productivity"
SCOPE = "Soft drink bottling line, 38 batches, 29 August to 3 September 2024"


def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, int):
        s = f"{v}L"
    elif isinstance(v, float):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def color(hexv):
    return {"solid": {"color": lit(hexv)}}


def props(**kw):
    return [{"properties": dict(kw)}]


def col(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def mea(entity, prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def proj(field):
    kind = "Column" if "Column" in field else "Measure"
    e, p = field[kind]["Expression"]["SourceRef"]["Entity"], field[kind]["Property"]
    return {"field": field, "queryRef": f"{e}.{p}", "nativeQueryRef": p}


def bool_filter(entity, prop, value):
    return {"name": "f", "field": col(entity, prop), "type": "Categorical",
            "filter": {"Version": 2, "From": [{"Name": "d", "Entity": entity, "Type": 0}],
                       "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": prop}}],
                                                        "Values": [[lit(value)["expr"]]]}}}]}}


def resource(name):
    return {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": name}}}


def scope(entity, column, value):
    v = f"{value}L" if isinstance(value, int) else "'" + str(value).replace("'", "''") + "'"
    return {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0,
                                                 "Left": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": column}},
                                                 "Right": {"Literal": {"Value": v}}}}}]}


NO_CHROME = {"title": props(show=lit(False)), "background": props(show=lit(False)), "border": props(show=lit(False)),
             "dropShadow": props(show=lit(False)), "padding": props(top=lit(0.0), bottom=lit(0.0), left=lit(0.0), right=lit(0.0))}


class Page:
    def __init__(self, name, display):
        self.id, self.display, self.visuals, self.z, self.nf, self.accents = name, display, [], 0, 0, []

    def add(self, vtype, x, y, w, h, visual):
        self.z += 1000
        vid = f"{self.id[:12]}v{self.z // 1000:03d}"
        visual["visualType"] = vtype
        self.visuals.append({"$schema": VC_SCHEMA, "name": vid,
                             "position": {"x": x, "y": y, "z": self.z, "height": h, "width": w, "tabOrder": self.z},
                             "visual": visual})
        return self.visuals[-1]

    def shape(self, x, y, w, h, fill, radius=0.0):
        return self.add("shape", x, y, w, h, {
            "objects": {"shape": props(tileShape=lit("rectangle")),
                        "fill": [{"properties": {"fillColor": color(fill), "transparency": lit(0.0)}, "selector": {"id": "default"}}],
                        "outline": props(show=lit(False))},
            "visualContainerObjects": {"title": props(show=lit(False)), "background": props(show=lit(False)),
                                       "border": props(show=lit(False)), "dropShadow": props(show=lit(False))}})

    def text(self, x, y, w, h, paragraphs, card=None):
        """paragraphs: list of lists of (text, size, bold, colour). card: background colour for a boxed text."""
        paras = [{"textRuns": [{"value": t, "textStyle": {"fontSize": f"{s}pt", "fontWeight": "bold" if b else "normal",
                                                          "color": c, "fontFamily": FONT}} for t, s, b, c in runs]}
                 for runs in paragraphs]
        vco = {"background": props(show=lit(False)), "border": props(show=lit(False)), "dropShadow": props(show=lit(False)),
               "padding": props(top=lit(2.0), bottom=lit(2.0), left=lit(4.0), right=lit(4.0))}
        if card:
            vco["background"] = props(show=lit(True), color=color(card), transparency=lit(0.0))
            vco["border"] = props(show=lit(False))
            vco["dropShadow"] = props(show=lit(True), color=color(PETROL_DEEP), transparency=lit(88.0), position=lit("Outer"), preset=lit("Custom"), shadowBlur=lit(16.0), shadowDistance=lit(3.0), angle=lit(90.0))
            vco["padding"] = props(top=lit(10.0), bottom=lit(8.0), left=lit(22.0), right=lit(16.0))
        return self.add("textbox", x, y, w, h, {"objects": {"general": props(paragraphs=paras)}, "visualContainerObjects": vco})

    def insight(self, x, y, w, h, text, alert=False):
        self.accents.append((x, y, h, ORANGE if alert else PETROL_SOFT))
        return self.text(x, y, w, h, [[(text, 14, True, INK)]], card="#FFFFFF")

    def chart(self, vtype, x, y, w, h, title, subtitle, query, objects=None, filters=None, sort=None):
        vis = {"query": {"queryState": query},
               "objects": objects or {},
               "visualContainerObjects": {
                   "title": props(show=lit(True), text=lit(title), fontSize=lit(16.0), bold=lit(True), fontColor=color(INK),
                                  fontFamily=lit(FONT)),
                   "subTitle": props(show=lit(True), text=lit(subtitle), fontSize=lit(12.0), fontColor=color(SUB),
                                     fontFamily=lit(FONT))}}
        if sort:
            vis["query"]["sortDefinition"] = sort
        v = self.add(vtype, x, y, w, h, vis)
        if filters:
            for f in filters:
                self.nf += 1
                f["name"] = f"{self.id[:12]}f{self.nf:03d}"
            v["filterConfig"] = {"filters": filters}
        return v

    def image(self, x, y, w, h, name, title=None):
        vco = dict(NO_CHROME)
        if title:
            vco = {"title": props(show=lit(True), text=lit(title), fontSize=lit(16.0), bold=lit(True), fontColor=color(INK), fontFamily=lit(FONT)),
                   "background": props(show=lit(True), color=color("#FFFFFF"), transparency=lit(0.0))}
        return self.add("image", x, y, w, h, {
            "objects": {"general": props(imageUrl=resource(name)), "imageScaling": props(imageScalingType=lit("Fit"))},
            "visualContainerObjects": vco})

    def write(self):
        d = PAGES / self.id
        if d.exists():
            shutil.rmtree(d)
        (d / "visuals").mkdir(parents=True)
        bg = f"bg_{self.id}.png"
        page = {"$schema": PAGE_SCHEMA, "name": self.id, "displayName": self.display, "displayOption": "FitToPage",
                "height": H, "width": W,
                "objects": {"background": props(image={"image": {"name": lit(bg), "url": resource(bg), "scaling": lit("Fit")}},
                                                transparency=lit(0.0)),
                            "outspace": props(color=color(PAGE_BG))}}
        (d / "page.json").write_text(json.dumps(page, indent=2))
        for v in self.visuals:
            (d / "visuals" / v["name"]).mkdir()
            (d / "visuals" / v["name"] / "visual.json").write_text(json.dumps(v, indent=2))


def labels(size=12.0, colour=INK):
    return {"labels": props(show=lit(True), fontSize=lit(size), color=color(colour), bold=lit(True), fontFamily=lit(FONT))}


def header(pg, section, title, lede):
    """Wine banner naming the data set on every page, then the page headline and its story."""
    pg.text(40, 18, 1206, 46, [[(DATASET, 20, True, "#FFFFFF"), (f"      {SCOPE}      {section}", 12, False, "#CFE3E6")]])
    pg.text(1250, 14, 330, 54, [[("Prepared by ", 12, False, "#CFE3E6"), ("Charity Umoh", 12, True, "#FFFFFF")],
                                [("Business Analyst, Business Intelligence", 12, False, "#FFFFFF")]])
    pg.text(40, 86, 1520, 48, [[(title, 22, True, PETROL_DEEP)]])
    if lede:
        pg.text(40, 130, 1520, 64, [[(lede, 14, False, SUB)]])


def kpi_card(pg, x, y, w, h, measure, label, size=30.0, colour=None):
    pg.add("cardVisual", x, y, w, h, {
        "query": {"queryState": {"Data": {"projections": [proj(mea("Batches", measure))]}}},
        "objects": {
            "value": [{"properties": {"fontSize": lit(size), "bold": lit(True), "labelDisplayUnits": {"expr": {"Literal": {"Value": "1D"}}},
                                      "fontColor": color(colour or WINE), "fontFamily": lit(FONT)}, "selector": {"id": "default"}}],
            "label": [{"properties": {"fontSize": lit(13.0), "bold": lit(True), "fontColor": color(SUB), "textWrap": lit(True),
                                      "fontFamily": lit(FONT)}, "selector": {"id": "default"}},
                      {"properties": {"text": lit(label)}, "selector": {"metadata": f"Batches.{measure}"}}],
            "accentBar": [{"properties": {"show": lit(True), "color": color(ORANGE), "position": lit("Bottom"), "width": lit(4)},
                           "selector": {"id": "default"}}],
            "fillCustom": [{"properties": {"show": lit(True), "fillColor": color("#FFFFFF"), "transparency": lit(0.0)},
                            "selector": {"id": "default"}}],
            "shapeCustomRectangle": [{"properties": {"tileShape": lit("rectangleRoundedByPixel"), "rectangleRoundedCurve": lit(12)}}]},
        "visualContainerObjects": NO_CHROME})


B = "Batches"
EFF, DTM, SHARE, CUM = mea(B, "Line Efficiency"), mea(B, "Downtime Minutes"), mea(B, "Share of Downtime"), mea(B, "Cumulative Share")
DPB = mea(B, "Downtime per Batch")
desc = lambda field: {"field": field, "direction": "Descending"}  # noqa: E731
asc = lambda field: {"field": field, "direction": "Ascending"}  # noqa: E731


def bars(highlight_entity=None, highlight_col=None, highlight=None, axis_end=None, fmt_pct=False):
    objs = labels(12.0)
    objs["dataPoint"] = [{"properties": {"fill": color(PETROL_SOFT)}}]
    if highlight:
        objs["dataPoint"].append({"properties": {"fill": color(ORANGE)}, "selector": scope(highlight_entity, highlight_col, highlight)})
    objs["valueAxis"] = props(show=lit(False), start=lit(0.0), **({"end": lit(axis_end)} if axis_end else {}))
    objs["categoryAxis"] = props(fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT))
    return objs


def operator_error_filter():
    return bool_filter("Causes", "Operator Error", True)


# ================================================================ Page 1  Line performance
p1 = Page("lineperformance0001", "Line performance")
header(p1, "Line performance", "The line ran at 64% efficiency, and five causes made up 80% of lost time",
       "Across 38 batches, the line needed 2,470 minutes at minimum batch times but took 3,858. The 1,388 minutes of downtime came from "
       "11 causes. Operator error accounted for 56% of it, and machine adjustment alone for 24%.")
for i, (m, label, c) in enumerate([("Batch Count", "Batches produced", None), ("Line Efficiency", "Line efficiency", ORANGE),
                                   ("Downtime Minutes", "Downtime minutes", None), ("Operator Error Share", "Downtime from operator error", ORANGE)]):
    kpi_card(p1, 40 + i * 384, 196, 368, 104, m, label, colour=c)
combo = {"Category": {"projections": [dict(proj(col("Causes", "Cause")), active=True)]},
         "Y": {"projections": [proj(DTM)]}, "Y2": {"projections": [proj(CUM)]}}
combo_objs = {
    "dataPoint": [{"properties": {"fill": color(WINE)}, "selector": {"metadata": "Batches.Downtime Minutes"}},
                  {"properties": {"fill": color(ORANGE)}, "selector": {"metadata": "Batches.Cumulative Share"}}],
    "labels": [{"properties": {"show": lit(True), "fontSize": lit(12.0), "bold": lit(True), "color": color(INK), "fontFamily": lit(FONT)}}],
    "legend": props(show=lit(True), position=lit("Top"), fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT)),
    "categoryAxis": props(fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT)),
    "valueAxis": props(show=lit(False), secShow=lit(True), secStart=lit(0.0), secEnd=lit(1.0), secLabelColor=color(SUB), secFontSize=lit(12.0)),
    "lineStyles": props(strokeWidth=lit(3))}
p1.chart("lineClusteredColumnComboChart", 40, 316, 1000, 556, "Machine adjustment lost the most time, 332 minutes",
         "Downtime minutes by cause, largest first, with the running share of all downtime", combo, objects=combo_objs,
         sort={"sort": [desc(DTM)], "isDefaultSort": False})
p1.insight(40, 884, 1000, 94, "Machine adjustment, machine failure, inventory shortage, batch change and batch coding error made up 80% "
           "of downtime. Three of those five are operator error.", alert=True)
p1.chart("clusteredBarChart", 1056, 316, 504, 250, "Operator error caused more downtime than equipment",
         "Share of downtime minutes by cause group",
         {"Category": {"projections": [dict(proj(col("Causes", "Cause Group")), active=True)]}, "Y": {"projections": [proj(SHARE)]}},
         objects=bars("Causes", "Cause Group", "Operator error", axis_end=0.75), sort={"sort": [desc(SHARE)], "isDefaultSort": False})
p1.insight(1056, 576, 504, 96, "Operator error accounted for 776 minutes (56%). Machine failure, inventory shortage and other "
           "equipment and supply causes accounted for 612.")
p1.chart("clusteredColumnChart", 1056, 684, 504, 200, "Efficiency ranged from 62% to 75% by day",
         "Line efficiency by production day",
         {"Category": {"projections": [dict(proj(col("Dates", "Day")), active=True)]}, "Y": {"projections": [proj(EFF)]}},
         objects=bars(), sort={"sort": [asc(col("Dates", "Day"))], "isDefaultSort": False})
p1.insight(1056, 894, 504, 84, "2 September had the most downtime, 503 minutes across 11 batches. 3 September had a single batch.")

# ================================================================ Page 2  Operators and products
p2 = Page("operatorsproducts02", "Operators and products")
header(p2, "Operators and products", "Every operator lost time to machine adjustment; Mac lost the most to batch changes",
       "Charlie ran the line most efficiently at 67% and Mac least at 61%. Operator error by person points to specific training: "
       "Mac spent 130 minutes on batch changes, while Charlie, Dennis and Dee each lost 79 to 120 minutes to machine adjustment.")
p2.chart("clusteredBarChart", 40, 196, 500, 330, "Charlie was the most efficient operator, Mac the least",
         "Line efficiency by operator",
         {"Category": {"projections": [dict(proj(col("Operators", "Operator")), active=True)]}, "Y": {"projections": [proj(EFF)]}},
         objects=bars("Operators", "Operator", "Mac", axis_end=0.85), sort={"sort": [desc(EFF)], "isDefaultSort": False})
p2.insight(40, 536, 500, 96, "Charlie reached 67% over 11 batches. Mac reached 61% over 8, with the most downtime per batch at 42 minutes.")
matrix_objs = {
    "values": [{"properties": {"fontSize": lit(12.0), "fontColor": color(INK), "fontFamily": lit(FONT)}}],
    "columnHeaders": props(fontSize=lit(12.0), bold=lit(True), fontColor=color(INK), fontFamily=lit(FONT), wordWrap=lit(True), alignment=lit("Center")),
    "rowHeaders": props(fontSize=lit(12.0), fontColor=color(INK), fontFamily=lit(FONT)),
    "subTotals": props(rowSubtotals=lit(True), columnSubtotals=lit(True)),
    "total": [{"properties": {"fontSize": lit(12.0), "bold": lit(True), "fontFamily": lit(FONT)}}],
    "grid": props(rowPadding=lit(1))}
OPERATOR_COLOURS = {"Charlie": PETROL_DEEP, "Dee": "#3F8494", "Dennis": "#A9C6CC", "Mac": ORANGE}
stack_objs = {
    "dataPoint": [{"properties": {"fill": color(c)}, "selector": scope("Operators", "Operator", o)} for o, c in OPERATOR_COLOURS.items()],
    "labels": [{"properties": {"show": lit(True), "fontSize": lit(12.0), "bold": lit(True), "color": color("#FFFFFF"),
                               "fontFamily": lit(FONT)}},
               {"properties": {"color": color(INK)}, "selector": scope("Operators", "Operator", "Dennis")}],
    "legend": props(show=lit(True), position=lit("Top"), fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT)),
    "valueAxis": props(show=lit(False)),
    "categoryAxis": props(fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT), innerPadding=lit(18))}
p2.chart("barChart", 556, 196, 1004, 330, "Machine adjustment and batch changes were the largest operator errors",
         "Operator error minutes by cause, split by operator",
         {"Category": {"projections": [dict(proj(col("Causes", "Cause")), active=True)]},
          "Series": {"projections": [proj(col("Operators", "Operator"))]},
          "Y": {"projections": [proj(DTM)]}},
         objects=stack_objs, filters=[operator_error_filter()], sort={"sort": [desc(DTM)], "isDefaultSort": False})
p2.insight(556, 536, 1004, 96, "Mac accounted for 130 of the 160 minutes lost to batch changes. Machine adjustment cost Dennis 120 "
           "minutes, Charlie 118 and Dee 79. Every operator had batch coding errors.", alert=True)
p2.chart("clusteredBarChart", 40, 646, 740, 238, "Lemon lime and Diet Cola ran most efficiently",
         "Line efficiency by product",
         {"Category": {"projections": [dict(proj(col("Products", "Product Label")), active=True)]}, "Y": {"projections": [proj(EFF)]}},
         objects=bars("Products", "Product Label", "Orange 600 ml", axis_end=0.85), sort={"sort": [desc(EFF)], "isDefaultSort": False})
p2.insight(40, 894, 740, 84, "Lemon lime and Diet Cola both reached 68%. Orange reached 44%, but that is a single batch. Cola 600 ml was the most "
           "produced product with 15 batches.")
p2.chart("clusteredColumnChart", 796, 646, 764, 238, "Mac and Dennis lost the most time per batch",
         "Average downtime minutes per batch by operator",
         {"Category": {"projections": [dict(proj(col("Operators", "Operator")), active=True)]}, "Y": {"projections": [proj(DPB)]}},
         objects=bars("Operators", "Operator", "Mac"), sort={"sort": [desc(DPB)], "isDefaultSort": False})
p2.insight(796, 894, 764, 84, "Mac averaged 42 minutes of downtime per batch and Dennis 38, against 34 for Dee and 35 for Charlie.")

# ================================================================ Page 3  Findings and actions
p3 = Page("findingsactions003", "Findings and actions")
header(p3, "Findings and proposed actions", "Cut machine adjustment time and standardise batch changes", "")
pairs = [
    ("Machine adjustment cost 332 minutes, 24% of all downtime, and affected every operator.",
     "Review the adjustment steps with the line lead, write a standard setting sheet for each product, and track adjustment "
     "minutes per batch each week.", True),
    ("Mac lost 130 minutes to batch changes, more than the other three operators combined.",
     "Pair Mac with Dee or Charlie for batch changes and agree one changeover checklist for all operators.", True),
    ("Machine failure (254 minutes) and inventory shortage (225 minutes) were the largest causes outside operator control.",
     "Log each failure with the machine part involved, and agree a minimum stock level for the materials that ran short.", False),
    ("Batch coding errors happened for every operator, 145 minutes in total.",
     "Add a coding check before each batch starts and record who checked it.", False)]
p3.text(40, 142, 600, 36, [[("Finding", 18, True, ORANGE)]])
p3.text(660, 142, 900, 36, [[("Proposed action", 18, True, ORANGE)]])
y = 180
for f, a, al in pairs:
    p3.text(40, y, 600, 100, [[(f, 15, True, INK)]], card="#FFFFFF")
    p3.accents.append((40, y, 100, ORANGE if al else PETROL_SOFT))
    p3.text(660, y, 900, 100, [[(a, 15, True, INK)]], card="#FFFFFF")
    y += 106
p3.text(40, y + 10, 1520, 190, [[("How I built it", 22, True, ORANGE)],
                                [("I used Power Query to read the four sheets of the production workbook, turn the downtime cross tab into "
                                  "one row per batch and cause, fix the one end time stored as a date and time, and handle the batch that "
                                  "ran past midnight. I wrote DAX measures for line efficiency, downtime, operator error share and the "
                                  "running share of downtime. I rebuilt the same model in SQL and checked every figure in Python.",
                                  17, False, INK)]], card="#FFFFFF")
p3.text(40, y + 212, 1520, 150, [[("Reporting notes", 22, True, ORANGE)],
                                 [("Line efficiency is minimum batch time divided by actual batch time. Downtime equals actual minus minimum "
                                   "time on every batch. The data covers 38 batches over five production days, so small groups such as the "
                                   "single orange batch should be read with care.", 17, False, INK)]], card="#FFFFFF")

# ================================================================ Theme, report.json, pages.json
PAGES.mkdir(parents=True, exist_ok=True)
for old in PAGES.iterdir():
    if old.is_dir():
        shutil.rmtree(old)
ALL = (p1, p2, p3)
for pg in ALL:
    pg.write()
(PAGES / "pages.json").write_text(json.dumps({
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
    "pageOrder": [p.id for p in ALL], "activePageName": p1.id}, indent=2))
RES.mkdir(parents=True, exist_ok=True)
for f in RES.iterdir():
    f.unlink()
theme = {
    "name": THEME,
    "dataColors": [WINE, ORANGE, PETROL_SOFT, GREY_LIGHT, ROSE, GREY_DARK],
    "background": "#FFFFFF", "foreground": INK, "tableAccent": ORANGE,
    "textClasses": {"label": {"fontFace": FONT, "color": INK, "fontSize": 12},
                    "title": {"fontFace": FONT, "color": INK, "fontSize": 16},
                    "callout": {"fontFace": FONT, "color": WINE, "fontSize": 24}},
    "visualStyles": {"*": {"*": {
        "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
        "border": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "radius": 12, "width": 1}],
        "dropShadow": [{"show": True, "color": {"solid": {"color": PETROL_DEEP}}, "transparency": 88, "position": "Outer",
                        "preset": "Custom", "shadowBlur": 16, "shadowDistance": 3, "angle": 90}],
        "visualHeader": [{"show": False}],
        "padding": [{"top": 12, "bottom": 8, "left": 14, "right": 14}],
        "valueAxis": [{"gridlineColor": {"solid": {"color": "#ECECEE"}}, "labelColor": {"solid": {"color": INK}}}],
        "categoryAxis": [{"labelColor": {"solid": {"color": INK}}}]}}},
}
(RES / THEME).write_text(json.dumps(theme, indent=2))
from make_background import draw_background
for pg in ALL:
    draw_background(RES / f"bg_{pg.id}.png", pg.accents)
rep = json.loads((DEFN / "report.json").read_text())
rep["themeCollection"]["customTheme"] = {"name": THEME, "reportVersionAtImport": rep["themeCollection"]["baseTheme"]["reportVersionAtImport"],
                                         "type": "RegisteredResources"}
rep["resourcePackages"] = [p for p in rep["resourcePackages"] if p["name"] != "RegisteredResources"] + [{
    "name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": THEME, "path": THEME, "type": "CustomTheme"}]
             + [{"name": f"bg_{pg.id}.png", "path": f"bg_{pg.id}.png", "type": "Image"} for pg in ALL]}]
(DEFN / "report.json").write_text(json.dumps(rep, indent=2))
print("report written")
