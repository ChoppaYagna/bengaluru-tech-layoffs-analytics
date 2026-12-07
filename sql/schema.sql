CREATE DATABASE IF NOT EXISTS bengaluru_layoffs;
USE bengaluru_layoffs;

CREATE TABLE IF NOT EXISTS layoff_events (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    company VARCHAR(200) NOT NULL,
    industry VARCHAR(100) NOT NULL,
    headquarters_city VARCHAR(100) NOT NULL,
    layoff_date DATE NOT NULL,
    employees_laid_off INT UNSIGNED NOT NULL,
    percentage_laid_off DECIMAL(5,2) NULL,
    source_name VARCHAR(200) NULL,
    source_url VARCHAR(1000) NULL,
    layoff_month DATE GENERATED ALWAYS AS (DATE_FORMAT(layoff_date, '%Y-%m-01')) STORED,
    UNIQUE KEY uq_layoff_event (company, layoff_date, employees_laid_off, source_url(255)),
    INDEX idx_layoff_month (layoff_month),
    INDEX idx_industry (industry),
    INDEX idx_company (company)
);
