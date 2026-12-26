import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from queue_report import read_rows, report, timestamp

NOW = "2026-12-26T12:00:00Z"
BASE = Path(__file__).parent

class ReportTests(unittest.TestCase):
    def test_fixture(self):
        result = report(read_rows(BASE / "tickets.csv"), NOW)
        self.assertEqual(result["unassigned_open"], ["T-01", "T-04"])
        self.assertEqual(result["overdue_open"], ["T-01"])
        self.assertEqual(result["mean_resolution_hours"], 4.0)

    def test_deadline_boundary(self):
        t = timestamp(NOW)
        self.assertEqual(report([("B", "exact", t-5, t, None, None)], NOW)["overdue_open"], [])

    def test_future_and_closed_excluded(self):
        t = timestamp(NOW)
        rows = [("A","future",t+1,None,None,None),("B","closed",t-5,t-2,None,t),("C","later close",t-10,t-1,None,t+1)]
        result = report(rows, NOW)
        self.assertEqual(result["unassigned_open"], ["C"])
        self.assertEqual(result["overdue_open"], ["C"])

    def test_sorted_and_null_average(self):
        t = timestamp(NOW)
        rows = [(i,"title",t-10,t-1,None,None) for i in ["Z","A"]]
        result = report(rows, NOW)
        self.assertEqual(result["overdue_open"], ["A","Z"])
        self.assertIsNone(result["mean_resolution_hours"])

    def test_invalid_timestamp(self):
        with self.assertRaises(ValueError):
            timestamp("2026-12-26T12:00:00+00:00")

    def test_duplicate_csv(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/"bad.csv"
            lines = (BASE/"tickets.csv").read_text().splitlines()
            p.write_text("\n".join([lines[0],lines[1],lines[1]])+"\n")
            with self.assertRaises(ValueError):
                read_rows(p)

    def test_cli(self):
        run = subprocess.run([sys.executable,str(BASE/"queue_report.py"),str(BASE/"tickets.csv"),"--as-of",NOW],capture_output=True,text=True)
        self.assertEqual(run.returncode, 0)
        self.assertEqual(json.loads(run.stdout)["overdue_open"], ["T-01"])
        bad = subprocess.run([sys.executable,str(BASE/"queue_report.py"),str(BASE/"tickets.csv"),"--as-of","invalid"],capture_output=True,text=True)
        self.assertEqual(bad.returncode,2)
        self.assertEqual(bad.stdout,"")

if __name__ == "__main__":
    unittest.main()
