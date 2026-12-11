"""
Write the Power BI semantic model (TMDL) for the Manufacturing Line Productivity PBIP project.
Power Query reads the four sheets of the source workbook, turns the downtime cross tab into one row per batch and cause,
and builds the batch, product, operator, cause and date tables. DAX measures carry every figure on the report.
"""
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SM = ROOT / "powerbi" / "project" / "Manufacturing.SemanticModel"
DEF = SM / "definition"
(DEF / "tables").mkdir(parents=True, exist_ok=True)
DATA_FOLDER = r"C:\Users\BUSINESS-ANALSYT\Downloads\CY DATA\Manufacturing downtime\Project\data\raw" + "\\"
_rng = __import__("random").Random(2024)
u = lambda: str(uuid.UUID(int=_rng.getrandbits(128), version=4))  # noqa: E731

exec(open(Path(__file__).with_name("tmdl_helpers.py")).read())

BOOK = 'Excel.Workbook(File.Contents(DataFolder & "Manufacturing_Line_Productivity.xlsx"), null, true)'

BATCH_M = f"""
let
    Source = {BOOK},
    Sheet = Source{{[Item = "Line productivity", Kind = "Sheet"]}}[Data],
    Headers = Table.PromoteHeaders(Sheet, [PromoteAllScalars = true]),
    Times = Table.TransformColumns(Headers, {{{{"Start Time", each Time.From(_), type time}}, {{"End Time", each Time.From(_), type time}}}}),
    Typed = Table.TransformColumnTypes(Times, {{{{"Date", type date}}, {{"Product", type text}}, {{"Batch", Int64.Type}}, {{"Operator", type text}}}}),
    Trimmed = Table.TransformColumns(Typed, {{{{"Product", Text.Trim, type text}}, {{"Operator", Text.Trim, type text}}}}),
    Products = Table.PromoteHeaders(Source{{[Item = "Products", Kind = "Sheet"]}}[Data], [PromoteAllScalars = true]),
    Joined = Table.NestedJoin(Trimmed, {{"Product"}}, Products, {{"Product"}}, "P", JoinKind.LeftOuter),
    MinTime = Table.ExpandTableColumn(Joined, "P", {{"Min batch time"}}, {{"Min Minutes"}}),
    PastMidnight = Table.AddColumn(MinTime, "Past Midnight", each [End Time] < [Start Time], type logical),
    BatchMinutes = Table.AddColumn(PastMidnight, "Batch Minutes",
        each Duration.TotalMinutes([End Time] - [Start Time]) + (if [Past Midnight] then 1440 else 0), Int64.Type),
    Downtime = Table.AddColumn(BatchMinutes, "Batch Downtime", each [Batch Minutes] - [Min Minutes], Int64.Type),
    Result = Table.TransformColumnTypes(Downtime, {{{{"Min Minutes", Int64.Type}}}})
in
    Result
"""

DOWNTIME_M = f"""
let
    Source = {BOOK},
    Sheet = Source{{[Item = "Line downtime", Kind = "Sheet"]}}[Data],
    SkipTitle = Table.Skip(Sheet, 1),
    Headers = Table.PromoteHeaders(SkipTitle, [PromoteAllScalars = true]),
    Unpivoted = Table.UnpivotOtherColumns(Headers, {{"Batch"}}, "Factor", "Minutes"),
    Typed = Table.TransformColumnTypes(Unpivoted, {{{{"Batch", Int64.Type}}, {{"Factor", Int64.Type}}, {{"Minutes", Int64.Type}}}}),
    WithTime = Table.SelectRows(Typed, each [Minutes] <> null and [Minutes] > 0)
in
    WithTime
"""

PRODUCT_M = f"""
let
    Source = {BOOK},
    Headers = Table.PromoteHeaders(Source{{[Item = "Products", Kind = "Sheet"]}}[Data], [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {{{{"Product", type text}}, {{"Flavor", type text}}, {{"Size", type text}}, {{"Min batch time", Int64.Type}}}}),
    Renamed = Table.RenameColumns(Typed, {{{{"Flavor", "Flavour"}}, {{"Min batch time", "Minimum Batch Minutes"}}}}),
    Label = Table.AddColumn(Renamed, "Product Label", each [Flavour] & " " & [Size], type text)
in
    Label
"""

FACTOR_M = f"""
let
    Source = {BOOK},
    Headers = Table.PromoteHeaders(Source{{[Item = "Downtime factors", Kind = "Sheet"]}}[Data], [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {{{{"Factor", Int64.Type}}, {{"Description", type text}}, {{"Operator Error", type text}}}}),
    Flag = Table.TransformColumns(Typed, {{{{"Operator Error", each Text.Trim(_) = "Yes", type logical}}}}),
    Renamed = Table.RenameColumns(Flag, {{{{"Description", "Cause"}}}}),
    Group = Table.AddColumn(Renamed, "Cause Group", each if [Operator Error] then "Operator error" else "Equipment and supply", type text)
in
    Group
"""

OPERATOR_M = """
let
    Source = Table.Distinct(Table.SelectColumns(Batches, {"Operator"}))
in
    Source
"""

