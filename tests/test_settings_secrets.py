"""A secret on its way from the config to an app's file (docs/topics/writing.md#secrets), through the settings step and through the whole
command line. Every value is made up; MARK is the config's and THEIRS the device's, and neither may show anywhere but where it belongs."""

import io
import json
import shlex
import subprocess
import sys

import pytest

from reap import cli
from reap.errors import DeviceError
from reap.install.apply import NOT_ATTEMPTED
from reap.obtainium.step import TOKEN_WAITS
from reap.pack.fetch import PACK_API
from reap.run import Outcome
from reap.settings.kept import left_on_computer
from reap.settings.step import SettingsStep
from tests.apkbuild import make_apk
from tests.fakenet import FakeWeb
from tests.fakes import FakeAdb, InstallingDevice, device_props
from tests.test_doctor import NET
from tests.test_settings_raw import line_for, raw, secrets
from tests.test_settings_step import (
    CFG, CFG_PATH, ES_SETTINGS, ESDE, MANAGE, PPSSPP, RA_CONFIG, RETROARCH, SNES, STORAGE, TREE, melonds_bench, nova_bench, original_of,
)

MARK, THEIRS = "zqMARKEDzq", "zqTHEIRSzq"
PASSWORD = "cheevos_password"


def cheevos(**keys):
    return SNES + raw("retroarch", "retroarch.cfg", keys)


def test_what_plan_says_of_the_apps_own_value(tmp_path):
    secrets(tmp_path, mine=MARK)
    b = nova_bench(tmp_path, config=cheevos(cheevos_password="secret:mine"))
    for line, left in ((b"", "(absent)"), (b'cheevos_password = ""\n', "(empty)"), (f'cheevos_password = "{THEIRS}"\n'.encode(), "(another)")):
        b.dev.remote_files[CFG_PATH] = CFG + line
        plan = b.step.plan(b.run, b.earlier)
        assert line_for(plan, PASSWORD).endswith(f"{left} -> (secret)   (apps.retroarch.raw)")
        assert MARK not in repr(plan.data.apps[0].files[0].old) and THEIRS not in repr(plan)  # nothing of theirs is carried on
    b.dev.remote_files[CFG_PATH] = CFG + f'cheevos_password = "{MARK}"\n'.encode()
    assert not any(PASSWORD in line for line in b.step.plan(b.run, b.earlier).lines)


def test_none_leaves_what_the_app_has_and_a_higher_tier_may_say_it(tmp_path):
    profile = 'profiles: [{name: mine, match: {serial: NOVA0001}, apps: {retroarch: {raw: {retroarch.cfg: {cheevos_password: none}}}}}]\n'
    b = nova_bench(tmp_path, config=cheevos(cheevos_password="secret:never_asked_for") + profile)
    plan = b.step.plan(b.run, b.earlier)
    assert not any(PASSWORD in line for line in plan.lines) and plan.problems == []


def test_a_secret_that_cant_be_had_is_a_problem_and_the_other_keys_are_written(tmp_path):
    secrets(tmp_path, quoted=f'{MARK}"x', lines=f"{MARK}\nx")
    keys = {PASSWORD: "secret:gone", "cheevos_token": "secret:quoted", "webdav_password": "secret:lines", "quit_press_twice": False}
    b = nova_bench(tmp_path, config=cheevos(**keys))
    plan = b.step.plan(b.run, b.earlier)
    where = "retroarch: apps.retroarch.raw.retroarch.cfg"
    assert plan.failed and plan.problems == [
        f"{where}.cheevos_password: secrets.yaml has no gone",
        f"{where}.cheevos_token: a value in this file can't hold a double quote",
        f"{where}.webdav_password: a value on a line format can't hold a line break",
    ]
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert [Outcome(False, problem) for problem in plan.problems] == [each for each in outcomes if not each.ok]
    written = b.dev.remote_files[CFG_PATH]
    assert b'quit_press_twice = "false"\n' in written and b"cheevos_password" not in written and MARK.encode() not in written


