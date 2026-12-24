"""Render validation results as text, JSON or Markdown."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, dataclass, field

from .core import ERROR, WARNING, Issue


@dataclass
class Result:
    source: str
    rows: int
    products: int
    issues: list[Issue]
    fixes: Counter = field(default_factory=Counter)
    remaining: list[Issue] | None = None  # issues left after --fix
    output: str | None = None

    @property
    def final_issues(self) -> list[Issue]:
        return self.issues if self.remaining is None else self.remaining


def _count(issues: list[Issue], severity: str) -> int:
    return sum(issue.severity == severity for issue in issues)


def _by_rule(issues: list[Issue]) -> list[tuple[str, int]]:
    return sorted(Counter(issue.code for issue in issues).items(), key=lambda kv: (-kv[1], kv[0]))


def to_text(result: Result) -> str:
    lines = [
        f"File: {result.source}",
        f"Rows: {result.rows}   Products: {result.products}   "
        f"Errors: {_count(result.issues, ERROR)}   Warnings: {_count(result.issues, WARNING)}",
        "",
    ]
    if result.issues:
        lines.append(f"{'ROW':>4}  {'SEVERITY':8}  {'RULE':22}  {'COLUMN':26}  MESSAGE")
        for i in result.issues:
            row = str(i.row) if i.row else "-"
            lines.append(f"{row:>4}  {i.severity:8}  {i.code:22}  {i.column or '-':26}  {i.message}")
        lines += ["", "By rule:"]
        lines += [f"  {code:22} {count}" for code, count in _by_rule(result.issues)]
    else:
        lines.append("No issues found.")
    if result.remaining is not None:
        lines += ["", f"Fixes applied (written to {result.output}):"]
        lines += [f"  {name:30} {count}" for name, count in sorted(result.fixes.items())] or ["  none"]
        lines += [
            "",
            f"Remaining after fix: {_count(result.remaining, ERROR)} error(s), "
            f"{_count(result.remaining, WARNING)} warning(s) need a human:",
        ]
        lines += [f"  row {i.row or '-'}: [{i.code}] {i.message}" for i in result.remaining]
    return "\n".join(lines)


def to_json(result: Result) -> str:
    data = {
        "source": result.source,
        "rows": result.rows,
        "products": result.products,
        "errors": _count(result.issues, ERROR),
        "warnings": _count(result.issues, WARNING),
        "by_rule": dict(_by_rule(result.issues)),
        "issues": [asdict(i) for i in result.issues],
    }
    if result.remaining is not None:
        data["output"] = result.output
        data["fixes"] = dict(result.fixes)
        data["remaining"] = [asdict(i) for i in result.remaining]
    return json.dumps(data, indent=2)


def _md_cell(text: str) -> str:
    return text.replace("|", "\\|")


def to_markdown(result: Result) -> str:
    out = [
        f"# Shopify CSV report: `{result.source}`",
        "",
        f"- Rows: **{result.rows}**",
        f"- Products: **{result.products}**",
        f"- Errors: **{_count(result.issues, ERROR)}**",
        f"- Warnings: **{_count(result.issues, WARNING)}**",
        "",
        "## Issues",
        "",
    ]
    if result.issues:
        out += ["| Row | Severity | Rule | Column | Message |", "|---:|---|---|---|---|"]
        out += [
            f"| {i.row or '-'} | {i.severity} | `{i.code}` | {i.column or '-'} | {_md_cell(i.message)} |"
            for i in result.issues
        ]
    else:
        out.append("No issues found.")
    if result.remaining is not None:
        out += ["", "## Fixes applied", ""]
        out += [f"- {name}: {count}" for name, count in sorted(result.fixes.items())] or ["- none"]
        out += ["", "## Remaining after fix", ""]
        out += [f"- Row {i.row or '-'}: `{i.code}` {_md_cell(i.message)}" for i in result.remaining] or [
            "None."
        ]
    return "\n".join(out) + "\n"
