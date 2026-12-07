"""Build the polished Bengaluru layoffs Power BI (.pbix) dashboard.

Data: reported Layoffs.fyi events for companies headquartered in Bengaluru.
Employee totals include only the 155 events with a disclosed headcount; the
other 46 events remain in the model for event/company analysis.

Install the builder once with: pip install pbix-mcp
Then run: python powerbi/build_pbix.py
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

from pbix_mcp.builder import PBIXBuilder

from dashboard_style import (
    AMBER,
    CORAL,
    CYAN,
    GREEN,
    MUTED,
    NAVY,
    PINK,
    TEAL,
    VIOLET,
    chart,
    kpi,
    slicer,
    style_report,
    table,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "outputs" / "cleaned_layoffs.csv"
OUTPUT = ROOT / "powerbi" / "bengaluru-tech-layoffs-dashboard.pbix"

FACT_TABLE = "Layoff Events"
TOP_TABLE = "Top Companies"

FACT_COLUMNS = [
    {"name": "Company", "data_type": "String"},
    {"name": "Industry", "data_type": "String"},
    {"name": "Headquarters City", "data_type": "String"},
    {"name": "Layoff Date", "data_type": "DateTime"},
    {"name": "Year", "data_type": "Int64"},
    {"name": "Layoff Month", "data_type": "DateTime"},
    {"name": "Employees Laid Off", "data_type": "Int64"},
    {"name": "Percentage Laid Off", "data_type": "Double"},
    {"name": "Stage", "data_type": "String"},
    {"name": "Funds Raised ($M)", "data_type": "Double"},
    {"name": "AI Related", "data_type": "String"},
    {"name": "Headcount Reported", "data_type": "Boolean"},
    {"name": "Source Name", "data_type": "String"},
    {"name": "Source URL", "data_type": "String"},
]

TOP_COLUMNS = [
    {"name": "Company", "data_type": "String"},
    {"name": "Industry", "data_type": "String"},
    {"name": "Events", "data_type": "Int64"},
    {"name": "Reported Layoffs", "data_type": "Int64"},
    {"name": "Latest Layoff", "data_type": "DateTime"},
]


def _number(value: str, cast):
    return cast(float(value)) if value not in ("", None) else None


def load_fact_rows() -> list[dict]:
    with DATA.open(newline="", encoding="utf-8") as handle:
        source = list(csv.DictReader(handle))
    rows = []
    for row in source:
        rows.append({
            "Company": row["company"],
            "Industry": row["industry"],
            "Headquarters City": row["headquarters_city"],
            "Layoff Date": row["layoff_date"],
            "Year": int(row["layoff_date"][:4]),
            "Layoff Month": row["layoff_month"],
            "Employees Laid Off": _number(row["employees_laid_off"], int),
            "Percentage Laid Off": _number(row["percentage_laid_off"], float),
            "Stage": row["stage"] or "Unknown",
            "Funds Raised ($M)": _number(row["funds_raised_millions"], float),
            "AI Related": row["ai_related"] or "Not stated",
            "Headcount Reported": row["headcount_reported"].lower() == "true",
            "Source Name": row["source_name"],
            "Source URL": row["source_url"],
        })
    return rows


def top_company_rows(rows: list[dict], limit: int = 10) -> list[dict]:
    grouped: dict[str, dict] = {}
    industries: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        company = row["Company"]
        industries[company].add(row["Industry"])
        item = grouped.setdefault(company, {
            "Company": company,
            "Industry": row["Industry"],
            "Events": 0,
            "Reported Layoffs": 0,
            "Latest Layoff": row["Layoff Date"],
        })
        item["Events"] += 1
        item["Reported Layoffs"] += row["Employees Laid Off"] or 0
        item["Latest Layoff"] = max(item["Latest Layoff"], row["Layoff Date"])
    for company, item in grouped.items():
        if len(industries[company]) == 1:
            item["Industry"] = next(iter(industries[company]))
    return sorted(
        grouped.values(), key=lambda item: item["Reported Layoffs"], reverse=True
    )[:limit]


def main() -> None:
    rows = load_fact_rows()
    builder = PBIXBuilder("Bengaluru Tech Layoffs Analytics")
    builder.add_table(FACT_TABLE, FACT_COLUMNS, rows)
    builder.add_table(TOP_TABLE, TOP_COLUMNS, top_company_rows(rows))

    measures = [
        ("Reported Layoffs", f"SUM('{FACT_TABLE}'[Employees Laid Off])", "#,0"),
        ("Layoff Events", f"COUNTROWS('{FACT_TABLE}')", "#,0"),
        ("Companies", f"DISTINCTCOUNT('{FACT_TABLE}'[Company])", "#,0"),
        ("Industries", f"DISTINCTCOUNT('{FACT_TABLE}'[Industry])", "#,0"),
        (
            "Events With Headcount",
            f"COUNTROWS(FILTER('{FACT_TABLE}', '{FACT_TABLE}'[Headcount Reported] = TRUE))",
            "#,0",
        ),
        (
            "Headcount Coverage",
            "DIVIDE([Events With Headcount], [Layoff Events])",
            "0.0%",
        ),
        (
            "Avg Reported Event",
            f"AVERAGE('{FACT_TABLE}'[Employees Laid Off])",
            "#,0",
        ),
        (
            "Largest Reported Event",
            f"MAX('{FACT_TABLE}'[Employees Laid Off])",
            "#,0",
        ),
    ]
    for name, expression, fmt in measures:
        builder.add_measure(FACT_TABLE, name, expression, format_string=fmt)
    builder.add_measure(
        TOP_TABLE, "Top Company Layoffs",
        f"SUM('{TOP_TABLE}'[Reported Layoffs])", format_string="#,0",
    )

    def col(name: str) -> dict:
        return {"table": FACT_TABLE, "column": name}

    builder.add_page(
        "Executive Dashboard",
        visuals=[
            {"type": "card", "name": "Reported Layoffs KPI", "config": {"measure": "Reported Layoffs"}, "x": 24, "y": 92, "width": 218, "height": 96},
            {"type": "card", "name": "Layoff Events KPI", "config": {"measure": "Layoff Events"}, "x": 258, "y": 92, "width": 218, "height": 96},
            {"type": "card", "name": "Companies KPI", "config": {"measure": "Companies"}, "x": 492, "y": 92, "width": 218, "height": 96},
            {"type": "card", "name": "Headcount Coverage KPI", "config": {"measure": "Headcount Coverage"}, "x": 726, "y": 92, "width": 218, "height": 96},
            {"type": "clusteredColumnChart", "name": "Layoffs by Year", "config": {"category": col("Year"), "measure": "Reported Layoffs"}, "x": 24, "y": 204, "width": 452, "height": 252},
            {"type": "clusteredBarChart", "name": "Layoffs by Industry", "config": {"category": col("Industry"), "measure": "Reported Layoffs"}, "x": 492, "y": 204, "width": 452, "height": 252},
            {"type": "clusteredBarChart", "name": "Top Companies", "config": {"category": {"table": TOP_TABLE, "column": "Company"}, "measure": "Top Company Layoffs"}, "x": 24, "y": 472, "width": 452, "height": 224},
            {"type": "slicer", "name": "Industry Slicer", "config": {"column": col("Industry")}, "x": 960, "y": 92, "width": 296, "height": 238},
            {"type": "slicer", "name": "Year Slicer", "config": {"column": col("Year")}, "x": 960, "y": 346, "width": 296, "height": 164},
            {"type": "slicer", "name": "Stage Slicer", "config": {"column": col("Stage")}, "x": 960, "y": 526, "width": 296, "height": 170},
        ],
    )
    builder.add_page(
        "Event Explorer",
        visuals=[
            {"type": "slicer", "name": "Explorer Industry", "config": {"column": col("Industry")}, "x": 24, "y": 92, "width": 250, "height": 250},
            {"type": "slicer", "name": "Explorer Year", "config": {"column": col("Year")}, "x": 24, "y": 358, "width": 250, "height": 170},
            {"type": "slicer", "name": "Explorer Stage", "config": {"column": col("Stage")}, "x": 24, "y": 544, "width": 250, "height": 152},
            {"type": "tableEx", "name": "Source Linked Events", "config": {"columns": [
                col("Company"), col("Industry"), col("Layoff Date"),
                col("Employees Laid Off"), col("Percentage Laid Off"),
                col("Stage"), col("Source URL"),
            ]}, "x": 290, "y": 92, "width": 966, "height": 604},
        ],
    )
    print(builder.save(str(OUTPUT)))

    page_formats = [
        [
            kpi(CORAL), kpi(TEAL), kpi(VIOLET), kpi(AMBER),
            chart(
                "Reported layoffs by year",
                "Disclosed headcounts only • 2026 is a partial year in this snapshot",
                [TEAL, CYAN, VIOLET, CORAL, AMBER, PINK, GREEN],
                display_units="thousands",
            ),
            chart(
                "Where the reported impact concentrated",
                "Reported employees laid off by industry",
                [CORAL, TEAL, VIOLET, AMBER, CYAN, PINK, GREEN],
                display_units="thousands",
            ),
            chart(
                "Top 10 companies by reported layoffs",
                "All reported events in the snapshot, grouped by company",
                [VIOLET, CORAL, TEAL, AMBER, CYAN, PINK],
                display_units="thousands",
            ),
            slicer("Industry", CORAL),
            slicer("Year", TEAL),
            slicer("Company stage", VIOLET),
        ],
        [
            slicer("Industry", CORAL),
            slicer("Year", TEAL),
            slicer("Company stage", VIOLET),
            table(
                "Source-linked layoff events",
                "201 reported events • blank employee counts were not disclosed in the source",
                TEAL,
            ),
        ],
    ]
    textboxes = [
        {
            "page": 0, "x": 24, "y": 14, "width": 1232, "height": 62,
            "background": NAVY, "border": NAVY, "padding": 12,
            "lines": [
                {"text": "BENGALURU TECH LAYOFFS  •  REAL REPORTED DATA", "size": 21, "color": "#FFFFFF", "bold": True},
                {"text": "201 events  •  126 Bengaluru-headquartered companies  •  Mar 2020–Jul 2026  •  Source: Layoffs.fyi reported events", "size": 10.5, "color": "#C7D7EA"},
            ],
        },
        {
            "page": 0, "x": 492, "y": 472, "width": 452, "height": 224,
            "background": "#FFF7ED", "border": "#FDBA74", "padding": 16,
            "lines": [
                {"text": "WHAT THE DATA SAYS", "size": 13, "color": CORAL, "bold": True},
                {"text": "• Education accounts for 9,669 reported layoffs — the largest industry total.", "size": 11.5, "color": "#172B45"},
                {"text": "• 2022 was the peak year by disclosed headcount (10,803), while 2023 had the most events (78).", "size": 11.5, "color": "#172B45"},
                {"text": "• BYJU'S, Swiggy and Ola together represent 11,760 reported layoffs.", "size": 11.5, "color": "#172B45"},
                {"text": "• 46 of 201 events did not disclose a headcount, so 36,735 is a reported floor — not a complete total.", "size": 11.5, "color": "#172B45", "bold": True},
            ],
        },
        {
            "page": 1, "x": 24, "y": 14, "width": 1232, "height": 62,
            "background": NAVY, "border": NAVY, "padding": 12,
            "lines": [
                {"text": "EVENT EXPLORER  •  TRACE EVERY RECORD TO ITS SOURCE", "size": 20, "color": "#FFFFFF", "bold": True},
                {"text": "Filter by industry, year or stage. Employee totals are reported headcounts, not estimates for undisclosed rounds.", "size": 10.5, "color": "#C7D7EA"},
            ],
        },
    ]
    style_report(OUTPUT, "bengaluru-real-dashboard", page_formats, textboxes)
    print(f"Styled dashboard: {OUTPUT} ({OUTPUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