def test_the_original_is_kept_without_its_secrets_and_the_file_itself_keeps_them(tmp_path):
    b = nova_bench(tmp_path)  # no secret in the config: the account was typed on the device
    stream = f'twitch_stream_key = "{THEIRS}"\nvideo_stream_url = "rtmp://live.twitch.tv/app/{THEIRS}"\n'  # RetroArch writes the key in both
    b.dev.remote_files[CFG_PATH] = CFG + f'cheevos_password = "{THEIRS}"\nmenu_driver = "ozone"\n{stream}'.encode()
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    emptied = b'cheevos_password = ""\nmenu_driver = "ozone"\ntwitch_stream_key = ""\nvideo_stream_url = ""\n'
    assert original_of(b, RETROARCH, CFG_PATH).read_bytes() == CFG + emptied
    assert f'cheevos_password = "{THEIRS}"\n'.encode() in b.dev.remote_files[CFG_PATH]


def test_originals_kept_before_are_emptied_once_an_override_of_a_core_and_an_app_not_wanted_now_included(tmp_path):
    b = nova_bench(tmp_path)
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    override = f"{RA_CONFIG}/mGBA/mGBA.cfg"
    psp = f"{STORAGE}/PSP/SYSTEM/ppsspp.ini"
    kept = {
        original_of(b, RETROARCH, CFG_PATH): f'cheevos_password = "{THEIRS}"\ncheevos_username = "{THEIRS}"\nx = "1"\n',
        original_of(b, RETROARCH, override): f'netplay_password = "{THEIRS}"\n',
        original_of(b, PPSSPP, psp): f"[Achievements]\nAchievementsToken = {THEIRS}\n[General]\nFirstRun = False\n",
        original_of(b, RETROARCH, f"{RA_CONFIG}/mGBA/gba.slangp"): "shaders = 1\n",
        original_of(b, "org.example.unknown", "/sdcard/x.ini"): "x = 1\n",
    }
    for path, text in kept.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    plan = b.step.plan(b.run, b.earlier)
    assert plan.changes and plan.lines == [
        "  empty            retroarch      2 secrets in the original kept of retroarch.cfg",
        "  empty            retroarch      1 secret in the original kept of mGBA.cfg",
        "  empty            ppsspp         1 secret in the original kept of ppsspp.ini",
    ]
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert outcomes[0] == Outcome(True, "retroarch: emptied 2 secrets in the original kept of retroarch.cfg") and all(each.ok for each in outcomes)
    now = [path.read_text(encoding="utf-8") for path in kept]
    assert now == [
        'cheevos_password = ""\ncheevos_username = ""\nx = "1"\n', 'netplay_password = ""\n',
        "[Achievements]\nAchievementsToken = \n[General]\nFirstRun = False\n", "shaders = 1\n", "x = 1\n",
    ]
    again = b.step.plan(b.run, b.earlier)
    assert again.lines == [] and not again.changes


def test_an_original_reap_cant_follow_is_a_note_and_stays(tmp_path):
    b = nova_bench(tmp_path)
    original = original_of(b, ESDE, ES_SETTINGS)
    original.parent.mkdir(parents=True)
    original.write_text(f"<root>{THEIRS}", encoding="utf-8")
    [note] = [note for note in b.step.plan(b.run, b.earlier).notes if "original" in note]
    assert note == f"esde: reap can't look for a secret in {original}: es_settings_xml: can't follow line 1"


