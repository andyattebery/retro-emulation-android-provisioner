import io
import json
import sys

import pytest

from reap import cli
from reap.errors import NetError
from reap.net import Response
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


def test_the_secrets_line_says_what_is_missing_and_runs_no_command(tmp_path):
    def named(*values):
        keys = ", ".join(f"{key}: '{value}'" for key, value in zip(("cheevos_password", "cheevos_token", "webdav_password"), values))
        profile = "profiles: [{name: a, match: {model: X}, apps: {esde: {raw: {es_settings.xml: {UIMode_passkey: 'secret:in_a_profile'}}}}}]\n"
        (tmp_path / "config.yaml").write_text(f"apps: {{retroarch: {{raw: {{retroarch.cfg: {{{keys}}}}}}}}}\n{profile}", encoding="utf-8")
        code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
        return code, [line for line in text.splitlines() if "secrets:" in line]

    assert named("secret:a", "env:REAP_TEST_UNSET", "command:no-such-program-here x") == (1, [
        "FAIL  secrets: there is no secrets.yaml beside config.yaml", "FAIL  secrets: the environment has no REAP_TEST_UNSET",
        "FAIL  secrets: no-such-program-here isn't a program reap can find",
    ])
    (tmp_path / "secrets.yaml").write_text("a: zqMARKEDzq\nin_a_profile: x\nspare: x\n", encoding="utf-8")
    python = f'command:"{sys.executable}" -c "open(1/0)"'  # it would fail if it ran
    assert named("secret:a", "none", python) == (0, [
        f"ok    secrets: 3 named in your config, 1 by a command, which wasn't run; 3 in {tmp_path / 'secrets.yaml'}"])
    (tmp_path / "config.yaml").write_text("accounts: {screenscraper: {username: 'secret:a', password: 'secret:gone'}}\n", encoding="utf-8")
    assert "FAIL  secrets: secrets.yaml has no gone" in run_doctor(tmp_path, FakeAdb([FakeDevice()]))[1]
    (tmp_path / "config.yaml").write_text("accounts: {screenscraper: {username: none, password: none}}\n", encoding="utf-8")
    assert "ok    secrets: your config names none; 3 in" in run_doctor(tmp_path, FakeAdb([FakeDevice()]))[1]
    (tmp_path / "secrets.yaml").write_text("a: [zqMARKEDzq]\n", encoding="utf-8")
    assert named("none") == (1, [f"FAIL  secrets: {tmp_path / 'secrets.yaml'}: line 1: expected text after the name, not a map or a list"])


# --- Obtainium's token. Every token is made up, and GitHub is a stand-in that knows two of them. -----------------------------------------

GOOD, OTHER, BAD, OWN = "zqGOODzq", "zqOTHERzq", "zqBADzq", "zqOWNzq"


class GitHub:
    """The stand-in network, whose GitHub answers by the token it is asked with."""

    def __init__(self, answer=None):
        self.asked, self.answer = [], answer  # the token of each rate_limit request; None for a request with none

    def __call__(self, request, sink=None):
        if request.full_url != RATE_LIMIT:
            return FakeWeb(NET)(request, sink)
        token = (request.get_header("Authorization") or "").removeprefix("Bearer ") or None
        self.asked.append(token)
        if token in (None, OWN):
            return Response(200, RATE_LIMIT, {}, NET[RATE_LIMIT].encode())
        if self.answer is not None:
            return self.answer(request)
        left = {GOOD: 4999, OTHER: 0}.get(token)
        body = b"" if left is None else b'{"resources": {"core": {"remaining": %d, "limit": 5000}}}' % left
        return Response(401 if left is None else 200, RATE_LIMIT, {}, body)


