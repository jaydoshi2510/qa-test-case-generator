import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from qa_generator import (coverage, find_duplicates, generate,
                          load_requirements, main, to_csv, to_markdown)

SAMPLE = Path(__file__).resolve().parent.parent / "data" / "sample_requirements.csv"


def write_csv(text: str) -> str:
    fh = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False)
    fh.write(text)
    fh.close()
    return fh.name


class TestLoadRequirements(unittest.TestCase):
    def test_loads_sample(self):
        reqs = load_requirements(SAMPLE)
        self.assertEqual(len(reqs), 6)
        self.assertEqual(reqs[0].id, "REQ-01")
        self.assertEqual(reqs[0].priority, "High")

    def test_missing_column_raises(self):
        path = write_csv("id,feature\nREQ-1,Login\n")
        with self.assertRaises(ValueError):
            load_requirements(path)

    def test_invalid_priority_raises(self):
        path = write_csv("id,feature,requirement,priority\n"
                         "REQ-1,Login,Sign in,Urgent\n")
        with self.assertRaises(ValueError):
            load_requirements(path)

    def test_blank_priority_defaults_medium(self):
        path = write_csv("id,feature,requirement,priority\n"
                         "REQ-1,Login,Sign in,\n")
        self.assertEqual(load_requirements(path)[0].priority, "Medium")


class TestGenerate(unittest.TestCase):
    def setUp(self):
        self.reqs = load_requirements(SAMPLE)
        self.cases = generate(self.reqs)

    def test_three_cases_per_requirement(self):
        self.assertEqual(len(self.cases), 18)
        kinds = [c.kind for c in self.cases[:3]]
        self.assertEqual(kinds, ["Positive", "Negative", "Edge"])

    def test_ids_are_sequential(self):
        self.assertEqual(self.cases[0].id, "TC-001")
        self.assertEqual(self.cases[-1].id, "TC-018")

    def test_coverage_full(self):
        cov = coverage(self.reqs, self.cases)
        self.assertEqual(cov["coverage_pct"], 100.0)
        self.assertEqual(cov["uncovered"], [])
        self.assertEqual(cov["by_priority"]["High"], 9)


class TestOutput(unittest.TestCase):
    def setUp(self):
        self.reqs = load_requirements(SAMPLE)
        self.cases = generate(self.reqs)

    def test_markdown_contains_summary_and_rows(self):
        md = to_markdown(self.reqs, self.cases)
        self.assertIn("Test cases: 18", md)
        self.assertIn("| TC-001 | REQ-01 |", md)

    def test_csv_has_header_and_rows(self):
        lines = to_csv(self.cases).strip().splitlines()
        self.assertEqual(len(lines), 19)
        self.assertTrue(lines[0].startswith("id,requirement_id"))

    def test_cli_writes_output_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = str(Path(tmp) / "cases.md")
            self.assertEqual(main([str(SAMPLE), "--output", out]), 0)
            self.assertIn("TC-018", Path(out).read_text())

    def test_cli_bad_file_returns_1(self):
        self.assertEqual(main(["/nonexistent/reqs.csv"]), 1)



class TestDuplicates(unittest.TestCase):
    def test_sample_has_no_duplicates(self):
        self.assertEqual(find_duplicates(load_requirements(SAMPLE)), [])

    def test_duplicate_text_ignores_case_and_punctuation(self):
        path = write_csv(
            "id,feature,requirement,priority\n"
            "REQ-1,Login,User can sign in.,High\n"
            "REQ-2,Login,user can sign in,Low\n")
        dups = find_duplicates(load_requirements(path))
        self.assertEqual(len(dups), 1)
        self.assertEqual(dups[0]["kind"], "duplicate_requirement")
        self.assertEqual(dups[0]["ids"], ["REQ-1", "REQ-2"])

    def test_duplicate_id_flagged(self):
        path = write_csv(
            "id,feature,requirement,priority\n"
            "REQ-1,Login,Sign in,High\n"
            "REQ-1,Login,Sign out,Low\n")
        dups = find_duplicates(load_requirements(path))
        self.assertEqual([d["kind"] for d in dups], ["duplicate_id"])

    def test_markdown_shows_warning(self):
        path = write_csv(
            "id,feature,requirement,priority\n"
            "REQ-1,Login,Sign in,High\n"
            "REQ-2,Login,Sign in,Low\n")
        reqs = load_requirements(path)
        self.assertIn("Warnings:", to_markdown(reqs, generate(reqs)))

    def test_fail_on_duplicates_exit_code(self):
        path = write_csv(
            "id,feature,requirement,priority\n"
            "REQ-1,Login,Sign in,High\n"
            "REQ-2,Login,Sign in,Low\n")
        self.assertEqual(main([path]), 0)
        self.assertEqual(main([path, "--fail-on-duplicates"]), 1)


if __name__ == "__main__":
    unittest.main()
