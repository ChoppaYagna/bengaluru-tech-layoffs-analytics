# Power BI dashboard

Build the real-data dashboard:

```bash
pip install pbix-mcp
python powerbi/build_pbix.py
```

Output: `powerbi/bengaluru-tech-layoffs-dashboard.pbix`

Pages:

1. **Executive Dashboard** — KPI cards, layoffs by year and industry, top
   companies, insights, and industry/year/stage slicers.
2. **Event Explorer** — all 201 reported events with company, industry, date,
   disclosed headcount, percentage, stage and source URL.

The model uses human-readable fields such as `Company`, `Industry`,
`Layoff Date`, `Employees Laid Off` and `Source URL`. Measures are documented
in `measures.dax`.

Important: location is company headquarters city, and employee totals include
only disclosed headcounts.
