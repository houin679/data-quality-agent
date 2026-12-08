"""Data quality checks. Each check returns a list of Finding objects."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


@dataclass
class Finding:
    check: str
    column: str | None
    severity: str
    message: str
    suggested_fix: str
    count: int = 0


def check_nulls(df: pd.DataFrame) -> list[Finding]:
    findings = []
    for col in df.columns:
        n = int(df[col].isna().sum())
        if n == 0:
            continue
        rate = n / len(df)
        if rate >= 0.5:
            sev = "critical"
        elif rate >= 0.2:
            sev = "high"
        elif rate >= 0.05:
            sev = "medium"
        else:
            sev = "low"
        findings.append(Finding(
            check="nulls",
            column=col,
            severity=sev,
            message=f"{rate:.1%} null ({n:,} rows)",
            suggested_fix="Trace the source of missing values. Decide whether to impute, filter, or reject.",
            count=n,
        ))
    return findings


def check_duplicates(df: pd.DataFrame, key_cols: list[str] | None = None) -> list[Finding]:
    findings = []
    if key_cols:
        missing = [c for c in key_cols if c not in df.columns]
        if missing:
            raise ValueError(f"Key columns not found: {missing}")
        n = int(df.duplicated(subset=key_cols, keep=False).sum())
        if n:
            findings.append(Finding(
                check="duplicates",
                column=", ".join(key_cols),
                severity="critical",
                message=f"{n:,} rows share a duplicate primary key",
                suggested_fix="Check for a join that fans out rows. Deduplicate on the key after confirming the cause.",
                count=n,
            ))
    n_full = int(df.duplicated().sum())
    if n_full:
        findings.append(Finding(
            check="duplicates",
            column=None,
            severity="high",
            message=f"{n_full:,} fully duplicate rows",
            suggested_fix="Drop exact duplicates after confirming they are not legitimate repeated events.",
            count=n_full,
        ))
    return findings


def check_outliers(df: pd.DataFrame, factor: float = 3.0, min_rows: int = 30) -> list[Finding]:
    """IQR-based outlier detection. Robust to skew, unlike z-scores."""
    findings = []
    for col in df.select_dtypes(include="number").columns:
        s = df[col].dropna()
        if len(s) < min_rows:
            continue
        q1, q3 = s.quantile([0.25, 0.75])
        iqr = q3 - q1
        if iqr == 0:
            continue
        lo, hi = q1 - factor * iqr, q3 + factor * iqr
        n = int(((s < lo) | (s > hi)).sum())
        if n == 0:
            continue
        pct = n / len(s)
        sev = "high" if pct > 0.01 else "medium" if pct > 0.001 else "low"
        findings.append(Finding(
            check="outliers",
            column=col,
            severity=sev,
            message=f"{n:,} values outside [{lo:,.2f}, {hi:,.2f}] (IQR x{factor})",
            suggested_fix="Check for unit errors or entry mistakes. Confirm whether the values are real before modeling.",
            count=n,
        ))
    return findings


def schema_of(df: pd.DataFrame) -> dict[str, str]:
    return {c: str(t) for c, t in df.dtypes.items()}


def check_schema_drift(df: pd.DataFrame, baseline: dict[str, str]) -> list[Finding]:
    findings = []
    current = schema_of(df)
    for col in sorted(set(baseline) - set(current)):
        findings.append(Finding(
            check="schema_drift",
            column=col,
            severity="critical",
            message=f"Column '{col}' is missing (expected type {baseline[col]})",
            suggested_fix="Check whether the upstream source renamed or dropped this column. Downstream queries will break.",
        ))
    for col in sorted(set(current) - set(baseline)):
        findings.append(Finding(
            check="schema_drift",
            column=col,
            severity="medium",
            message=f"New column '{col}' ({current[col]}) not in baseline",
            suggested_fix="Review the new column and update the baseline if it is expected.",
        ))
    for col in sorted(set(baseline) & set(current)):
        if baseline[col] != current[col]:
            findings.append(Finding(
                check="schema_drift",
                column=col,
                severity="high",
                message=f"Type changed: {baseline[col]} -> {current[col]}",
                suggested_fix="Find the source of the type change. Type shifts often mean bad parsing or mixed input.",
            ))
    return findings


def check_foreign_key(child: pd.DataFrame, child_col: str,
                      parent: pd.DataFrame, parent_col: str) -> list[Finding]:
    if child_col not in child.columns or parent_col not in parent.columns:
        raise ValueError(f"FK columns not found: {child_col} / {parent_col}")
    non_null = child[child_col].notna()
    orphan = non_null & ~child[child_col].isin(parent[parent_col])
    n = int(orphan.sum())
    if n == 0:
        return []
    sample = child.loc[orphan, child_col].astype(str).unique()[:5].tolist()
    return [Finding(
        check="foreign_key",
        column=child_col,
        severity="critical",
        message=f"{n:,} orphan rows with no match in parent.{parent_col}. Sample: {sample}",
        suggested_fix="Load the missing parent records, or fix mismatched key formats such as whitespace or case.",
        count=n,
    )]