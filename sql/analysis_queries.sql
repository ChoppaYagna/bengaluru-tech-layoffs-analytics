USE bengaluru_layoffs;

-- KPI cards
SELECT
    COUNT(*) AS layoff_events,
    COUNT(DISTINCT company) AS companies,
    COUNT(DISTINCT industry) AS industries,
    SUM(employees_laid_off) AS total_employees_laid_off,
    ROUND(AVG(employees_laid_off), 1) AS average_employees_per_event,
    MAX(employees_laid_off) AS largest_single_event
FROM layoff_events;

-- Monthly trend with a 3-month rolling average
WITH monthly AS (
    SELECT
        layoff_month,
        COUNT(*) AS layoff_events,
        COUNT(DISTINCT company) AS companies,
        SUM(employees_laid_off) AS employees_laid_off
    FROM layoff_events
    GROUP BY layoff_month
)
SELECT
    layoff_month,
    layoff_events,
    companies,
    employees_laid_off,
    ROUND(AVG(employees_laid_off) OVER (
        ORDER BY layoff_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ), 1) AS rolling_3_month_average
FROM monthly
ORDER BY layoff_month;

-- Industry distribution and share
SELECT
    industry,
    COUNT(*) AS layoff_events,
    COUNT(DISTINCT company) AS companies,
    SUM(employees_laid_off) AS employees_laid_off,
    ROUND(100 * SUM(employees_laid_off) / SUM(SUM(employees_laid_off)) OVER (), 1)
        AS share_of_employees_pct
FROM layoff_events
GROUP BY industry
ORDER BY employees_laid_off DESC;

-- Top companies
SELECT
    company,
    industry,
    COUNT(*) AS layoff_events,
    SUM(employees_laid_off) AS employees_laid_off,
    MAX(layoff_date) AS latest_layoff_date
FROM layoff_events
GROUP BY company, industry
ORDER BY employees_laid_off DESC
LIMIT 10;

-- Data-quality check: possible duplicate reported events
SELECT company, layoff_date, employees_laid_off, COUNT(*) AS records
FROM layoff_events
GROUP BY company, layoff_date, employees_laid_off
HAVING COUNT(*) > 1;
