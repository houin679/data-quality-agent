"""Command-line entry point.

Examples:
  python -m dq_agent.cli data/orders.csv --keys order_id
  python -m dq_agent.cli data/orders.csv --write-baseline --baseline schema.json
  python -m dq_agent.cli data/orders.csv --baseline schema.json --fk customer_id:data/customers.csv:customer_id
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from . import checks
from .report import to_markdown


def load(path: str) -> pd.DataFrame:
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(p)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(p)
    if suffix == ".parquet":
        return pd.read_parquet(p)
    raise ValueError(f"Unsupported file type: {suffix}")


def run_checks(df: pd.DataFrame, args: argparse.Namespace) -> list[checks.Finding]:
    findings: list[checks.Finding] = []
    findings += checks.check_nulls(df)
    findings += checks.check_duplicates(df, args.keys)
    findings += checks.check_outliers(df)

    if args.baseline and Path(args.baseline).exists():
        baseline = json.loads(Path(args.baseline).read_text())
        findings += checks.check_schema_drift(df, baseline)

    for spec in args.fk or []:
        child_col, parent_path, parent_col = spec.split(":")
        parent = load(parent_path)
        findings += checks.check_foreign_key(df, child_col, parent, parent_col)

    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Data quality agent")
    parser.add_argument("file", help="CSV, Excel, or Parquet file to check")
    parser.add_argument("--keys", nargs="+", help="Primary key column(s)")
    parser.add_argument("--baseline", help="Schema baseline JSON file")
    parser.add_argument("--write-baseline", action="store_true",
                        help="Save the current schema as the baseline and exit")
    parser.add_argument("--fk", action="append",
                        help="Foreign key check as child_col:parent_file:parent_col (repeatable)")
    parser.add_argument("--out", default="dq_report.md", help="Output Markdown path")
    args = parser.parse_args(argv)

    df = load(args.file)

    if args.write_baseline:
        out = Path(args.baseline or "schema_baseline.json")
        out.write_text(json.dumps(checks.schema_of(df), indent=2))
        print(f"Baseline saved to {out}")
        return 0

    findings = run_checks(df, args)
    md = to_markdown(findings, Path(args.file).name, len(df), df.shape[1])
    Path(args.out).write_text(md, encoding="utf-8")
    print(f"Wrote {args.out} with {len(findings)} findings")

    # Non-zero exit when blocking issues exist, so this works in CI pipelines.
    blocking = any(f.severity in {"critical", "high"} for f in findings)
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())