import io

from reap import cli
from reap.errors import NetError
from tests.fakenet import FakeWeb
from tests.fakes import FakeAdb, FakeDevice

RATE_LIMIT = "https://api.github.com/rate_limit"
NET = {
    RATE_LIMIT: '{"resources": {"core": {"remaining": 59, "limit": 60}}}',
    "https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/.index-extended": "2026-10-12 00000000 x_libretro_android.so.zip\n",
}


def run_doctor(tmp_path, adb, http=None):
    out = io.StringIO()
    code = cli.main(["--workspace", str(tmp_path), "doctor"], adb=adb, out=out, http=http or FakeWeb(NET))
    return code, out.getvalue()


def test_all_good(tmp_path):
    (tmp_path / "extra-apks").mkdir()
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
    assert code == 0
    assert "ok    adb: Android Debug Bridge version 1.0.41" in text
    assert "ok    devices: THOR0001" in text
    assert "ok    config: no config.yaml (built-in defaults only)" in text


def test_missing_adb_fails(tmp_path):
    code, text = run_doctor(tmp_path, FakeAdb([], version=None))
    assert code == 1
    assert "FAIL  adb: not found on PATH; install Android platform-tools" in text


def test_unauthorized_device_fails_with_hint(tmp_path):
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice("T1")], states={"T1": "unauthorized"}))
    assert code == 1
    assert "FAIL  devices: T1 unauthorized (accept the USB debugging prompt on the device)" in text


def test_invalid_config_fails(tmp_path):
    (tmp_path / "config.yaml").write_text("updates: {apps: often}\n", encoding="utf-8")
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
    assert code == 1
    assert "FAIL  config:" in text and "updates.apps" in text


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


def test_extra_apks_counts_what_plan_would_install(tmp_path):
    folder = tmp_path / "extra-apks"
    (folder / "dir.apk").mkdir(parents=True)
    for name in ("a.apk", "B.APK", ".hidden.apk", "notes.txt"):
        (folder / name).write_bytes(b"x")
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
    assert code == 0
    assert f"ok    extra-apks: {folder} (2 APKs)" in text


def test_github_rate_limit_anonymous(tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
    assert code == 0
    assert "ok    github: 59 of 60 API requests left (anonymous; set GITHUB_TOKEN for more)" in text
    assert "ok    buildbot: buildbot.libretro.com reachable" in text


def test_github_rate_limit_with_a_token(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "t0ken")
    web = FakeWeb(NET)
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]), web)
    assert code == 0
    assert "ok    github: 59 of 60 API requests left (with GITHUB_TOKEN)" in text
    assert [h.get("authorization") for url, h in web.requests if url == RATE_LIMIT] == ["Bearer t0ken"]


def test_an_unreachable_network_fails(tmp_path):
    def offline(request, sink=None):
        raise NetError(f"{request.full_url}: [Errno 8] nodename nor servname provided, or not known")

    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]), offline)
    assert code == 1
    assert f"FAIL  github: api.github.com not reachable: {RATE_LIMIT}: [Errno 8]" in text
    assert "FAIL  buildbot: not reachable: https://buildbot.libretro.com/" in text


def test_an_unexpected_rate_limit_answer_fails(tmp_path):
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]), FakeWeb({**NET, RATE_LIMIT: '{"message": "nope"}'}))
    assert code == 1
    assert "FAIL  github: api.github.com sent an unexpected rate_limit answer" in text


def test_the_config_line_names_the_set_your_top_level_picks(tmp_path):
    (tmp_path / "config.yaml").write_text("system_set: up-to-sixth-gen\nsystems: {nintendo_wii: {enabled: true}}\n", encoding="utf-8")
    _, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
    assert "(1 systems enabled by name at top level, system_set up-to-sixth-gen)" in text