DATE_M = """
let
    Source = Table.Distinct(Table.SelectColumns(Batches, {"Date"})),
    Label = Table.AddColumn(Source, "Day", each Date.ToText([Date], "ddd d MMM"), type text)
in
    Label
"""

B = "Batches"
M = []
M.append(measure("Batch Count", "COUNTROWS ( Batches )", "#,0", "Line"))
M.append(measure("Total Minutes", "SUM ( Batches[Batch Minutes] )", "#,0", "Line"))
M.append(measure("Minimum Minutes", "SUM ( Batches[Min Minutes] )", "#,0", "Line"))
M.append(measure("Line Efficiency", "DIVIDE ( [Minimum Minutes], [Total Minutes] )", "0%", "Line"))
M.append(measure("Downtime Minutes", "SUM ( Downtime[Minutes] )", "#,0", "Downtime"))
M.append(measure("Downtime per Batch", "DIVIDE ( [Downtime Minutes], [Batch Count] )", "0", "Downtime"))
M.append(measure("Share of Downtime", "DIVIDE ( [Downtime Minutes], CALCULATE ( [Downtime Minutes], REMOVEFILTERS ( Causes ) ) )", "0%", "Downtime"))
M.append(measure("Operator Error Minutes", "CALCULATE ( [Downtime Minutes], Causes[Operator Error] = TRUE () )", "#,0", "Downtime"))
M.append(measure("Operator Error Share",
                 "DIVIDE ( [Operator Error Minutes], CALCULATE ( [Downtime Minutes], REMOVEFILTERS ( Causes ) ) )", "0%", "Downtime"))
M.append(measure("Cumulative Share", """
VAR ThisCause = [Downtime Minutes]
VAR AllDowntime = CALCULATE ( [Downtime Minutes], REMOVEFILTERS ( Causes ) )
VAR RunningTotal =
    SUMX (
        FILTER ( ALL ( Causes[Cause] ), CALCULATE ( [Downtime Minutes] ) >= ThisCause ),
        CALCULATE ( [Downtime Minutes] )
    )
RETURN IF ( NOT ISBLANK ( ThisCause ), DIVIDE ( RunningTotal, AllDowntime ) )""", "0%", "Downtime"))

table(B, [col("Date", "dateTime", "Long Date", hidden=True), col("Product", "string", hidden=True), col("Batch", "int64", "0"),
          col("Operator", "string", hidden=True), col("Start Time", "dateTime", "Long Time"), col("End Time", "dateTime", "Long Time"),
          col("Min Minutes", "int64", "0", summarize="sum"), col("Past Midnight", "boolean"),
          col("Batch Minutes", "int64", "0", summarize="sum"), col("Batch Downtime", "int64", "0", summarize="sum", hidden=True)],
      BATCH_M, M)
table("Downtime", [col("Batch", "int64", "0", hidden=True), col("Factor", "int64", "0", hidden=True),
                   col("Minutes", "int64", "0", summarize="sum", hidden=True)], DOWNTIME_M)
table("Products", [col("Product", "string"), col("Flavour", "string"), col("Size", "string"),
                   col("Minimum Batch Minutes", "int64", "0"), col("Product Label", "string")], PRODUCT_M)
table("Causes", [col("Factor", "int64", "0", hidden=True), col("Cause", "string"), col("Operator Error", "boolean"),
                 col("Cause Group", "string")], FACTOR_M)
table("Operators", [col("Operator", "string")], OPERATOR_M)
table("Dates", [col("Date", "dateTime", "Long Date"), col("Day", "string", sort_by="Date")], DATE_M)

rels = [("Batches", "Product", "Products", "Product"), ("Batches", "Operator", "Operators", "Operator"),
        ("Batches", "Date", "Dates", "Date"), ("Downtime", "Batch", "Batches", "Batch"), ("Downtime", "Factor", "Causes", "Factor")]
q = lambda t: f"'{t}'" if " " in t else t  # noqa: E731
(DEF / "relationships.tmdl").write_text("\n".join(
    f"relationship {u()}\n\tfromColumn: {q(a)}.{q(b)}\n\ttoColumn: {q(c)}.{q(d)}\n" for a, b, c, d in rels))
(DEF / "expressions.tmdl").write_text(
    f'expression DataFolder = "{DATA_FOLDER}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n'
    f"\tlineageTag: {u()}\n\n\tannotation PBI_ResultType = Text\n")
tables = ["Batches", "Downtime", "Products", "Causes", "Operators", "Dates"]
(DEF / "model.tmdl").write_text(
    "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n"
    "\tdiscourageImplicitMeasures\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
    '\tannotation __PBI_TimeIntelligenceEnabled = 0\n\n\tannotation PBI_QueryOrder = ["DataFolder","Batches","Downtime","Products","Causes","Operators","Dates"]\n\n'
    + "".join(f"ref table {q(t)}\n" for t in tables))
(DEF / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1600\n")
(SM / "definition.pbism").write_text('{\n  "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",\n  "version": "4.2",\n  "settings": {}\n}\n')
(SM / ".platform").write_text('{\n  "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",\n'
                              '  "metadata": {\n    "type": "SemanticModel",\n    "displayName": "Manufacturing"\n  },\n'
                              f'  "config": {{\n    "version": "2.0",\n    "logicalId": "{u()}"\n  }}\n}}\n')
print("semantic model written")