def test_what_a_stopped_run_left_is_listed_and_goes_first_even_with_nothing_else_to_do(tmp_path):
    b = nova_bench(tmp_path)
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    b.dev.remote_files[f"{CFG_PATH}.reap-tmp"] = THEIRS.encode()
    mine, older, another = b.ws.staging("NOVA0001") / "tmpa", b.ws.var / "tmp" / "tmpb", b.ws.staging("OTHER1") / "tmpc"
    for path in (mine, older, another):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(THEIRS, encoding="utf-8")
    plan = b.step.plan(b.run, b.earlier)
    left = "a copy that a stopped run left"
    assert plan.changes and plan.lines == [
        f"  remove           reap           tmpa in var/tmp, {left}", f"  remove           reap           tmpb in var/tmp, {left}",
        f"  remove           retroarch      retroarch.cfg.reap-tmp, {left}",
    ]
    assert mine.exists() and f"{CFG_PATH}.reap-tmp" in b.dev.remote_files  # plan changes nothing
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert outcomes[-1] == Outcome(True, f"retroarch: removed retroarch.cfg.reap-tmp, {left}")
    assert not mine.exists() and not older.exists() and f"{CFG_PATH}.reap-tmp" not in b.dev.remote_files
    assert another.exists()  # another device's run may be using it now
    assert b.step.plan(b.run, b.earlier).lines == [] and left_on_computer(b.ws.var / "tmp", "NOVA0001") == []


def test_a_copy_left_beside_a_cores_file_is_found_too(tmp_path):
    b = nova_bench(tmp_path)
    core = f"{RA_CONFIG}/Snes9x/Snes9x.cfg"
    b.dev.remote_files[core] = f'netplay_password = "{THEIRS}"\n'.encode()
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    b.dev.remote_files[f"{core}.reap-tmp"] = b.dev.remote_files[core]
    plan = b.step.plan(b.run, b.earlier)
    assert plan.changes and plan.lines == ["  remove           retroarch      Snes9x.cfg.reap-tmp, a copy that a stopped run left"]
    b.step.apply(b.run, plan, b.earlier)
    assert f"{core}.reap-tmp" not in b.dev.remote_files and not b.step.plan(b.run, b.earlier).changes


def test_a_leftover_the_device_wont_remove_fails_and_the_rest_goes_on_unless_the_device_is_lost(tmp_path):
    b = nova_bench(tmp_path)
    b.dev.remote_files[f"{CFG_PATH}.reap-tmp"] = b"x"
    plan = b.step.plan(b.run, b.earlier)
    refusals = [DeviceError("refused")]

    def remove(command):
        if refusals:
            raise refusals[0]
        b.dev.remote_files.pop(f"{CFG_PATH}.reap-tmp", None)
        return ""

    def alive(command):
        """The probe: the device answers, and refuses nothing more."""
        refusals.clear()
        return ""

    b.dev.on("rm -rf ", remove)
    b.dev.on("true", alive)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert not outcomes[0].ok and outcomes[0].message.endswith("a copy that a stopped run left: refused")
    assert outcomes[-1].ok and outcomes[-1].message.startswith("retroarch: wrote")

    def gone(command):
        raise DeviceError("gone")

    c = nova_bench(tmp_path / "lost")
    c.dev.remote_files[f"{CFG_PATH}.reap-tmp"] = b"x"
    plan = c.step.plan(c.run, c.earlier)
    for command in ("rm -rf ", "true"):
        c.dev.on(command, gone)
    lost = c.step.apply(c.run, plan, c.earlier)
    assert [each.ok for each in lost] == [False, False] and lost[1].message == f"retroarch: {NOT_ATTEMPTED}"


def test_one_look_up_serves_every_device_and_both_halves_of_an_apply(tmp_path):
    count = tmp_path / "asked"
    asks = f"open({str(count)!r}, 'a').write('x'); print('v')"
    command = f"command:{shlex.quote(sys.executable)} -c {shlex.quote(asks)}"
    step = SettingsStep()
    for name in ("one", "two"):
        b = nova_bench(tmp_path / name, config=cheevos(cheevos_password=command))
        step.apply(b.run, step.plan(b.run, b.earlier), b.earlier)
        assert b'cheevos_password = "v"\n' in b.dev.remote_files[CFG_PATH]
    assert count.read_text() == "x"


