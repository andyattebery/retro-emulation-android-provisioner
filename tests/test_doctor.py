import io

from reap import cli
from tests.fakes import FakeAdb, FakeDevice


def run_doctor(tmp_path, adb):
    out = io.StringIO()
    code = cli.main(["--workspace", str(tmp_path), "doctor"], adb=adb, out=out)
    return code, out.getvalue()


def test_all_good(tmp_path):
    (tmp_path / "extra-apks").mkdir()
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
    assert code == 0
    assert "ok    adb: Android Debug Bridge version 1.0.41" in text
    assert "ok    devices: THOR0001" in text
    assert "ok    config: no config.yaml (nothing enabled)" in text


def test_missing_adb_fails(tmp_path):
    code, text = run_doctor(tmp_path, FakeAdb([], version=None))
    assert code == 1
    assert "FAIL  adb: not found on PATH; install Android platform-tools" in text


def test_unauthorized_device_fails_with_hint(tmp_path):
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice("T1")], states={"T1": "unauthorized"}))
    assert code == 1
    assert "FAIL  devices: T1 unauthorized (accept the USB debugging prompt on the device)" in text


def test_invalid_config_fails(tmp_path):
    (tmp_path / "config.yaml").write_text("pack: {variant: triple}\n", encoding="utf-8")
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
    assert code == 1
    assert "FAIL  config:" in text and "pack.variant" in text


def test_missing_extra_apks_is_only_a_note(tmp_path):
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
    assert code == 0
    assert "ok    extra-apks: no folder (no extra APKs)" in text


def test_extra_apks_is_the_configured_folder(tmp_path):
    (tmp_path / "mine").mkdir()
    (tmp_path / "mine" / "a.apk").write_bytes(b"x")
    (tmp_path / "config.yaml").write_text("extra_apks: {dir: mine}\n", encoding="utf-8")
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
    assert code == 0
    assert f"ok    extra-apks: {tmp_path / 'mine'} (1 APKs)" in text
