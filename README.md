# Bengaluru Tech Layoffs Analytics

![Reported layoffs by year](assets/monthly-layoff-trend.svg)

A real-data analytics project covering **201 reported layoff events** at
**126 Bengaluru-headquartered tech companies** from March 2020 to July 2026.

## Headline findings

- **36,735** reported employees laid off across events with disclosed headcounts.
- **2022** was the peak year by disclosed headcount: **10,803**.
- **2023** had the most reported events: **78**.
- **Education** was the largest industry by reported layoffs: **9,669**.
- BYJU'S (**5,500**), Swiggy (**3,280**) and Ola (**2,980**) had the largest
  company totals.
- 46 of 201 events did not disclose a headcount, so 36,735 is a reported
  floor, not a complete total.

![Layoffs by industry](assets/layoffs-by-industry.svg)

![Top companies by reported layoffs](assets/top-companies.svg)

## Dashboard

- Open `dashboard/index.html` for the polished HTML dashboard.
- Build the two-page Power BI dashboard with:

```bash
pip install pbix-mcp
python powerbi/build_pbix.py
```

The PBIX contains an executive dashboard and a source-linked Event Explorer.
It is generated locally because the GitHub snapshot upload used for this
repository supports text files only.

## Data and method

Source: reported events from [Layoffs.fyi](https://layoffs.fyi/), using a
public snapshot mirrored in the MIT-licensed `mljar/mercury-examples`
repository. The included file is
`data/bengaluru_layoffs_real.csv`.

Location means the company's headquarters city. It does not prove every
affected employee worked in Bengaluru. Employee totals include only disclosed
headcounts; undisclosed events remain in event and company counts. Each event
keeps its reported source URL for verification.

## Pipeline

```bash
python -m src.pipeline \
  --input data/bengaluru_layoffs_real.csv \
  --output-dir outputs
```

The pipeline standardises Bengaluru/Bangalore, industry labels and dates;
removes invalid or duplicate records; and creates cleaned data, monthly,
industry and company summaries, KPI JSON and charts. MySQL schema and analysis
queries are in `sql/`.

## Tests

```bash
PYTHONPATH=. pytest -q
```
