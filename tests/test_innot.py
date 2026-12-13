"""innot's own tests (the template's are labt's and update with it)."""
from lab_translator import winsetup as W

from innovatest_translator import winsetup


def test_impressions_found(tmp_path, monkeypatch):
    (tmp_path / winsetup.IMPRESSIONS_EXE).write_bytes(b"MZ")
    monkeypatch.setenv("INNOT_IMPRESSIONS", str(tmp_path))
    log = W.Log()
    winsetup.instrument_checks(tmp_path, log)
    assert not log.warnings


def test_impressions_missing_is_a_warning(tmp_path, monkeypatch):
    monkeypatch.delenv("INNOT_IMPRESSIONS", raising=False)
    monkeypatch.setattr(winsetup, "IMPRESSIONS_DIRS", [str(tmp_path / "nowhere")])
    log = W.Log()
    winsetup.instrument_checks(tmp_path, log)
    assert len(log.warnings) == 1 and "INNOT_IMPRESSIONS" in log.warnings[0]
