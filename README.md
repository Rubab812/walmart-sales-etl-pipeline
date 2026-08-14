# Walmart Sales ETL Pipeline

An end-to-end Python data engineering project built around the Walmart Store Sales dataset. The project demonstrates data ingestion, validation, cleaning, transformation, analytical modeling, local warehousing, incremental ETL, and Google Cloud data processing.

## Project Overview

This project builds a practical ETL workflow that takes raw retail sales data through multiple stages:

- Source file verification
- Data profiling and inventory
- CSV partitioning
- Data cleaning and validation
- Accepted and rejected record handling
- Data transformation and aggregation
- Analytical joins
- SQLite data warehousing
- Modular ETL processing
- Logging and execution tracking
- Automated testing
- Incremental and idempotent processing
- Google Cloud Storage to BigQuery processing

## Technologies

- Python
- pandas
- SQL
- SQLite
- SQLAlchemy
- pytest
- Google Cloud Storage
- Google BigQuery
- Google Cloud Pub/Sub
- python-dotenv
- PyArrow

## Project Structure

```text
ETL-local/
├── data/
│   ├── raw/
│   │   └── walmart/
│   │       ├── train.csv
│   │       ├── stores.csv
│   │       └── features.csv
│   ├── staged/
│   ├── processed/
│   ├── rejected/
│   └── archive/
├── logs/
├── sql/
├── src/
│   ├── day01/
│   ├── day02/
│   ├── day03/
│   ├── day04/
│   ├── day06/
│   └── pipeline/
├── tests/
├── .gitignore
├── README.md
└── requirements.txt

```

## Data Pipeline

```mermaid
flowchart TD
    A[Raw CSV Files] --> B[Source Verification]
    B --> C[File Partitioning]
    C --> D[Data Cleaning & Validation]
    D --> E[Staged Data]
    D --> F[Rejected Records]
    E --> G[Transformations & Joins]
    G --> H[Analytical Tables]
    H --> I[SQLite Warehouse]
    I --> J[Incremental ETL]
    J --> K[Google Cloud Storage]
    K --> L[BigQuery]
```
