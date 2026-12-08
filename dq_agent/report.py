from collections import Counter

from .checks import SEVERITY_ORDER, Finding


def to_markdown(findings: list[Finding], dataset: str, rows: int, cols: int) -> str:
    lines = [
        f"# Data Quality Report: {dataset}",
        "",
        f"- **Rows:** {rows:,}",
        f"- **Columns:** {cols}",
        f"- **Total findings:** {len(findings)}",
        "",
    ]
    if not findings:
        lines.append("No issues found.")
        return "\n".join(lines)

    counts = Counter(f.severity for f in findings)
    lines += ["## Summary", "", "| Severity | Count |", "|---|---|"]
    for sev in SEVERITY_ORDER:
        lines.append(f"| {sev.title()} | {counts.get(sev, 0)} |")

    lines += [
        "",
        "## Findings",
        "",
        "| Severity | Check | Column | Detail | Suggested fix |",
        "|---|---|---|---|---|",
    ]
    ordered = sorted(findings, key=lambda f: (SEVERITY_ORDER[f.severity], f.check))
    for f in ordered:
        lines.append(
            f"| {f.severity.upper()} | {f.check} | {f.column or '-'} | {f.message} | {f.suggested_fix} |"
        )
    return "\n".join(lines)