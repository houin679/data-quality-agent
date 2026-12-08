import pandas as pd

from dq_agent import checks


def test_null_rate_above_half_is_critical():
    df = pd.DataFrame({"a": [1, None, None, 4]})
    findings = checks.check_nulls(df)
    assert len(findings) == 1
    assert findings[0].severity == "critical"


def test_duplicate_primary_key_detected():
    df = pd.DataFrame({"id": [1, 1, 2], "v": ["a", "b", "c"]})
    findings = checks.check_duplicates(df, ["id"])
    assert any(f.severity == "critical" and f.count == 2 for f in findings)


def test_outlier_detected_on_large_sample():
    values = list(range(100)) + [10_000]
    df = pd.DataFrame({"x": values})
    findings = checks.check_outliers(df)
    assert any(f.column == "x" for f in findings)


def test_schema_drift_missing_column_is_critical():
    df = pd.DataFrame({"a": [1]})
    findings = checks.check_schema_drift(df, {"a": "int64", "b": "int64"})
    assert any(f.severity == "critical" and f.column == "b" for f in findings)


def test_schema_drift_type_change_is_high():
    df = pd.DataFrame({"a": ["x"]})
    findings = checks.check_schema_drift(df, {"a": "int64"})
    assert any(f.severity == "high" for f in findings)


def test_orphan_foreign_keys_detected():
    child = pd.DataFrame({"cust": [1, 2, 99]})
    parent = pd.DataFrame({"id": [1, 2]})
    findings = checks.check_foreign_key(child, "cust", parent, "id")
    assert len(findings) == 1
    assert findings[0].count == 1