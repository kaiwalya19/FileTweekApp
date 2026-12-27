import tempfile
from pathlib import Path
from filetweek.cli import main


def test_cli_dry_run_and_apply():
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "src", Path(tmp) / "dst"
        src.mkdir()
        dst.mkdir()
        (src / "note.txt").write_text("hello")
        assert main([str(src), str(dst)]) == 0
        assert not (dst / "note.txt").exists()
        assert main([str(src), str(dst), "--apply"]) == 2
        assert main([str(src), str(dst), "--apply", "--yes"]) == 0
        assert (dst / "note.txt").read_text() == "hello"


def test_cli_empty_report_and_bad_custom_policy():
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "src", Path(tmp) / "dst"
        src.mkdir()
        dst.mkdir()
        report = Path(tmp) / "out.csv"
        assert main([str(src), str(dst), "--report", str(report)]) == 0
        assert "action" in report.read_text()
        assert main([str(src), str(dst), "--policy", "custom"]) == 2
