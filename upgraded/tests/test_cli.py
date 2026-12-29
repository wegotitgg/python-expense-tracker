"""Integration tests for CLI subcommands."""

import io
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest

from expense_tracker.cli import main


class CLITestCase(unittest.TestCase):
    def test_subcommand_workflow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(Path(tmp) / "cli.db")
            csv_path = str(Path(tmp) / "export.csv")

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(
                    [
                        "--db",
                        db_path,
                        "add",
                        "--amount",
                        "199.50",
                        "--category",
                        "food",
                        "--desc",
                        "Coffee",
                        "--date",
                        "2026-12-28",
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertIn("₹199.50", buf.getvalue())

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["--db", db_path, "summary", "--month", "2026-12"])
            self.assertEqual(rc, 0)
            self.assertIn("2026-12", buf.getvalue())

            rc = main(["--db", db_path, "export", csv_path])
            self.assertEqual(rc, 0)
            self.assertTrue(Path(csv_path).exists())


if __name__ == "__main__":
    unittest.main()
