"""Generate QA test cases from a requirements CSV.

Portfolio project by Jay Doshi. Reads requirements (id, feature,
requirement, priority) and produces positive, negative, and edge-case
test cases plus a coverage summary, as Markdown or CSV. Standard
library only.
"""
from __future__ import annotations

import argparse
import csv
import io
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

REQUIRED_COLUMNS = ("id", "feature", "requirement", "priority")
VALID_PRIORITIES = ("High", "Medium", "Low")


@dataclass
class Requirement:
    id: str
    feature: str
    requirement: str
    priority: str


@dataclass
class TestCase:
    id: str
    requirement_id: str
    feature: str
    title: str
    kind: str  # Positive | Negative | Edge
    priority: str
    steps: str
    expected: str


def load_requirements(path: str | Path) -> list[Requirement]:
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError("CSV file is empty or has no header row")
        missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
        if missing:
            raise ValueError(f"Missing required column(s): {', '.join(missing)}")
        reqs: list[Requirement] = []
        for line, row in enumerate(reader, start=2):
            values = {c: (row.get(c) or "").strip() for c in REQUIRED_COLUMNS}
            if not any(values.values()):
                continue  # skip blank lines
            if not values["id"] or not values["requirement"]:
                raise ValueError(f"Line {line}: id and requirement are required")
            priority = values["priority"].title() or "Medium"
            if priority not in VALID_PRIORITIES:
                raise ValueError(
                    f"Line {line}: priority must be High, Medium, or Low "
                    f"(got {values['priority']!r})")
            reqs.append(Requirement(values["id"], values["feature"] or "General",
                                    values["requirement"], priority))
    if not reqs:
        raise ValueError("No requirements found in CSV")
    return reqs


def generate(reqs: list[Requirement]) -> list[TestCase]:
    """Three cases per requirement: positive, negative, and edge."""
    cases: list[TestCase] = []
    n = 0
    for req in reqs:
        templates = [
            ("Positive",
             f"Verify {req.feature}: {req.requirement}",
             "1. Open the feature with valid test data. "
             "2. Perform the action described in the requirement. "
             "3. Observe the result.",
             "The requirement is met exactly as described, with no errors."),
            ("Negative",
             f"Verify {req.feature} rejects invalid input",
             "1. Open the feature. 2. Enter invalid, incomplete, or "
             "unauthorized data for this requirement. 3. Submit.",
             "A clear validation/access error is shown and no partial "
             "or incorrect data is saved."),
            ("Edge",
             f"Verify {req.feature} at boundary / empty values",
             "1. Open the feature. 2. Try empty, minimum, maximum, and "
             "repeated values relevant to this requirement. 3. Submit each.",
             "Boundary values are handled gracefully — accepted only "
             "where valid, with clear messages otherwise."),
        ]
        for kind, title, steps, expected in templates:
            n += 1
            cases.append(TestCase(f"TC-{n:03d}", req.id, req.feature, title,
                                  kind, req.priority, steps, expected))
    return cases


def coverage(reqs: list[Requirement], cases: list[TestCase]) -> dict:
    covered = {c.requirement_id for c in cases}
    return {
        "requirements": len(reqs),
        "covered": len(covered),
        "coverage_pct": round(100 * len(covered) / len(reqs), 1) if reqs else 0.0,
        "test_cases": len(cases),
        "by_kind": dict(Counter(c.kind for c in cases)),
        "by_priority": dict(Counter(c.priority for c in cases)),
        "uncovered": [r.id for r in reqs if r.id not in covered],
    }


def to_markdown(reqs: list[Requirement], cases: list[TestCase]) -> str:
    cov = coverage(reqs, cases)
    lines = [
        "# Generated Test Cases", "",
        f"- Requirements: {cov['requirements']} "
        f"(covered: {cov['covered']}, {cov['coverage_pct']}%)",
        f"- Test cases: {cov['test_cases']} "
        f"({', '.join(f'{k}: {v}' for k, v in sorted(cov['by_kind'].items()))})",
        f"- By priority: "
        f"{', '.join(f'{k}: {v}' for k, v in sorted(cov['by_priority'].items()))}",
        "",
        "| ID | Req | Feature | Title | Type | Priority | Expected result |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in cases:
        title = c.title.replace("|", "\\|")
        lines.append(f"| {c.id} | {c.requirement_id} | {c.feature} | {title} "
                     f"| {c.kind} | {c.priority} | {c.expected} |")
    return "\n".join(lines) + "\n"


def to_csv(cases: list[TestCase]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "requirement_id", "feature", "title", "type",
                     "priority", "steps", "expected"])
    for c in cases:
        writer.writerow([c.id, c.requirement_id, c.feature, c.title, c.kind,
                         c.priority, c.steps, c.expected])
    return buf.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate QA test cases from a requirements CSV")
    parser.add_argument("file", help="Requirements CSV "
                        "(columns: id, feature, requirement, priority)")
    parser.add_argument("--format", choices=("markdown", "csv"),
                        default="markdown")
    parser.add_argument("--output", help="Write to this file instead of stdout")
    args = parser.parse_args(argv)
    try:
        reqs = load_requirements(args.file)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    cases = generate(reqs)
    text = to_markdown(reqs, cases) if args.format == "markdown" else to_csv(cases)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        cov = coverage(reqs, cases)
        print(f"Wrote {cov['test_cases']} test cases for "
              f"{cov['requirements']} requirements "
              f"({cov['coverage_pct']}% coverage) to {args.output}")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