def test_a_private_key_reap_can_only_note_asks_for_no_secret(tmp_path):
    keys = {"ra_token": "secret:gone", "firmware_settings_nickname": "secret:gone"}
    config = "apps: {melonds: {install: true, raw: {me.magnum.melonds_preferences.xml: %s}}}\n" % json.dumps(keys)
    b = melonds_bench(tmp_path, config)
    [problem] = b.step.plan(b.run, b.earlier).problems
    assert "firmware_settings_nickname: there is no secrets.yaml" in problem
    assert any("ra_token" in note for note in b.step.plan(b.run, b.earlier).notes)
    quiet = melonds_bench(tmp_path / "none", config.replace('"ra_token": "secret:gone"', '"ra_token": "none"'))
    assert not any("ra_token" in note for note in quiet.step.plan(quiet.run, quiet.earlier).notes)  # `none`: nothing to say of it


def test_an_app_that_isnt_on_the_device_looks_nothing_up(tmp_path):
    config = SNES + raw("esde", "es_settings.xml", {"ScraperPasswordScreenScraper": "secret:gone"})
    b = nova_bench(tmp_path, config=config)
    assert b.step.plan(b.run, b.earlier).problems == []


# --- the whole command line: nothing it prints, writes or sends holds a secret -----------------------------------------------------------


ES = f'''<?xml version="1.0"?>
<string name="ScraperUsernameScreenScraper" value="{THEIRS}" />
<string name="ScraperPasswordScreenScraper" value="{THEIRS}" />
<string name="ScraperRegion" value="eu" />
'''
KEYS = {"ScraperUsernameScreenScraper": "secret:name", "ScraperPasswordScreenScraper": "env:REAP_TEST_PASSWORD", "ScraperRegion": "us"}


class Handheld(InstallingDevice):
    """ES-DE set up on a made-up handheld, with an account typed in it."""

    def __init__(self):
        super().__init__(props=device_props(**{"ro.serialno": "HAND0001"}))
        self.on("dumpsys activity permissions", lambda command: "  * UID 10001 holds:\n" + "".join(
            f"    UriPermission{{1a {TREE}primary%3A{folder} [user 0]}}\n" for folder in ("ES-DE", "ROMs")))
        self.remote_files.update({ES_SETTINGS: ES.encode(), f"{STORAGE}/ROMs/.nomedia": b""})


def workspace(folder, keys, **named):
    (folder / "extra-apks").mkdir(parents=True)
    (folder / "extra-apks" / "esde.apk").write_bytes(make_apk(ESDE, 1, target_sdk=34, permissions=((MANAGE, None),)))
    (folder / "config.yaml").write_text("apps: {obtainium: {install: false}, esde: {raw: {es_settings.xml: %s}}}\n" % json.dumps(keys), encoding="utf-8")
    secrets(folder, **named)
    return folder


def account(folder, parts, **named):
    """A workspace that names the account alone: `parts` by name, each where its value is."""
    workspace(folder, {}, **named)
    (folder / "config.yaml").write_text(
        f"accounts: {{screenscraper: {json.dumps(parts)}}}\napps: {{obtainium: {{install: false}}, esde: {{install: true}}}}\n", encoding="utf-8")
    return folder


def reap(folder, dev, *args):
    """A command's exit code and all it printed, tracebacks of a crash included."""
    web = FakeWeb({
        **NET,
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": "v1", "assets": [{"name": "obtainium-emulation-pack-v1.json", "browser_download_url": "https://dl.example/p.json"}]}),
        "https://dl.example/p.json": json.dumps({"apps": [], "settings": {}}),
    })
    out = io.StringIO()
    code = cli.main(["--workspace", str(folder), *args], adb=FakeAdb([dev]), http=web, out=out, err=out)
    return code, out.getvalue()


def leaks(folder, dev, *printed):
    """Where either secret shows, of everything printed, every file reap wrote on the computer and every command the device was sent."""
    seen = {f"printed {number}": text.encode() for number, text in enumerate(printed)}
    seen |= {str(path): path.read_bytes() for path in (folder / "var").rglob("*") if path.is_file()}
    seen |= {f"command {command}": command.encode() for command in dev.commands} | {f"pushed {path}": path.encode() for path in dev.pushed}
    return [where for where, data in seen.items() if MARK.encode() in data or THEIRS.encode() in data]


