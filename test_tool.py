import unittest
from decimal import Decimal
from tool import analyze


class Tests(unittest.TestCase):
    def p(self):
        return {"events":[{"id":"e","decision_at":"2026-01-01T10:00:00Z","signal_at":"2026-01-01T10:00:01Z","order_at":"2026-01-01T10:00:02Z","fill_at":"2026-01-01T10:00:03Z","features":[{"name":"close","observed_at":"2026-01-01T09:00:00Z","available_at":"2026-01-01T09:00:02Z"}]}]}
    def test_valid(self): self.assertEqual(analyze(self.p())["flagged"],0)
    def test_future_availability(self):
        p=self.p();p["events"][0]["features"][0]["available_at"]="2026-01-01T10:00:01Z"
        self.assertEqual(analyze(p)["events"][0]["issues"][0]["issue"],"FEATURE_LOOKAHEAD")
    def test_impossible_availability(self):
        p=self.p();p["events"][0]["features"][0]["available_at"]="2026-01-01T08:00:00Z"
        self.assertEqual(analyze(p)["events"][0]["issues"][0]["issue"],"AVAILABILITY_BEFORE_OBSERVATION")
    def test_delay(self):
        p=self.p();p["min_execution_delay_seconds"]=3
        self.assertEqual(analyze(p)["events"][0]["issues"][-1]["issue"],"EXECUTION_DELAY_TOO_SHORT")
    def test_order_before_signal(self):
        p=self.p();p["events"][0]["order_at"]="2026-01-01T10:00:00Z"
        self.assertEqual(analyze(p)["events"][0]["issues"][0]["issue"],"ORDER_BEFORE_SIGNAL")
    def test_missing_order(self):
        p=self.p();del p["events"][0]["order_at"]
        self.assertEqual(analyze(p)["events"][0]["issues"][0]["issue"],"FILL_WITHOUT_ORDER")
    def test_empty_features(self):
        p=self.p();p["events"][0]["features"]=[]
        self.assertEqual(analyze(p)["unverifiable"],1)
    def test_no_fill(self):
        p=self.p();del p["events"][0]["fill_at"]
        self.assertIsNone(analyze(p)["events"][0]["signal_to_fill_seconds"])

class ReportTests(unittest.TestCase):
    def test_detail_compatibility(self):
        p=Tests().p();a=analyze(p);b=analyze(p,detailed=True)
        self.assertNotIn("features",a["events"][0])
        self.assertEqual(a["events"][0]["issues"],b["events"][0]["issues"])
        self.assertEqual(b["events"][0]["features"][0]["available_at"],"2026-01-01T09:00:02+00:00")

    def test_equal_timestamp_axis(self):
        from report import render
        t="2026-01-01T10:00:00Z"
        p={"events":[{"id":"eq","decision_at":t,"signal_at":t,"features":[{"name":"x","observed_at":t,"available_at":t}]}]}
        html=render(analyze(p,detailed=True),0)
        self.assertIn("left:0%",html)
        self.assertIn("Not recorded",html)
        self.assertNotIn("NaN",html)

    def test_escaping(self):
        from report import render
        p=Tests().p();p["events"][0]["id"]='<script id="danger">alert(1)</script>'
        p["events"][0]["features"][0]["name"]='<a href="evil">'
        html=render(analyze(p,detailed=True),0)
        self.assertNotIn('<script id="danger">',html)
        self.assertNotIn('<a href="evil">',html)
        self.assertIn("&lt;script",html)
        self.assertIn("aria-live",html)

    def test_ci_gate_and_report(self):
        import sys,subprocess,json,tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"out.html"
            r=subprocess.run([sys.executable,"tool.py","scenario.json","--html",str(path),"--fail-on-issue"],capture_output=True,text=True)
            self.assertEqual(r.returncode,1,r.stderr)
            result=json.loads(r.stdout)
            self.assertGreater(result["flagged"],0)
            self.assertGreater(result["unverifiable"],0)
            doc=path.read_text()
            self.assertIn("EXECUTION_DELAY_TOO_SHORT",doc)
            self.assertIn("Feature metadata absent",doc)
            self.assertIn("Available",doc)
            clean={"events":[Tests().p()["events"][0]]}
            inp=Path(directory)/"clean.json";inp.write_text(json.dumps(clean))
            self.assertEqual(subprocess.run([sys.executable,"tool.py",str(inp),"--fail-on-issue"],capture_output=True).returncode,0)

    def test_invalid_input(self):
        import sys,subprocess,tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"bad.json";path.write_text("{}")
            r=subprocess.run([sys.executable,"tool.py",str(path),"--fail-on-issue"],capture_output=True)
            self.assertEqual(r.returncode,2)
