import pandas as pd

from src.pipeline import build_kpis, build_summaries, clean_data


def sample_frame():
    return pd.DataFrame(
        [
            {
                "company": "AlphaCloud",
                "industry": "saas",
                "headquarters_city": "Bangalore",
                "layoff_date": "2025-01-15",
                "employees_laid_off": "120",
                "percentage_laid_off": "8%",
                "source_name": "Sample",
                "source_url": "https://example.com/1",
            },
            {
                "company": "AlphaCloud",
                "industry": "SaaS",
                "headquarters_city": "Bengaluru",
                "layoff_date": "2025-01-15",
                "employees_laid_off": 120,
                "percentage_laid_off": 8,
                "source_name": "Sample",
                "source_url": "https://example.com/1",
            },
            {
                "company": "BetaPay",
                "industry": "fintech",
                "headquarters_city": "Bengaluru",
                "layoff_date": "15/02/2025",
                "employees_laid_off": "250",
                "percentage_laid_off": "10%",
                "source_name": "Sample",
                "source_url": "https://example.com/2",
            },
            {
                "company": "OutsideCity",
                "industry": "SaaS",
                "headquarters_city": "Mumbai",
                "layoff_date": "2025-03-01",
                "employees_laid_off": 500,
                "percentage_laid_off": 20,
                "source_name": "Sample",
                "source_url": "https://example.com/3",
            },
        ]
    )


def test_cleaning_standardises_and_deduplicates():
    cleaned, report = clean_data(sample_frame())
    assert len(cleaned) == 2
    assert set(cleaned["headquarters_city"]) == {"Bengaluru"}
    assert set(cleaned["industry"]) == {"SaaS", "FinTech"}
    assert report["duplicate_rows_removed"] == 1
    assert report["rows_outside_bengaluru_removed"] == 1


def test_summaries_and_kpis():
    cleaned, report = clean_data(sample_frame())
    summaries = build_summaries(cleaned)
    kpis = build_kpis(cleaned, report)
    assert summaries["monthly"]["employees_laid_off"].sum() == 370
    assert kpis["total_employees_laid_off"] == 370
    assert kpis["companies"] == 2
