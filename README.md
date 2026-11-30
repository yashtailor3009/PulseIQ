<p align="center"><img src="assets/logo_full_light.png" width="420" alt="PulseIQ"></p>

# PulseIQ — India's Digital Payments Intelligence

An end-to-end digital payments analytics and business intelligence platform designed to explore India's digital payment ecosystem through interactive dashboards, SQL analytics, geographical insights, and data-driven business intelligence.

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Power BI](https://img.shields.io/badge/Power_BI-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white)

---

## Project Overview

PulseIQ is a comprehensive analytics platform that transforms raw digital payment data into meaningful business insights.

The project analyzes transaction volumes, transaction values, geographical performance, user engagement, device preferences, payment categories, and historical growth patterns across India.

It combines data engineering, exploratory data analysis, SQL, interactive visualization, and business intelligence into a unified analytics solution.

---

## Project Objectives

- Analyze India's digital payment ecosystem.
- Identify transaction growth and adoption patterns.
- Compare state-wise and district-wise performance.
- Understand customer engagement and device preferences.
- Analyze payment category distribution.
- Identify data quality issues and unusual transaction patterns.
- Generate actionable business insights.
- Present analytical findings through interactive dashboards and professional reports.

---

## Key Features

### 1. Executive Overview

- Transaction volume and value KPIs.
- Registered user analysis.
- Average transaction value.
- State-wise performance rankings.
- Payment category distribution.
- Interactive transaction trend charts.

### 2. Geo Explorer

- Interactive geographical visualization of India.
- State-wise transaction analysis.
- Regional performance comparison.
- Transaction intensity visualization.
- District-level insights.

### 3. Growth & Trends

- Quarterly and annual transaction trends.
- Year-over-Year (YoY) growth analysis.
- Quarter-over-Quarter (QoQ) growth analysis.
- Historical growth patterns.
- Scenario-based growth projections.
- Business event annotations.

### 4. Transaction Types

- Merchant payment analysis.
- Peer-to-peer payment analysis.
- Recharge and bill payment analysis.
- Financial services analysis.
- Payment category market share.
- Transaction mix and average ticket size analysis.

### 5. Users & Devices

- Registered user distribution.
- Mobile device brand analysis.
- User engagement metrics.
- Device market share trends.
- Transactions per user.
- User adoption and engagement segmentation.

### 6. Top Performers

- Top-performing states and districts.
- Transaction volume and value rankings.
- Pareto analysis.
- State ranking movement.
- Regional performance insights.

### 7. Compare States

- Side-by-side state comparison.
- Historical performance comparison.
- Transaction value and volume comparison.
- User engagement comparison.
- Interactive comparative visualizations.

### 8. Insights & Why

- Data-driven business insights.
- Payment adoption patterns.
- Transaction mix analysis.
- Data quality and anomaly analysis.
- Growth opportunities and strategic observations.

### 9. SQL Playground

- 38 analytical SQL queries.
- SQLite database integration.
- Interactive SQL analysis.
- Aggregations and ranking queries.
- Business intelligence queries.

### 10. User Guide

- Dashboard navigation.
- Metric explanations.
- Analytical methodology.
- Data interpretation guidance.

---

## Technology Stack

| Category | Technologies |
|----------|-------------|
| Programming Language | Python |
| Frontend Framework | Streamlit |
| Data Processing | Pandas, NumPy |
| Data Visualization | Plotly |
| Database | SQLite |
| Query Language | SQL |
| Business Intelligence | Microsoft Power BI |
| Data Engineering | ETL Pipeline |
| Data Modeling | Star Schema |
| Testing | Pytest |
| Version Control | Git, GitHub |
| Deployment Platform | Streamlit Community Cloud |
| Reporting | PDF, PowerPoint |

---

## Project Architecture

```mermaid
flowchart TD
    A[Raw CSV Datasets] --> B[ETL Pipeline]
    B --> C[Data Cleaning and Validation]
    C --> D[Data Transformation]
    D --> E[SQLite Database]
    D --> F[Power BI Datasets]
    E --> G[SQL Analytics]
    E --> H[Python Analytics Engine]
    G --> I[Streamlit Dashboard]
    H --> I
    F --> J[Power BI Dashboard]
    H --> K[Business Insights]
    K --> L[PDF Report]
    K --> M[PowerPoint Presentation]
```

---

## Project Structure

```text
PulseIQ/
│
├── app.py
├── README.md
├── requirements.txt
├── .gitignore
│
├── .streamlit/
│   └── config.toml
│
├── assets/
│   ├── favicon.png
│   ├── logo_full.svg
│   └── logo_icon.png
│
├── data/
│   ├── raw/
│   └── processed/
│       ├── pulseiq.db
│       └── data_quality_report.md
│
├── etl/
│   └── preprocess.py
│
├── pulseiq/
│   ├── analysis.py
│   ├── charts.py
│   ├── components.py
│   ├── config.py
│   ├── data.py
│   ├── db.py
│   ├── insights.py
│   ├── metrics.py
│   ├── sidebar.py
│   └── theme.py
│
├── views/
│   ├── overview.py
│   ├── geo.py
│   ├── trends.py
│   ├── types.py
│   ├── users.py
│   ├── top.py
│   ├── compare.py
│   ├── insights_page.py
│   ├── sql_playground.py
│   └── guide.py
│
├── sql/
│   ├── 01_schema_and_views.sql
│   └── 02_analysis_queries.sql
│
├── powerbi/
│   ├── data/
│   ├── POWERBI_GUIDE.md
│   ├── PulseIQ_theme.json
│   ├── measures.dax
│   └── power_query.m
│
├── reports/
│   ├── PulseIQ_Insights_Report.pdf
│   ├── PulseIQ_Presentation.pptx
│   └── figs/
│
├── scripts/
│
└── tests/
```

---

## Dataset

The project uses six raw datasets containing aggregated transaction, user, geographical, and top-performing location information.

| Dataset | Description |
|---------|-------------|
| aggregated_transaction.csv | Aggregated payment transactions |
| aggregated_user.csv | Registered users and device information |
| map_transaction.csv | Geographical transaction data |
| map_user.csv | Geographical user distribution |
| top_transaction.csv | Top-performing transaction locations |
| top_user.csv | Top-performing user locations |

The raw datasets are processed through an ETL pipeline and stored in a structured SQLite database for efficient analytical operations.

---

## Data Engineering Pipeline

The ETL pipeline performs the following operations:

- Raw CSV ingestion.
- Data cleaning and validation.
- Missing value handling.
- Data type standardization.
- Feature engineering.
- Data quality analysis.
- Star schema transformation.
- SQLite database generation.
- Power BI dataset generation.

---

## Key Performance Indicators

| KPI | Description |
|-----|-------------|
| Total Transactions | Overall digital payment transaction volume |
| Transaction Value | Total monetary value of transactions |
| Registered Users | Total registered digital payment users |
| Average Ticket Size | Average monetary value per transaction |
| YoY Growth | Year-over-Year growth percentage |
| QoQ Growth | Quarter-over-Quarter growth percentage |
| Transactions per User | User engagement measurement |
| Payment Market Share | Contribution of each payment category |
| State Performance | Geographical transaction performance |

---

## Analytical Techniques

- Exploratory Data Analysis (EDA)
- Descriptive Analytics
- Diagnostic Analytics
- Time-Series Analysis
- Geographical Analysis
- Growth Rate Analysis
- Market Share Analysis
- Pareto Analysis
- Ranking Analysis
- Customer Engagement Analysis
- Data Quality Assessment
- Scenario-Based Forecasting

---

## Dashboard Visualizations

The platform includes multiple interactive visualizations:

- KPI Cards
- Line Charts
- Bar Charts
- Donut Charts
- Stacked Column Charts
- Geographical Bubble Maps
- Treemaps
- Heatmaps
- Scatter Plots
- Waterfall Charts
- Pareto Charts
- Dumbbell Charts
- Growth Forecast Charts

---

## Dashboard Preview

### Transaction Growth Analysis

![Transaction Growth](reports/figs/01_trend.png)

### Payment Category Analysis

![Payment Mix](reports/figs/03_mix.png)

### Average Transaction Value Analysis

![Average Ticket](reports/figs/04_ticket.png)

### Geographical Performance

![Geographical Analysis](reports/figs/05_tilemap.png)

### Pareto Analysis

![Pareto Analysis](reports/figs/06_pareto.png)

### User Engagement Analysis

![User Engagement](reports/figs/08_engagement.png)

### Device Brand Analysis

![Device Analysis](reports/figs/09_brands.png)

### Growth Forecast

![Growth Forecast](reports/figs/12_forecast.png)

### Growth Heatmap

![Growth Heatmap](reports/figs/15_heat.png)

---

## SQL Analytics

PulseIQ includes 38 analytical SQL queries designed to extract meaningful insights from the SQLite database.

The SQL analysis covers:

- National transaction performance.
- State-wise and district-wise rankings.
- Payment category analysis.
- User engagement analysis.
- Historical growth trends.
- Regional performance.
- Transaction value distribution.
- Data quality investigation.

SQL resources:

- [Database Schema and Views](sql/01_schema_and_views.sql)
- [Analytical SQL Queries](sql/02_analysis_queries.sql)

---

## Power BI Integration

The project provides dedicated resources for building a Power BI dashboard.

### Power BI Resources

- Star schema datasets.
- Fact and dimension tables.
- DAX measures.
- Power Query transformations.
- Custom dashboard theme.
- Power BI implementation guide.

[View Power BI Guide](powerbi/POWERBI_GUIDE.md)

[View DAX Measures](powerbi/measures.dax)

---

## Business Reports

The project includes professional analytical reports and presentation resources for communicating business findings.

| Report | Link |
|--------|------|
| PulseIQ Insights Report | [View PDF Report](reports/PulseIQ_Insights_Report.pdf) |
| PulseIQ Presentation | [View PowerPoint](reports/PulseIQ_Presentation.pptx) |
| Data Quality Report | [View Report](data/processed/data_quality_report.md) |

---

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/yashtailor3009/PulseIQ.git
```

### 2. Navigate to the Project Directory

```bash
cd PulseIQ
```

### 3. Create a Virtual Environment

```bash
python3 -m venv .venv
```

### 4. Activate the Virtual Environment

For macOS and Linux:

```bash
source .venv/bin/activate
```

For Windows:

```bash
.venv\Scripts\activate
```

### 5. Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 6. Run the Application

```bash
python -m streamlit run app.py
```

Open the application in your browser:

```text
http://localhost:8501
```

---

## Running the ETL Pipeline

To regenerate the processed datasets and database:

```bash
python -m etl.preprocess
```

---

## Testing

Run the available test suite using:

```bash
python -m pytest tests/
```

---

## Live Demo

The application is designed for deployment on Streamlit Community Cloud.

Live dashboard link will be added after successful deployment.

---

## Business Applications

PulseIQ can support analytical use cases in:

- FinTech and digital payments.
- Banking and financial services.
- Business intelligence.
- Market research.
- Customer engagement analytics.
- Regional market analysis.
- Digital payment adoption analysis.
- Strategic business planning.

---

## Future Enhancements

- Real-time payment data integration.
- Automated data pipeline scheduling.
- Advanced machine learning forecasting.
- Predictive customer segmentation.
- Automated anomaly detection.
- AI-powered analytical assistant.
- Automated business report generation.

---

## Skills Demonstrated

- Python Programming
- Data Analytics
- Data Engineering
- SQL and Database Management
- Exploratory Data Analysis
- Data Visualization
- Business Intelligence
- Power BI and DAX
- ETL Development
- Dashboard Development
- Statistical Analysis
- Business Reporting
- Git and GitHub

---

## Author

### Yash Tailor

Computer Science and Engineering Graduate

Passionate about Data Analytics, Business Intelligence, Software Development, and building data-driven solutions.

- GitHub: [yashtailor3009](https://github.com/yashtailor3009)
- Portfolio: [Visit My Portfolio](https://yashtailor3009.github.io/Portfolio/)

---

## Support

If you find this project useful, consider giving the repository a star.

Feedback, suggestions, and contributions are welcome.

---

<p align="center">
  <b>PulseIQ — Transforming Digital Payment Data into Business Intelligence.</b>
</p>

<p align="center">
  Developed by Yash Tailor
</p>
