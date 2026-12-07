"""Clean Bengaluru tech layoff data and build dashboard-ready outputs.

The default CSV contains reported Layoffs.fyi events for companies whose
headquarters location is Bengaluru. Employee totals include only events where
a headcount was reported; events without a disclosed headcount are retained
for event counts and clearly separated in the KPI summary.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

INDUSTRY_MAP = {
    "saas": "SaaS",
    "fintech": "FinTech",
    "edtech": "EdTech",
    "e-commerce": "E-commerce",
    "ecommerce": "E-commerce",
    "healthtech": "HealthTech",
    "logistics": "Logistics",
    "ai": "AI",
    "crypto": "Crypto",
    "real estate": "Real Estate",
}

REQUIRED_COLUMNS = {
    "company",
    "industry",
    "headquarters_city",
    "layoff_date",
    "employees_laid_off",
    "percentage_laid_off",
    "source_name",
    "source_url",
}


def _clean_percentage(value):
    if pd.isna(value):
        return pd.NA
    text = str(value).strip().replace("%", "")
    return pd.to_numeric(text, errors="coerce")


def clean_data(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Standardise, validate and filter layoff records to Bengaluru."""
    missing = REQUIRED_COLUMNS.difference(raw.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    df = raw.copy()
    report = {"rows_received": int(len(df))}

    for column in ["company", "industry", "headquarters_city", "source_name", "source_url"]:
        df[column] = df[column].astype("string").str.strip()

    df["headquarters_city"] = df["headquarters_city"].replace(
        {"Bangalore": "Bengaluru", "bangalore": "Bengaluru", "bengaluru": "Bengaluru"}
    )
    df["industry"] = (
        df["industry"]
        .str.lower()
        .map(INDUSTRY_MAP)
        .fillna(df["industry"].str.title())
    )

    # Accept ISO dates and DD/MM/YYYY dates found in manually collected data.
    iso_dates = pd.to_datetime(df["layoff_date"], format="%Y-%m-%d", errors="coerce")
    slash_dates = pd.to_datetime(df["layoff_date"], format="%d/%m/%Y", errors="coerce")
    df["layoff_date"] = iso_dates.fillna(slash_dates)

    df["employees_laid_off"] = pd.to_numeric(
        df["employees_laid_off"].astype("string").str.replace(",", "", regex=False),
        errors="coerce",
    )
    df["percentage_laid_off"] = df["percentage_laid_off"].map(_clean_percentage)

    before = len(df)
    df = df[df["headquarters_city"].eq("Bengaluru")]
    report["rows_outside_bengaluru_removed"] = int(before - len(df))

    before = len(df)
    df = df.dropna(subset=["company", "layoff_date"])
    df = df[df["employees_laid_off"].isna() | (df["employees_laid_off"] > 0)]
    report["invalid_rows_removed"] = int(before - len(df))

    before = len(df)
    df = df.drop_duplicates(
        subset=["company", "layoff_date", "employees_laid_off", "source_url"]
    )
    report["duplicate_rows_removed"] = int(before - len(df))

    df["employees_laid_off"] = df["employees_laid_off"].astype("Int64")
    df["headcount_reported"] = df["employees_laid_off"].notna()
    df["layoff_month"] = df["layoff_date"].dt.to_period("M").dt.to_timestamp()
    df = df.sort_values(["layoff_date", "company"]).reset_index(drop=True)
    report["rows_after_cleaning"] = int(len(df))
    return df, report


def build_summaries(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    monthly = (
        df.groupby("layoff_month", as_index=False)
        .agg(
            layoff_events=("company", "count"),
            companies=("company", "nunique"),
            employees_laid_off=("employees_laid_off", "sum"),
        )
        .sort_values("layoff_month")
    )
    monthly["employees_laid_off"] = monthly["employees_laid_off"].astype(int)
    monthly["rolling_3_month_employees"] = (
        monthly["employees_laid_off"].rolling(3, min_periods=1).mean().round(1)
    )

    industry = (
        df.groupby("industry", as_index=False)
        .agg(
            layoff_events=("company", "count"),
            companies=("company", "nunique"),
            employees_laid_off=("employees_laid_off", "sum"),
            average_percentage_laid_off=("percentage_laid_off", "mean"),
        )
        .sort_values("employees_laid_off", ascending=False)
    )
    industry["employees_laid_off"] = industry["employees_laid_off"].astype(int)
    industry["share_of_employees_pct"] = (
        industry["employees_laid_off"] / industry["employees_laid_off"].sum() * 100
    ).round(1)
    industry["average_percentage_laid_off"] = pd.to_numeric(
        industry["average_percentage_laid_off"], errors="coerce"
    ).round(1)

    company = (
        df.groupby(["company", "industry"], as_index=False)
        .agg(
            layoff_events=("layoff_date", "count"),
            employees_laid_off=("employees_laid_off", "sum"),
            latest_layoff_date=("layoff_date", "max"),
        )
        .sort_values("employees_laid_off", ascending=False)
    )
    company["employees_laid_off"] = company["employees_laid_off"].astype(int)
    return {"monthly": monthly, "industry": industry, "company": company}


def build_kpis(df: pd.DataFrame, report: dict) -> dict:
    return {
        **report,
        "companies": int(df["company"].nunique()),
        "industries": int(df["industry"].nunique()),
        "layoff_events": int(len(df)),
        "events_with_reported_headcount": int(df["employees_laid_off"].notna().sum()),
        "events_without_reported_headcount": int(df["employees_laid_off"].isna().sum()),
        "total_employees_laid_off": int(df["employees_laid_off"].sum()),
        "average_employees_per_reported_event": round(
            float(df["employees_laid_off"].mean()), 1
        ),
        "largest_single_event": int(df["employees_laid_off"].max()),
        "date_from": df["layoff_date"].min().date().isoformat(),
        "date_to": df["layoff_date"].max().date().isoformat(),
    }


def write_outputs(df: pd.DataFrame, report: dict, output_dir: Path) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    summaries = build_summaries(df)
    kpis = build_kpis(df, report)

    cleaned = df.copy()
    cleaned["layoff_date"] = cleaned["layoff_date"].dt.date
    cleaned["layoff_month"] = cleaned["layoff_month"].dt.date
    cleaned.to_csv(output_dir / "cleaned_layoffs.csv", index=False)

    for name, frame in summaries.items():
        export = frame.copy()
        for column in export.select_dtypes(include=["datetime64[ns]"]).columns:
            export[column] = export[column].dt.date
        export.to_csv(output_dir / f"{name}_summary.csv", index=False)

    (output_dir / "kpi_summary.json").write_text(
        json.dumps(kpis, indent=2) + "\n", encoding="utf-8"
    )
    _write_charts(summaries, output_dir)
    return kpis


def _write_charts(summaries: dict[str, pd.DataFrame], output_dir: Path) -> None:
    monthly = summaries["monthly"]
    plt.figure(figsize=(11, 5))
    plt.bar(monthly["layoff_month"], monthly["employees_laid_off"], width=22, label="Employees")
    plt.plot(
        monthly["layoff_month"],
        monthly["rolling_3_month_employees"],
        color="#dc2626",
        marker="o",
        label="3-month rolling average",
    )
    plt.title("Monthly reported layoffs at Bengaluru-HQ tech companies")
    plt.ylabel("Employees laid off")
    plt.xticks(rotation=45, ha="right")
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "monthly_layoff_trend.png", dpi=160)
    plt.close()

    industry = summaries["industry"].sort_values("employees_laid_off")
    plt.figure(figsize=(9, 5))
    plt.barh(industry["industry"], industry["employees_laid_off"], color="#2563eb")
    plt.title("Reported layoffs by industry")
    plt.xlabel("Employees laid off")
    plt.tight_layout()
    plt.savefig(output_dir / "layoffs_by_industry.png", dpi=160)
    plt.close()

    company = summaries["company"].head(10).sort_values("employees_laid_off")
    plt.figure(figsize=(9, 6))
    plt.barh(company["company"], company["employees_laid_off"], color="#059669")
    plt.title("Top companies by reported employees laid off")
    plt.xlabel("Employees laid off")
    plt.tight_layout()
    plt.savefig(output_dir / "top_companies.png", dpi=160)
    plt.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="data/bengaluru_layoffs_real.csv")
    parser.add_argument("--output-dir", default="outputs")
    args = parser.parse_args()

    raw = pd.read_csv(args.input)
    cleaned, report = clean_data(raw)
    kpis = write_outputs(cleaned, report, Path(args.output_dir))
    print(json.dumps(kpis, indent=2))


if __name__ == "__main__":
    main()
