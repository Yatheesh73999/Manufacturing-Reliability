# Manufacturing Reliability Planner

A prototype dashboard for exploring equipment reliability using simulated manufacturing data. It presents ranked inspection recommendations, expected downtime, evidence quality, operating-group summaries, and model evaluation results.

> **Important:** All data is simulated. This is a prototype, not a validated factory or safety tool. A record not selected for inspection should not be considered safe.

## Project contents

- `app.py` — Streamlit dashboard.
- `PS1_Manufacturing_Reliability.ipynb` and `new PS1_Manufacturing_Reliability.ipynb` — analysis notebooks.
- `Dashboard/data/` — precomputed data files consumed by the dashboard.
- `Outputs/` — analysis outputs, comparisons, and release checks.
- `Project_Summary.docx` and `Solution_Report.docx` — project documents.

The raw `UC03_Manufacturing_Unclean_500k.json` input is intentionally excluded from the repository and remains local. The dashboard uses the precomputed files in `Dashboard/data/`.

## Run the dashboard

From the repository root, install the dependencies and start Streamlit:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

The dashboard expects `Dashboard/data/scored.parquet` and the accompanying CSV and text files to be present.

## Dashboard views

- **Overview** — dataset reconciliation, inspection volume, evidence quality, and release decision.
- **Inspection queue** — filter and download ranked inspection recommendations.
- **Equipment detail** — review an equipment's history, sensor measurements, risk, and evidence limitations.
- **Operating groups** — compare groups based on operating conditions.
- **Model results** — review validation, evidence, cost comparisons, and release checks.
