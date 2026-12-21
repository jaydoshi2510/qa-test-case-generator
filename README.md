# QA Test Case Generator

A Python CLI that turns a requirements CSV into a structured QA test plan, positive, negative, and edge-case test cases for every requirement, with a coverage summary.

*Portfolio project by Jay Doshi, built to demonstrate QA/test-design fundamentals. The sample requirements are illustrative, not from a production system.*

## The problem

Writing test cases by hand from a requirements list is slow, and the cases most often skipped, invalid input, empty values, boundaries, are the ones that find real bugs. This tool generates a consistent first draft so a tester can spend time refining cases instead of formatting them.

## Features

- **Three cases per requirement**, Positive (happy path), Negative (invalid/unauthorized input), and Edge (empty/min/max/repeated values), each with steps and an expected result
- **Duplicate detection**, repeated requirement IDs and repeated
  requirement text (ignoring case and punctuation) are flagged as
  warnings, and `--fail-on-duplicates` makes the CLI exit `1` so a
  pipeline can catch them
- **Coverage summary**, requirements covered, coverage %, and counts by type and priority
- **Markdown or CSV output**, Markdown for docs/PRs, CSV for import into a test-management tool
- **Input validation**, clear errors for missing columns, blank IDs/requirements, or invalid priorities; blank priority defaults to Medium
- **Zero dependencies**, Python 3.10+ standard library only (`argparse`, `csv`, `dataclasses`)

## Usage

Input CSV columns: `id, feature, requirement, priority` (priority: High/Medium/Low). Sample data is in `data/sample_requirements.csv`.

```bash
python3 qa_generator.py data/sample_requirements.csv
```

Real output (first rows):

```markdown
# Generated Test Cases

- Requirements: 6 (covered: 6, 100.0%)
- Test cases: 18 (Edge: 6, Negative: 6, Positive: 6)
- By priority: High: 9, Low: 3, Medium: 6

| ID | Req | Feature | Title | Type | Priority | Expected result |
|---|---|---|---|---|---|---|
| TC-001 | REQ-01 | Login | Verify Login: User can sign in with a valid email and password | Positive | High | The requirement is met exactly as described, with no errors. |
| TC-002 | REQ-01 | Login | Verify Login rejects invalid input | Negative | High | A clear validation/access error is shown and no partial or incorrect data is saved. |
| TC-003 | REQ-01 | Login | Verify Login at boundary / empty values | Edge | High | Boundary values are handled gracefully, accepted only where valid, with clear messages otherwise. |
```

Export as CSV, or write to a file:

```bash
python3 qa_generator.py data/sample_requirements.csv --format csv --output test_cases.csv
# Wrote 18 test cases for 6 requirements (100.0% coverage) to test_cases.csv
```

Duplicate requirements are flagged instead of silently generating
two sets of cases for the same requirement:

```console
$ python3 qa_generator.py dup_reqs.csv
Warning: Same requirement text: 'user can sign in' (REQ-01, REQ-02)
# Generated Test Cases
...
Warnings:
- Same requirement text: 'user can sign in' (REQ-01, REQ-02)
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

16 tests covering CSV loading/validation, case generation, sequential IDs, coverage math, duplicate ID and duplicate text detection, Markdown/CSV output, and CLI behaviour including the `--fail-on-duplicates` exit code.

## Project structure

```
qa_generator.py                 # loader, generator, coverage, CLI
data/sample_requirements.csv    # sample requirements (illustrative)
tests/test_qa_generator.py      # unit tests
```

## What this demonstrates

- QA test design: positive/negative/edge coverage per requirement, priority-aware planning, traceability (every case links back to a requirement ID)
- Python CLI design with `argparse`, dataclasses, and type hints
- Defensive input validation with actionable error messages
- Unit testing with `unittest`, including error paths

## Future improvements

- Requirement-type-aware templates (e.g. auth-specific negative cases)
- Export to Jira/TestRail import formats
- Similar (not just identical) requirement detection

## License

MIT
