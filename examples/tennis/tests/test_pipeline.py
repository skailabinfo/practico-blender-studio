"""End-to-end checks in a temporary, isolated copy, without MCP or third-party skills."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]

class PipelineTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        shutil.copyfile(SOURCE/"run.py",self.root/"run.py")
        shutil.copytree(SOURCE/"tools", self.root/"tools")
        (self.root/"shots").mkdir()
        self.spec = json.loads((SOURCE/"shots"/"SH010.json").read_text(encoding="utf8"))

    def build(self, mode="check", expect_success=True):
        (self.root/"shots"/"SH010.json").write_text(json.dumps(self.spec),encoding="utf8")
        result = subprocess.run([sys.executable,"run.py",mode],cwd=self.root,capture_output=True,text=True)
        self.assertEqual(result.returncode == 0,expect_success, result.stderr)
        return result

    def test_repeatable_loop(self):
        self.build()
        self.build()
        runs = list((self.root/"out"/"SH010").glob("*/result.json"))
        self.assertEqual(len(runs),2)
        a,b = [json.loads(p.read_text(encoding="utf8")) for p in runs]
        self.assertEqual(a["samples"],b["samples"])
        self.assertTrue(a["passed"] and b["passed"])
        self.assertAlmostEqual(a["samples"][self.spec["frames"]//2][2],0,places=3)
        self.assertEqual(a["samples"][0][1:],a["samples"][-1][1:])

    def test_reject_cropping(self):
        self.spec["lift"]=8.0
        result = self.build(expect_success=False)
        self.assertIn("outside safe frame", result.stderr)
        self.assertFalse(list((self.root/"out").glob("*/*/result.json")))

    def test_reject_fractional_fps(self):
        self.spec["fps"]=23.976
        self.assertIn("fps",self.build(expect_success=False).stderr)

    def test_video_encode(self):
        self.spec.update(frames=8,fps=8,preview={"width":128,"height":160,"samples":1})
        self.build("preview")
        report = next((self.root/"out").glob("*/*/result.json"))
        data = json.loads(report.read_text(encoding="utf8"))
        self.assertEqual(int(data["video"]["nb_read_frames"]),8)
        self.assertAlmostEqual(float(data["video"]["duration"]),1.0)

if __name__=="__main__":
    unittest.main()
