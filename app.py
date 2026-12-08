"""Streamlit front end for the Data Quality Agent."""
from dataclasses import asdict
from io import BytesIO

import pandas as pd
import streamlit as st

from dq_agent import checks
from dq_agent.checks import SEVERITY_ORDER
from dq_agent.report import to_markdown

st.set_page_config(page_title="Data Quality Agent", page_icon="🔎", layout="wide")
st.title("🔎 Data Quality Agent")
st.caption("Upload a dataset and get a severity-ranked data quality report with suggested fixes.")


def read_upload(uploaded) -> pd.DataFrame:
    data = BytesIO(uploaded.getvalue())
    if uploaded.name.lower().endswith(".xlsx"):
        return pd.read_excel(data)
    return pd.read_csv(data)


with st.sidebar:
    st.header("Inputs")
    main_file = st.file_uploader("Dataset (CSV or Excel)", type=["csv", "xlsx"])
    keys_text = st.text_input("Primary key column(s)", placeholder="order_id", help="Comma-separated")

    st.subheader("Foreign key check (optional)")
    parent_file = st.file_uploader("Parent table (CSV or Excel)", type=["csv", "xlsx"], key="parent")
    child_col = st.text_input("Child column", placeholder="customer_id")
    parent_col = st.text_input("Parent column", placeholder="customer_id")

if not main_file:
    st.info("Upload a dataset in the sidebar to begin. Try `data/orders.csv` from your project.")
    st.stop()

df = read_upload(main_file)
keys = [k.strip() for k in keys_text.split(",") if k.strip()] or None

try:
    findings = checks.check_nulls(df)
    findings += checks.check_duplicates(df, keys)
    findings += checks.check_outliers(df)

    if parent_file and child_col and parent_col:
        parent = read_upload(parent_file)
        findings += checks.check_foreign_key(df, child_col, parent, parent_col)
except ValueError as e:
    st.error(f"Check could not run: {e}")
    st.stop()

blocking = [f for f in findings if f.severity in {"critical", "high"}]

# Headline status
if blocking:
    st.error(f"❌ {len(blocking)} blocking issue(s) found. Fix before using this data.")
elif findings:
    st.warning(f"⚠️ {len(findings)} non-blocking issue(s) found.")
else:
    st.success("✅ No issues found.")

# Metrics row
c1, c2, c3, c4 = st.columns(4)
c1.metric("Rows", f"{len(df):,}")
c2.metric("Columns", df.shape[1])
c3.metric("Findings", len(findings))
c4.metric("Blocking", len(blocking))

# Severity breakdown
st.subheader("Findings by severity")
counts = pd.Series([f.severity for f in findings]).value_counts()
ordered = [(s, int(counts.get(s, 0))) for s in SEVERITY_ORDER]
st.bar_chart(pd.DataFrame(ordered, columns=["severity", "count"]).set_index("severity"))

# Findings table
st.subheader("Findings")
if findings:
    table = pd.DataFrame([asdict(f) for f in findings])
    table["_rank"] = table["severity"].map(SEVERITY_ORDER)
    table = table.sort_values(["_rank", "check"]).drop(columns="_rank")
    table.columns = ["Check", "Column", "Severity", "Detail", "Suggested fix", "Count"]
    st.dataframe(table, use_container_width=True, hide_index=True)
else:
    st.write("Nothing to report.")

# Download
md = to_markdown(findings, main_file.name, len(df), df.shape[1])
st.download_button("Download Markdown report", md, file_name="dq_report.md", mime="text/markdown")

with st.expander("Preview data (first 100 rows)"):
    st.dataframe(df.head(100), use_container_width=True)