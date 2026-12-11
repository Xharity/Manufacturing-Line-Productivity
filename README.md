# Manufacturing Line Productivity Analysis

## Project Overview

The objective of this project is to analyse a soft drink bottling line and find out where production time is being lost. I wanted to answer three things: how efficiently the line runs, which causes of downtime cost the most time, and how much of that downtime comes from operator error rather than equipment or supply problems.

The data covers 38 batches produced by 4 operators between 29 August and 3 September 2024, across 6 products and 12 possible causes of downtime.

![Dashboard](images/report_page1.png)

## Scope of the Project

### Data Collection

The dataset is one Excel workbook with four sheets: the batches produced (date, product, batch, operator, start and end time), the products (flavour, size and minimum batch time), the downtime causes (with a flag for operator error), and the minutes of downtime for each batch and cause.

### Tools and Technologies

Data Source: Excel workbook

ETL Tools: Power Query, SQL (DuckDB) and Python for data preparation

Data Modelling: Star schema with Batches and Downtime fact tables linked to Products, Operators, Causes and Dates

Visualization Tool: Power BI project (PBIP)

### Data Cleaning and Transformation

1. The downtime sheet was laid out as a cross tab, with one column for each cause. I unpivoted it into one row per batch and cause, and kept only the rows with downtime.
2. One end time was stored as a full date and time instead of a time, so I converted all start and end times to time values.
3. One batch ran past midnight. I added a Past Midnight flag and added 24 hours to its end time so the batch length calculates correctly.
4. Calculated the length of every batch in minutes and the downtime as actual time minus the product's minimum batch time.
5. Grouped the causes into Operator error and Equipment and supply, using the flag in the source.
6. Added a product label (flavour and size) and a day label for the charts.
7. Ran eight data quality checks before building the report. Six must pass: batches match the source, no duplicate batch IDs, every batch has a known product and operator, every downtime row has a known batch and cause, no batch is shorter than its minimum time, and actual time minus minimum time equals the recorded downtime on every batch.
8. Two things are flagged for the reader: one batch ran past midnight, and three batches had no downtime.

### Analysis Areas

How efficiently did the line run overall?

Which causes of downtime lost the most time, and how much of the total do the top causes explain?

How much downtime came from operator error compared with equipment and supply?

How did each operator perform, and which operator errors did each one have?

How did efficiency vary by product and by day?

### Key Metrics

Line efficiency: minimum batch time divided by actual batch time

Downtime minutes and downtime per batch

Share of downtime by cause and running share (Pareto)

Operator error share of downtime

### Power BI Features I Used

Power Query: one DataFolder parameter loads all four sheets, unpivots the downtime table and fixes the time values, so the report refreshes from any computer.

Data Modelling: star schema with Batches and Downtime as fact tables. Downtime links to Batches, so filtering by operator, product or day also filters the downtime causes.

DAX: 10 measures, including line efficiency, downtime minutes, downtime per batch, share of downtime, operator error share and a running share measure for the Pareto chart.

Report Design: three pages on a warm sand canvas with a petrol gradient header naming the data set, petrol and copper as the two core colours, KPI cards, a Pareto chart that combines columns with a running share line, and each visual in its own shadowed card with the insight written under it and a copper or petrol accent bar beside it.

![Data model](images/model_powerbi_view.png)

To open the report: open `powerbi/project/Manufacturing.pbip` in Power BI Desktop, set the DataFolder parameter to this repository's `data/raw/` folder, then click Refresh.

## Insights

1. The line ran at 64% efficiency. It needed 2,470 minutes at minimum batch times but took 3,858, so 1,388 minutes were lost to downtime.
2. Five causes made up 80% of lost time: machine adjustment (332 minutes, 24%), machine failure (254), inventory shortage (225), batch change (160) and batch coding error (145). Three of those five are operator error.
3. Operator error caused more downtime than equipment: 776 minutes (56%), against 612 minutes from equipment and supply causes.
4. Charlie was the most efficient operator at 67% over 11 batches, and Mac the least at 61% over 8 batches.
5. Mac lost 130 of the 160 minutes spent on batch changes. Machine adjustment cost Dennis 120 minutes, Charlie 118 and Dee 79. Every operator had batch coding errors.
6. Mac averaged 42 minutes of downtime per batch and Dennis 38, against 35 for Charlie and 34 for Dee.
7. Lemon lime and Diet Cola both reached 68% efficiency. Orange reached 44%, but that is a single batch. Cola 600 ml was the most produced product with 15 batches.
8. Daily efficiency ranged from 62% to 75%. 2 September had the most downtime, 503 minutes across 11 batches.

![Operators and products](images/report_page2.png)

## Recommendations

These are proposals for the production team to consider.

1. Cut machine adjustment time. Review the adjustment steps with the line lead, write a standard setting sheet for each product, and track adjustment minutes per batch each week.
2. Standardise batch changes. Pair Mac with Dee or Charlie for batch changes and agree one changeover checklist for all operators.
3. Reduce equipment and supply stoppages. Log each machine failure with the part involved, and agree a minimum stock level for the materials that ran short.
4. Stop batch coding errors. Add a coding check before each batch starts and record who checked it.

![Findings and actions](images/report_page3.png)

## How I Checked the Numbers

I built the same star schema in DuckDB and wrote SQL views for each analysis question, using CTEs and window functions for the cause ranking and running share. I then wrote a Python script that recalculates 39 figures from the raw workbook and compares each one with the SQL results and with the number shown in the report. All 39 matched.

To run it:

```bash
pip install duckdb pandas openpyxl
cd python
python build_database.py        # builds the database, runs the quality checks, exports data/model/*.csv
python validate_findings.py     # checks 39 figures and stops on any mismatch
python build_semantic_model.py  # Power BI semantic model
python build_report.py          # Power BI report pages
```

## Notes

Line efficiency is minimum batch time divided by actual batch time.

Downtime equals actual minus minimum time on every batch, and it matches the recorded downtime minutes exactly.

The data covers 38 batches over five production days, so small groups such as the single orange batch should be read with care.

[Connect with me on LinkedIn](https://www.linkedin.com/in/umoh-charity-7065a5105/)