def tokens(tmp_path, monkeypatch, config, github=None, own=OWN, **named):
    """The doctor's exit code, its lines about Obtainium's token, and the tokens GitHub was asked with; nothing printed holds one."""
    monkeypatch.setenv("GITHUB_TOKEN", own)
    (tmp_path / "config.yaml").write_text(config, encoding="utf-8")
    (tmp_path / "secrets.yaml").write_text("".join(f"{name}: {json.dumps(value)}\n" for name, value in named.items()), encoding="utf-8")
    github = github or GitHub()
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]), github)
    assert not [token for token in (GOOD, OTHER, BAD, OWN) if token in text], text
    return code, [line.replace("obtainium.github_token: ", "") for line in text.splitlines() if "obtainium.github_token: " in line], github.asked


def test_each_different_token_for_obtainium_is_asked_about_once_and_never_with_reaps_own(tmp_path, monkeypatch):
    monkeypatch.setenv("REAP_TEST_TOKEN", GOOD)
    config = "obtainium: {github_token: secret:a}\nprofiles:\n" + "".join(
        f"- {{name: p{n}, match: {{serial: S{n}}}, obtainium: {{github_token: '{value}'}}}}\n"
        for n, value in enumerate(("env:REAP_TEST_TOKEN", "secret:b", "none", "secret:a", "command:no-such-program-here", f'command:"{sys.executable}" -c "open(1/0)"')))
    code, lines, asked = tokens(tmp_path, monkeypatch, config, a=GOOD, b=OTHER)
    assert code == 1  # the program that isn't there, which the secrets line names
    assert lines == [
        f'ok    command:"{sys.executable}" -c "open(1/0)": not asked about, since doctor runs no command',
        "ok    secret:a and env:REAP_TEST_TOKEN: GitHub takes it; 4999 of 5000 API requests left",
        "ok    secret:b: GitHub takes it; 0 of 5000 API requests left",
    ]
    assert asked == [OWN, GOOD, OTHER]


@pytest.mark.parametrize("config", ["", "obtainium: {import: true}\n", "obtainium: {github_token: none}\n", "obtainium: {github_token: secret:gone}\n"])
def test_with_no_token_to_ask_with_github_is_asked_once_and_no_line_says_more(tmp_path, monkeypatch, config):
    code, lines, asked = tokens(tmp_path, monkeypatch, config)
    assert (code, lines, asked) == (1 if "gone" in config else 0, [], [OWN])


def refusing(request):
    raise NetError(f"{request.full_url}: timed out")


@pytest.mark.parametrize("value, answer, says", [
    (BAD, None, "GitHub refuses it: it's mistyped, has expired or was revoked"),
    (GOOD, lambda request: Response(403, RATE_LIMIT, {}, b""), f"GitHub couldn't be asked: {RATE_LIMIT}: HTTP 403"),
    (GOOD, refusing, f"GitHub couldn't be asked: {RATE_LIMIT}: timed out"),
    (GOOD, lambda request: Response(200, f"http://x.example/?t={GOOD}", {}, b""), "GitHub couldn't be asked: refusing http://x.example/?t=(the token): reap only uses HTTPS"),
    (GOOD, lambda request: Response(200, RATE_LIMIT, {}, b"[]"), "api.github.com sent an unexpected rate_limit answer"),
    *((value, None, "GitHub wasn't asked: it holds a character no token has, such as a space or a line break")
      for value in (f"{GOOD}\n", f"{GOOD} ", f"{GOOD}\u2014", f"{GOOD}\t")),
])
def test_a_token_github_wont_take_or_that_cant_be_asked_about_fails_by_its_name(tmp_path, monkeypatch, value, answer, says):
    code, lines, _asked = tokens(tmp_path, monkeypatch, "obtainium: {github_token: secret:mine}\n", GitHub(answer), mine=value)
    assert (code, lines) == (1, [f"FAIL  secret:mine: {says}"])


def test_a_token_is_asked_about_though_reaps_own_cant_be_used(tmp_path, monkeypatch):
    code, lines, asked = tokens(tmp_path, monkeypatch, "obtainium: {github_token: secret:mine}\n", own=f"{OWN}\n", mine=GOOD)
    assert (code, lines, asked) == (1, ["ok    secret:mine: GitHub takes it; 4999 of 5000 API requests left"], [GOOD])
