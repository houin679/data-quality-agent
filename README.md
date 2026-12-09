# Data Quality Agent

Automatically checks CSV and Excel datasets for nulls, duplicate keys, outliers, schema drift, and orphan foreign keys, then produces a severity-ranked report with suggested fixes.

**Live demo:** [your-app.streamlit.app](https://data-quality-agent-f74x5paqcp6y8ecm2appjpj.streamlit.app/)

> The free demo may take about 30 seconds to wake up after a period of inactivity.

![Report screenshot](docs/screenshot.png)
<img width="2560" height="1256" alt="image" src="https://github.com/user-attachments/assets/75bb9033-5908-4589-836b-376a2aa87b2a" />


## Why this exists

Most data problems reach dashboards and models before anyone notices. This tool catches them at the point of ingestion, so the people who own the data can fix it first.

## What it checks

| Check | What it finds | Severity logic |
|---|---|---|
| Nulls | Missing values per column | Critical at 50%+, high at 20%+, medium at 5%+ |
| Duplicates | Repeated primary keys and fully duplicate rows | Critical for key duplicates, high for full duplicates |
| Outliers | Values outside 3x IQR fences | Based on share of affected rows |
| Schema drift | Missing, new, or retyped columns versus a saved baseline | Critical for missing, high for type changes |
| Foreign keys | Child values with no matching parent record | Critical |

## Results on planted-issue test data

I generated a synthetic e-commerce dataset with known problems planted in it, then checked that the agent found each one.

| Planted issue | Detected? | Agent output |
|---|---|---|
| Missing `product_category` (~60%) | [Yes/No] | [e.g., Critical, 60.1%] |
| Duplicate `order_id` values | [Yes/No] | [e.g., 80 rows] |
| Fully duplicate rows | [Yes/No] | [e.g., 25 rows] |
| 1000x unit price errors | [Yes/No] | [e.g., 15 values] |
| Orphan `customer_id` values | [Yes/No] | [e.g., 30 rows] |

**Result:** Detected [X] of [X] planted issue types.

## Run it locally

```bash
git clone https://github.com/[your-username]/data-quality-agent.git
cd data-quality-agent
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python make_sample_data.py       # generate synthetic test data
streamlit run app.py
```

Command-line use:

```bash
python -m dq_agent.cli data/orders.csv --keys order_id \
  --fk customer_id:data/customers.csv:customer_id --out report.md
```

## Project structure

```
dq_agent/
  checks.py      # the five check functions
  report.py      # Markdown report generator
  cli.py         # command-line entry point
app.py           # Streamlit front end
make_sample_data.py
tests/test_checks.py
```

## Tests

```bash
pytest -q
```

## Privacy and data handling

- The public demo has **no login**. Uploaded files are processed in memory on Streamlit's servers and are not stored by this app.
- **Only upload synthetic or public data.** Do not upload confidential or personal data to the public demo. Run the tool locally for sensitive datasets.

## What I'd do next

- Store schema baselines per dataset and surface drift in the UI
- Add DuckDB support for SQL tables
- Use a YAML config for per-dataset thresholds
- Add an optional LLM step that writes a plain-English summary of the findings

## License

MIT













https://data-quality-agent-f74x5paqcp6y8ecm2appjpj.streamlit.app/