def test_a_secret_shows_nowhere_on_its_way_to_the_app(tmp_path, monkeypatch):
    folder, dev = workspace(tmp_path / "ws", KEYS, name=MARK), Handheld()
    monkeypatch.setenv("REAP_TEST_PASSWORD", f"{MARK}<&>")
    assert reap(folder, dev, "apply", "--yes")[0] == 0  # installs ES-DE and sets it up in one go: its files are there
    dev.remote_files[ES_SETTINGS] = ES.encode()  # an account typed in on the device since
    shown = reap(folder, dev, "config", "show")
    planned_, asked = reap(folder, dev, "plan"), reap(folder, dev, "by-hand")
    applied, again = reap(folder, dev, "apply", "--yes"), reap(folder, dev, "plan")
    doctor = reap(folder, dev, "doctor")
    assert "secret:name" in shown[1] and "env:REAP_TEST_PASSWORD" in shown[1]
    for name in ("Username", "Password"):
        assert f"Scraper{name}ScreenScraper   (another) -> (secret)   (apps.esde.raw)" in planned_[1]
    assert applied[0] == 0 and "esde: wrote 3 keys in es_settings.xml" in applied[1] and again[0] == 0
    written = dev.remote_files[ES_SETTINGS].decode()
    assert f'ScreenScraper" value="{MARK}&lt;&amp;&gt;"' in written and THEIRS not in written
    assert "ok    secrets: 2 named in your config; 1 in" in doctor[1]
    assert (folder / "var/devices/HAND0001/originals" / ESDE / ES_SETTINGS.lstrip("/")).is_file()
    assert leaks(folder, dev, *(each[1] for each in (shown, planned_, asked, applied, again, doctor))) == []
    assert not [path for path in dev.remote_files if path.endswith(".reap-tmp")] and not list((folder / "var/tmp").iterdir())


def test_an_account_shows_nowhere_on_its_way_to_the_app_and_then_is_quiet(tmp_path, monkeypatch):
    folder, dev = account(tmp_path / "ws", {"username": "secret:name", "password": "env:REAP_TEST_PASSWORD"}, name=f"{MARK}name"), Handheld()
    monkeypatch.setenv("REAP_TEST_PASSWORD", f"{MARK}<&>")
    assert reap(folder, dev, "apply", "--yes")[0] == 0
    dev.remote_files[ES_SETTINGS] = ES.encode()  # an account typed in on the device since
    said = [reap(folder, dev, *args) for args in (["config", "show"], ["plan"], ["by-hand"], ["apply", "--yes"], ["plan"], ["doctor"])]
    shown, planned_, _asked, applied, again, doctor = said
    assert "accounts.screenscraper.username" in shown[1] and "secret:name" in shown[1] and "env:REAP_TEST_PASSWORD" in shown[1]
    for name in ("Username", "Password"):
        assert f"Scraper{name}ScreenScraper   (another) -> (secret)   (accounts.screenscraper)" in planned_[1]
    assert applied[0] == 0 and "esde: wrote 2 keys in es_settings.xml" in applied[1] and again[0] == 0 and "Scraper" not in again[1]
    written = dev.remote_files[ES_SETTINGS].decode()
    assert f'value="{MARK}name"' in written and f'value="{MARK}&lt;&amp;&gt;"' in written and THEIRS not in written
    assert "ok    secrets: 2 named in your config; 1 in" in doctor[1]
    original = (folder / "var/devices/HAND0001/originals" / ESDE / ES_SETTINGS.lstrip("/")).read_text()
    assert original == ES.replace(THEIRS, "")
    assert leaks(folder, dev, *(text for _code, text in said)) == []


