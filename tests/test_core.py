import os
import tempfile
from pathlib import Path
import unittest
from filetweek.core import Options, execute, scan

class FileTweekTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.src = self.root / "source"
        self.dst = self.root / "target"
        self.src.mkdir()
        self.dst.mkdir()

    def test_preview_and_backup(self):
        (self.src/"a.txt").write_text("new")
        (self.dst/"a.txt").write_text("old")
        (self.src/"b.txt").write_text("added")
        plan=scan(self.src,self.dst,Options(policy="always"))
        self.assertEqual([x.action for x in plan],["replace","copy"])
        with self.assertRaises(ValueError):
            execute(plan,self.src,self.dst)
        results=execute(plan,self.src,self.dst,confirmation=True)
        self.assertTrue(all(x["status"]=="ok" for x in results))
        self.assertEqual((self.dst/"a.txt").read_text(),"new")
        self.assertEqual(len(list((self.root/"target_filetweek_backups").rglob("a.txt"))),1)

    def test_newer(self):
        a=self.src/"a.txt"; b=self.dst/"a.txt"
        a.write_text("xyz"); b.write_text("abc")
        os.utime(a,(1000,1000)); os.utime(b,(2000,2000))
        self.assertEqual(scan(self.src,self.dst,Options(policy="newer"))[0].action,"skip")

    def test_hash(self):
        a=self.src/"a.txt"; b=self.dst/"a.txt"
        a.write_text("abc"); b.write_text("abc")
        os.utime(a,(1000,1000)); os.utime(b,(2000,2000))
        self.assertEqual(scan(self.src,self.dst,Options(policy="different",compare_hash=True))[0].action,"skip")
        a.write_text("xyz")
        self.assertEqual(scan(self.src,self.dst,Options(policy="different",compare_hash=True))[0].action,"replace")

    def test_nested_blocked(self):
        child=self.src/"child"; child.mkdir()
        with self.assertRaises(ValueError):
            scan(self.src,child,Options())

    def test_changes_after_preview_blocked(self):
        path=self.src/"a"; path.write_text("abc")
        plan=scan(self.src,self.dst)
        path.write_text("different")
        self.assertEqual(execute(plan,self.src,self.dst,confirmation=True)[0]["status"],"error")

    def test_ambiguous_names(self):
        (self.src/"a").write_text("src")
        for sub in ("one","two"):
            p=self.dst/sub;p.mkdir();(p/"a").write_text("x")
        self.assertEqual(scan(self.src,self.dst,Options(match_by="filename"))[0].action,"conflict")

if __name__ == "__main__":
    unittest.main()
