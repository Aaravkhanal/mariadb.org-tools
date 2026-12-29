import csv
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from process_gitlog_csv import process


class ProcessGitLogCsvTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.source = Path(self.temp_dir.name) / "source.csv"
        self.output = Path(self.temp_dir.name) / "output.csv"

    def test_preserves_quoted_fields_and_missing_organizations(self):
        header = ["Datetime", "Name", "Organization", "Email",
                  "Files Changed", "Insertions", "Deletions"]
        rows = [
            header,
            ["2026-12-01", 'Doe, "Jane"', "Research, Inc.",
             "jane@example.com", "2", "3", "4"],
            ["2026-12-02", "Alex, Smith", "alex@example.com", "1", "3", "0"],
            ["2026-12-03", "Sam", "Unknown", "sam@example.com", "2", "1", "0"],
            ["2026-12-04", "Lee", "", "lee@example.com", "1", "1", "0"],
        ]
        with self.source.open("w", newline="") as source:
            csv.writer(source).writerows(rows)

        process(self.source, self.output)

        rows[2].insert(2, "No Organization")
        rows[3][2] = "No Organization"
        rows[4][2] = "No Organization"
        with self.output.open(newline="") as output:
            self.assertEqual(list(csv.reader(output)), rows)

        stdout = io.StringIO()
        with redirect_stdout(stdout):
            process(self.source, None)
        self.assertEqual(list(csv.reader(io.StringIO(stdout.getvalue()))), rows)

    def test_empty_input(self):
        self.source.touch()
        process(self.source, self.output)
        self.assertEqual(self.output.read_bytes(), b"")

    def test_short_row_reports_line_number(self):
        self.source.write_text("Datetime,Name,Organization\n2026-12-01,Jane\n")
        with self.assertRaisesRegex(ValueError, "line 2"):
            process(self.source, self.output)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