def breaking(monkeypatch, dev, folder, what):
    """One thing gone wrong, each at a point where a secret is at hand."""
    def fails(command):
        raise DeviceError(f"{command.split()[0]}: no")

    if what == "cp":
        dev.on("cp ", fails)
    elif what == "rm":
        dev.on("rm -f ", fails)
    elif what == "push":
        monkeypatch.setattr(dev, "push", lambda local, remote: fails("push"))
    elif what == "a file changed by something else":
        dev.on("cp ", lambda command: dev.remote_files.update({ES_SETTINGS: ES.encode()}) or "")
    elif what == "a line reap can't follow":
        dev.remote_files[ES_SETTINGS] = ES.replace('ScreenScraper" value="', 'ScreenScraper" worth="').encode()
    elif what == "config.yaml":
        (folder / "config.yaml").write_text(f"apps: {{esde: {{raw: {{es_settings.xml: {{ScraperPasswordScreenScraper: *{MARK}}}}}}}}}\n", encoding="utf-8")
    elif what == "a value in config.yaml":
        workspace(folder / "x", {**KEYS, "ScraperPasswordScreenScraper": MARK})
        (folder / "x" / "config.yaml").replace(folder / "config.yaml")
    elif what == "secrets.yaml":
        (folder / "secrets.yaml").write_text(f"name: {MARK}: x\n", encoding="utf-8")
    elif what == "a line break":
        secrets(folder, name=f"{MARK}\n{MARK}")
    elif what == "git":
        subprocess.run(["git", "init", "-q", str(folder)], check=True)


@pytest.mark.parametrize("how", ["raw", "account"])
@pytest.mark.parametrize("what", [
    "cp", "rm", "push", "a file changed by something else", "a line reap can't follow", "config.yaml", "a value in config.yaml", "secrets.yaml",
    "a line break", "git",
])
def test_a_secret_shows_nowhere_when_something_goes_wrong(tmp_path, monkeypatch, what, how):
    if how == "account":
        folder = account(tmp_path / "ws", {"username": "secret:name", "password": "env:REAP_TEST_PASSWORD"}, name=MARK)
    else:
        folder = workspace(tmp_path / "ws", KEYS, name=MARK)
    dev = Handheld()
    monkeypatch.setenv("REAP_TEST_PASSWORD", MARK)
    reap(folder, dev, "apply", "--yes")
    dev.remote_files[ES_SETTINGS] = ES.encode()
    breaking(monkeypatch, dev, folder, what)
    said = [reap(folder, dev, *args) for args in (["plan"], ["apply", "--yes"], ["by-hand"], ["config", "show"], ["doctor"])]
    assert said[1][0] == 1  # the apply failed, so the case is the one it means to be
    assert leaks(folder, dev, *(text for _code, text in said)) == []


@pytest.mark.parametrize("form", ["secret:name", "env:REAP_TEST_PASSWORD", "command"])
def test_obtainiums_token_shows_nowhere(tmp_path, monkeypatch, form):
    folder, dev = workspace(tmp_path / "ws", KEYS, name=MARK), Handheld()
    dev.packages["dev.imranr.obtainium"] = 1
    monkeypatch.setenv("REAP_TEST_PASSWORD", MARK)
    if form == "command":
        form = f"command:{shlex.quote(sys.executable)} -c {shlex.quote('import yaml; print(yaml.safe_load(open(%r))[%r])' % (str(folder / 'secrets.yaml'), 'name'))}"
    with open(folder / "config.yaml", "a", encoding="utf-8") as config:
        config.write(f"obtainium: {{github_token: {json.dumps(form)}}}\n")
    said = [reap(folder, dev, *args) for args in (["plan"], ["apply", "--yes"], ["by-hand"], ["config", "show"], ["doctor"])]
    assert [code for code, _text in said] == [2, 0, 0, 0, 0], said
    assert all(TOKEN_WAITS in text for _code, text in said[:2]) and form in said[3][1] and f"obtainium.github_token: {form}: " in said[4][1]
    assert leaks(folder, dev, *(text for _code, text in said)) == []
