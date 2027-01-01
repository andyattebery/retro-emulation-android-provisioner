from dataclasses import replace
import datetime
import io
import json
import re
import shutil
import types
from dataclasses import replace

import pytest

from reap.appdata import (
    Alternative, Build, CoreFrame, Facts, Place, Native, Reviewed, Scan, Key, Source, StoredScan, System, data_dir, dump_model, load_core, load_folders,
    load_mapping, load_model, load_stored, place_item, key_item, save_model, save_stored,
)
from reap.appdata import load_shaders, resolve_preset
from reap.errors import ScanError
from reap.net import Http
from reap.pack.fetch import PACK_API
from reap.scan import models
from reap.scan.apps.native import Frame, PerGame, Read, Stated
from reap.scan.cli import NOT_READ, main
from reap.scan.coreoptions import Family, Options, Structs, Unset
from reap.scan.cores import Spec
from reap.scan.release import highest_tag
from tests.fakenet import FakeWeb, Page
from tests.fakes import FakeAdb, FakeDevice
from tests.test_scan_builtcore import buildbot
from tests.test_scan_shaderpack import CHAIN as SHADER_PACK, apk as shader_apk, web as shader_web
from tests.test_scan_display import NOVA_DISPLAY
from tests.test_scan_models import NOVA_DUMPSYS, NOVA_PRESSES, RETRO_CAPTURES, XBOX_CAPTURES, Nova, answers, press

URL = "https://example.invalid/app.git"


def scan_settings_txt(tree):
    keys, where = [], {}
    for number, line in enumerate(tree.read("settings.txt").splitlines(), 1):
        key, kind = line.split("=")
        keys.append(Key("app.cfg", (key,), kind))
        where[key_item("app.cfg", (key,))] = f"settings.txt:{number}"
    if not keys:
        raise ScanError("settings.txt: no keys found")
    places = {"app.cfg": Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "app.cfg"),))}
    where[place_item("app.cfg")] = "Paths.java:1"
    where.update({"build": "build.gradle:1", "version": "VERSION:1"})
    return Scan(Facts(Build("com.example.app", None, 30), tree.read("VERSION").strip(), places, None, tuple(keys)), where)


FAKE = types.SimpleNamespace(SOURCE=URL, newest=lambda cache: highest_tag(cache, URL, r"v(\d+)"), scan=scan_settings_txt)
V1 = {"settings.txt": "speed=int\nturbo=bool\n", "VERSION": "1.0\n"}
V2 = {"settings.txt": "speed=int\nvsync=bool\n", "VERSION": "2.0\n"}


class FakeCache:
    """Each tag's commit is "<tag>-commit", so two tags' short ids differ; `releases` maps a tag to its files."""

    def __init__(self, releases):
        self.releases = releases

    def tags(self, url):
        return {tag: f"{tag}-commit" for tag in self.releases}

    def fetch(self, url, ref, commit):
        """Like GitCache.fetch: `commit` must be the one `tags` listed for `ref`."""
        if self.tags(url).get(ref.removeprefix("refs/tags/")) != commit:
            raise ScanError(f"{ref} moved between listing and fetching")
        return commit

    def read(self, url, commit, path):
        return self.releases[commit.removesuffix("-commit")].get(path)

    def paths(self, url, commit, prefix=""):
        return sorted(path for path in self.releases[commit.removesuffix("-commit")] if path.startswith(prefix))

    def fetch_files(self, url, commit, paths):
        pass


def run(tmp_path, cache, *argv, scanner=FAKE):
    out, err = io.StringIO(), io.StringIO()
    code = main(
        ["--workspace", str(tmp_path), *argv], out=out, err=err, cache=cache, scanners={"app": scanner}, data=tmp_path / "data"
    )
    return code, out.getvalue(), err.getvalue()


def apps_dir(tmp_path):
    return tmp_path / "data" / "apps"


def test_scan_with_no_stored_scan_asks_for_accept(tmp_path):
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan")
    assert code == 0
    assert "app v1 (v1-comm) against no stored scan" in out
    assert "No stored scan yet: 2 keys in 1 place. Accept to store them." in out


def test_accept_stores_the_scan_and_reviewed(tmp_path):
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    assert code == 0
    assert "app: accepted v1 (v1-comm): 2 keys in 1 place" in out
    stored = load_stored(apps_dir(tmp_path), "app")
    assert (stored.source.release, stored.source.commit, stored.facts.version) == ("v1", "v1-commit", "1.0")
    assert load_mapping(apps_dir(tmp_path), "app").reviewed == Reviewed("v1", "v1-commit", "1.0")


def test_a_scanner_is_told_the_release_it_reads(tmp_path):
    told = []

    def scan(tree):
        told.append(tree.release)
        return scan_settings_txt(tree)

    scanner = types.SimpleNamespace(SOURCE=URL, newest=FAKE.newest, scan=scan)
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app", scanner=scanner)
    run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "scan", "app", scanner=scanner)
    run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "scan", "app", "--reviewed", scanner=scanner)
    assert told == ["v1", "v2", "v1"]


def test_a_new_release_reports_new_and_gone(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    code, out, _err = run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "scan")
    assert code == 0
    assert "  New (1):\n    key app.cfg vsync (settings.txt:2)" in out
    assert "  Gone (1):\n    key app.cfg turbo (was in v1)" in out
    assert 'version: "1.0" -> "2.0" (VERSION:1)' in out


def test_accept_refuses_while_a_used_key_is_gone(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    mapping = apps_dir(tmp_path) / "app.yaml"
    mapping.write_text(
        mapping.read_text(encoding="utf-8").replace(
            "settings: {}", "settings:\n  hotkeys.menu: {route: file, file: app.cfg, key: [turbo], encoder: keycode}"
        ),
        encoding="utf-8",
    )
    before = mapping.read_bytes()
    code, out, _err = run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "accept", "app")
    assert code == 1
    assert "Broken (1):" in out
    assert "app: not accepted while anything is Broken" in out
    assert load_stored(apps_dir(tmp_path), "app").source.release == "v1"
    assert mapping.read_bytes() == before


def test_accept_with_no_stored_scan_refuses_a_used_key_the_scan_lacks(tmp_path):
    apps = apps_dir(tmp_path)
    apps.mkdir(parents=True)
    (apps / "app.yaml").write_text("settings:\n  hotkeys.menu: {route: file, file: app.cfg, key: [turbo], encoder: keycode}\n", encoding="utf-8")
    code, out, _err = run(tmp_path, FakeCache({"v2": V2}), "apps", "scan")
    assert code == 1
    assert "  Broken (1):\n    key app.cfg turbo (not in v2): a mapping uses it" in out
    assert "Accept to store them" not in out
    code, out, _err = run(tmp_path, FakeCache({"v2": V2}), "apps", "accept", "app")
    assert code == 1
    assert "  Broken (1):\n    key app.cfg turbo (not in v2): a mapping uses it" in out
    assert "app: not accepted while anything is Broken" in out
    assert not (apps / "app.scan.json").exists()


def test_accept_again_replaces_a_stored_scan_in_another_format(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    path = apps_dir(tmp_path) / "app.scan.json"
    path.write_text(path.read_text(encoding="utf-8").replace('"format": 5,', '"format": 4,'), encoding="utf-8")
    code, _out, err = run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "scan")
    assert code == 1
    assert err.startswith("reap-scan: error: ")
    assert re.search(r"format 4.*accept the app again", err)
    code, out, err = run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "accept", "app")
    assert code == 0
    assert "app: the stored scan can't be read" in err
    assert "app: accepted v2 (v2-comm): 2 keys in 1 place" in out
    assert load_stored(apps_dir(tmp_path), "app").source.release == "v2"


def test_accept_writes_nothing_when_the_mapping_cant_take_reviewed(tmp_path):
    apps = apps_dir(tmp_path)
    apps.mkdir(parents=True)
    mapping = apps / "app.yaml"
    mapping.write_text("reviewed:\n  release: v0\n  commit: v0-commit\n  version: '0.9'\nsettings: {}\n", encoding="utf-8")
    before = mapping.read_bytes()
    code, _out, err = run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    assert code == 1
    assert "keep reviewed on one line" in err
    assert mapping.read_bytes() == before
    assert not (apps / "app.scan.json").exists()


def test_a_missing_file_is_a_scanner_problem_not_everything_gone(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    code, out, _err = run(tmp_path, FakeCache({"v1": V1, "v2": {"VERSION": "2.0\n"}}), "apps", "scan")
    assert code == 1
    assert "Scanner problem (1):" in out
    assert "settings.txt isn't in" in out
    assert "Gone" not in out


def test_a_scan_with_no_keys_is_a_scanner_problem_not_everything_gone(tmp_path):
    def no_keys(read):
        places = {"app.cfg": Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "app.cfg"),))}
        return Scan(Facts(Build("com.example.app", None, 30), read("VERSION").strip(), places, None, ()))

    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    keyless = types.SimpleNamespace(SOURCE=URL, newest=FAKE.newest, scan=no_keys)
    code, out, _err = run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "scan", scanner=keyless)
    assert code == 1
    assert "  Scanner problem (1):\n    app's scanner found no keys" in out
    assert "Gone" not in out


def test_a_value_outside_the_schema_is_a_scanner_problem(tmp_path):
    code, out, _err = run(tmp_path, FakeCache({"v1": {**V1, "settings.txt": "speed=integer\n"}}), "apps", "scan")
    assert code == 1
    assert "Scanner problem (1):" in out
    assert "type must be one of" in out


def test_reviewed_scan_reproduces(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan", "app", "--reviewed")
    assert code == 0
    assert "app v1: reproduces the stored scan" in out


def test_reviewed_scan_that_differs_fails(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    changed = {"v1": {**V1, "settings.txt": "speed=int\nturbo=int\n"}}
    code, out, _err = run(tmp_path, FakeCache(changed), "apps", "scan", "app", "--reviewed")
    assert code == 1
    assert "doesn't reproduce the stored scan" in out
    assert '-    {"file": "app.cfg", "key": ["turbo"], "type": "bool"}' in out


def test_a_moved_tag_is_reported(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")

    class MovedTag(FakeCache):
        def tags(self, url):
            return {"v1": "elsewhere-commit"}

    code, out, _err = run(tmp_path, MovedTag({"v1": V1}), "apps", "scan", "app", "--reviewed")
    assert code == 1
    assert "tag v1 now points at elsewhe, not the reviewed v1-comm" in out


def test_outside_a_source_checkout_is_an_error(tmp_path):
    out, err = io.StringIO(), io.StringIO()
    code = main(["--repo", str(tmp_path), "apps", "scan"], out=out, err=err, cache=FakeCache({"v1": V1}), scanners={"app": FAKE})
    assert code == 1
    assert "no reap source checkout" in err.getvalue()


def test_an_unknown_app_is_an_error(tmp_path):
    code, _out, err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan", "nope")
    assert code == 1
    assert "reap-scan: error: unknown app nope; scanners exist for: app" in err


# --- reap-scan models ----------------------------------------------------------------------------------


@pytest.fixture
def no_waiting(monkeypatch):
    monkeypatch.setattr(models, "sleep", lambda seconds: None)


def model_data(tmp_path):
    data = tmp_path / "data"
    data.mkdir(exist_ok=True)
    shutil.copy(data_dir() / "profiles.yaml", data / "profiles.yaml")
    return data


def run_models(tmp_path, *argv, nova=None, ask=None):
    out, err = io.StringIO(), io.StringIO()
    nova = nova or Nova(XBOX_CAPTURES + RETRO_CAPTURES)
    code = main(
        ["--workspace", str(tmp_path / "ws"), "models", *argv],
        out=out, err=err, data=model_data(tmp_path), adb=FakeAdb([nova.dev]), ask=ask or answers(nova), clock=lambda: "2026-10-19",
    )
    return code, out.getvalue(), err.getvalue()


def probes(tmp_path):
    return tmp_path / "ws" / "var" / "probes"


def test_models_probe_writes_a_session_and_compares(tmp_path, no_waiting):
    code, out, err = run_models(tmp_path, "probe")
    folder = probes(tmp_path) / "rp-nova-2026-10-19"
    assert (code, err) == (0, "")
    assert (folder / "facts.json").exists() and (folder / "raw" / "01-getprop.txt").exists()
    assert (folder / "warnings.txt").read_text(encoding="utf-8") == ""
    assert out.endswith(f"wrote {folder}\nno stored facts for rp-nova; accept would store them\n")


def test_models_accept_stores_the_latest_session(tmp_path, no_waiting):
    run_models(tmp_path, "probe")
    code, out, err = run_models(tmp_path, "accept", "rp-nova")
    assert (code, err) == (0, "")
    session = load_model(probes(tmp_path) / "rp-nova-2026-10-19", "facts")
    assert load_model(tmp_path / "data" / "models", "rp-nova") == session
    assert f"rp-nova: accepted {probes(tmp_path) / 'rp-nova-2026-10-19'}/facts.json" in out
    code, out, _err = run_models(tmp_path, "probe")
    assert code == 0 and out.endswith(f"wrote {probes(tmp_path) / 'rp-nova-2026-10-19'}\n")  # nothing changed


def test_models_accept_refuses_a_session_for_another_profile(tmp_path, no_waiting):
    run_models(tmp_path, "probe")
    (probes(tmp_path) / "rp-nova-2026-10-19").rename(probes(tmp_path) / "thor-2026-10-19")
    code, _out, err = run_models(tmp_path, "accept", "thor")
    assert code == 1
    assert f"{probes(tmp_path) / 'thor-2026-10-19'}/facts.json is for rp-nova, not thor" in err
    assert not (tmp_path / "data" / "models").exists()


def test_models_accept_refuses_a_session_file_edited_by_hand(tmp_path, no_waiting):
    run_models(tmp_path, "probe")
    facts = probes(tmp_path) / "rp-nova-2026-10-19" / "facts.json"
    facts.write_text(facts.read_text(encoding="utf-8").replace('"labels": "nintendo"', '"labels":  "nintendo"'), encoding="utf-8")
    code, _out, err = run_models(tmp_path, "accept", "rp-nova")
    assert code == 1
    assert f"{facts} isn't what the probe wrote; delete it and probe again (not exactly what accept writes, so it was edited by hand)" in err
    assert "accept it again" not in err
    facts.unlink()
    code, _out, err = run_models(tmp_path, "accept", "rp-nova")
    assert code == 1 and f"{facts.parent} has no facts.json; probe again" in err


def test_models_accept_refuses_a_session_from_another_model(tmp_path, no_waiting):
    code, out, _err = run_models(tmp_path, "probe", nova=Nova(XBOX_CAPTURES + RETRO_CAPTURES, model="Thor"))  # slugs to thor
    assert code == 0
    assert "warning: no built-in profile matches Thor; nothing to accept into" in out
    assert "no stored facts for thor" not in out  # not compared with thor's facts
    code, _out, err = run_models(tmp_path, "accept", "thor")
    assert code == 1
    assert f"{probes(tmp_path) / 'thor-2026-10-19'}/facts.json is for model Thor, not thor's AYN Thor" in err
    assert not (tmp_path / "data" / "models").exists()


def test_models_probe_on_an_unknown_model_writes_a_session_but_names_no_profile(tmp_path, no_waiting):
    nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES, model="Retroid Pocket 9")
    code, out, _err = run_models(tmp_path, "probe", nova=nova)
    assert code == 0
    assert (probes(tmp_path) / "retroid-pocket-9-2026-10-19" / "facts.json").exists()
    assert "warning: no built-in profile matches Retroid Pocket 9; nothing to accept into" in out
    assert "accept would store them" not in out
    code, _out, err = run_models(tmp_path, "accept", "retroid-pocket-9")
    assert code == 1
    assert "no built-in profile named retroid-pocket-9; add one first" in err


def test_models_accept_takes_a_profile_name_and_lists_them_for_a_model_string(tmp_path, capsys):
    code, _out, err = run_models(tmp_path, "accept", "Retroid Pocket Nova")
    assert code == 1
    profiles = "thor (AYN Thor), rp5 (Retroid Pocket 5), rp-nova (Retroid Pocket Nova), pocket-dmg (Pocket DMG)"
    assert f"reap-scan: error: no built-in profile named Retroid Pocket Nova; add one first, or name one of: {profiles}\n" in err
    with pytest.raises(SystemExit):
        main(["models", "accept", "--help"])
    assert "usage: reap-scan models accept [-h] PROFILE" in capsys.readouterr().out


def test_a_refused_probe_writes_what_it_read_beside_that_days_session(tmp_path, no_waiting):
    run_models(tmp_path, "probe")
    good = load_model(probes(tmp_path) / "rp-nova-2026-10-19", "facts")
    code, _out, err = run_models(tmp_path, "probe", nova=Nova([], dumpsys=NOVA_DUMPSYS))
    refused = probes(tmp_path) / "rp-nova-2026-10-19-refused"
    assert code == 1
    assert f"reap-scan: error: dumpsys input has no block for /dev/input/event6; what it read is in {refused / 'raw'}" in err
    assert sorted(p.name for p in refused.iterdir()) == ["raw"]
    assert sorted(p.name for p in (refused / "raw").iterdir()) == ["01-getprop.txt", "02-dumpsys-display.txt", "03-input-devices.txt", "04-dumpsys-input.txt"]
    code, _out, err = run_models(tmp_path, "accept", "rp-nova")
    assert (code, err) == (0, "")
    assert load_model(tmp_path / "data" / "models", "rp-nova") == good


def test_an_abort_mid_probe_restores_the_switch_and_keeps_what_it_read(tmp_path, no_waiting):
    nova = Nova(XBOX_CAPTURES + [KeyboardInterrupt()] + RETRO_CAPTURES[1:])  # Ctrl-C at the first capture after the probe's own put
    code, _out, err = run_models(tmp_path, "probe", nova=nova)
    aborted = probes(tmp_path) / "rp-nova-2026-10-19-aborted"
    assert code == 1
    assert "settings put system flip_button_layout 0" in nova.dev.commands
    assert nova.dev.commands[-2:] == ["settings put system flip_button_layout 1", "cmd notification cancel reap-probe"]
    assert f"reap-scan: the probe was stopped; what it read is in {aborted / 'raw'}\n" in err
    assert sorted(p.name for p in probes(tmp_path).iterdir()) == ["rp-nova-2026-10-19-aborted"]
    assert sorted(p.name for p in aborted.iterdir()) == ["raw"] and (aborted / "raw" / "37-xbox-right_stick_right.txt").exists()
    code, _out, err = run_models(tmp_path, "accept", "rp-nova")
    assert code == 1 and f"no probe session for rp-nova under {probes(tmp_path)}" in err


def test_a_stop_before_the_model_is_read_writes_nothing(tmp_path):
    nova = Nova([])

    def interrupted(command):
        raise KeyboardInterrupt

    nova.dev.on("getprop", interrupted)
    code, _out, err = run_models(tmp_path, "probe", nova=nova)
    assert code == 1 and "reap-scan: the probe was stopped; nothing was written\n" in err
    assert not probes(tmp_path).exists()


def test_models_probe_picks_a_device_with_d(tmp_path, no_waiting):
    nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES)
    out, err = io.StringIO(), io.StringIO()
    two = FakeAdb([nova.dev, FakeDevice("OTHER")])
    argv = ["--workspace", str(tmp_path / "ws"), "models", "probe"]
    kwargs = dict(out=out, err=err, data=model_data(tmp_path), adb=two, ask=answers(nova), clock=lambda: "2026-10-19")
    assert main(argv, **kwargs) == 1
    assert "reap-scan: error: several devices are connected; pick one with -d: FAKE1, OTHER" in err.getvalue()
    assert main([*argv, "-d", "FAKE1"], **kwargs) == 0


def test_models_probe_slots_presses_only_those_and_needs_stored_facts(tmp_path, no_waiting):
    code, _out, err = run_models(tmp_path, "probe", "--slots", "l2,r2")
    assert code == 1 and "--slots needs the other slots from today's session or the stored facts, and neither has them for Retroid Pocket Nova" in err
    run_models(tmp_path, "probe")
    run_models(tmp_path, "accept", "rp-nova")
    both = "0001 0139 00000001\n0003 0009 000000ff\n0000 0000 00000000\n0001 0139 00000000\n0003 0009 00000000\n0000 0000 00000000\n"
    nova = Nova([NOVA_PRESSES["l2"], both] * 2)
    code, out, err = run_models(tmp_path, "probe", "--slots", "l2,r2", nova=nova)
    assert (code, err) == (0, "")
    assert "Changed controller.arrangements.xbox.slots.r2: {axis: 22, sign: +} -> {key: 105, axis: 22, sign: +}" in out
    assert len(nova.dev.streams) == 4
    code, _out, err = run_models(tmp_path, "probe", "--slots", "r2,r9")
    assert code == 1 and "--slots: unknown slot r9; the slots are north, south," in err


def test_models_probe_screen_then_accept_changes_only_the_screen(tmp_path, no_waiting):
    models_dir = tmp_path / "data" / "models"
    run_models(tmp_path, "probe")
    run_models(tmp_path, "accept", "rp-nova")
    before = load_model(models_dir, "rp-nova")
    save_model(models_dir, replace(before, screen=None))
    nova = Nova([])
    code, out, err = run_models(tmp_path, "probe", "--screen", nova=nova)
    assert (code, err) == (0, "") and nova.dev.commands == ["getprop", "dumpsys display"]
    assert out.splitlines()[-1] == "New screen.screens.Built-in Screen: {held: [1280, 960], panel: [960, 1280], rates: [60, 120]}"
    code, _out, err = run_models(tmp_path, "accept", "rp-nova")
    assert (code, err) == (0, "") and load_model(models_dir, "rp-nova") == before


def test_a_probe_of_a_part_goes_on_with_that_days_session(tmp_path, no_waiting):
    # a model's first full probe, with one press wrong and the handheld upright: both are put right with nothing pressed twice
    upright = NOVA_DISPLAY.replace("real 1280 x 960", "real 960 x 1280").replace("rotation 3,", "rotation 0,")
    run_models(tmp_path, "probe", nova=Nova([press(999), *XBOX_CAPTURES[1:], *RETRO_CAPTURES], display=upright))
    folder = probes(tmp_path) / "rp-nova-2026-10-19"
    first, raw = load_model(folder, "facts"), {path.name for path in (folder / "raw").iterdir()}
    warned = (folder / "warnings.txt").read_text(encoding="utf-8")
    last = max(int(name[:2]) for name in raw if name[:2].isdigit())
    code, out, err = run_models(tmp_path, "probe", "--screen", nova=Nova([]))
    assert (code, err) == (0, "") and "warning" not in out  # the first probe's aren't this one's
    assert out.startswith("what isn't probed comes from today's session\n")
    assert {path.name for path in (folder / "raw").iterdir()} == raw | {f"{last + 1}-getprop.txt", f"{last + 2}-dumpsys-display.txt"}
    assert len(warned.splitlines()) == 2 and (folder / "warnings.txt").read_text(encoding="utf-8") == warned
    run_models(tmp_path, "probe", "--slots", "north", nova=Nova([NOVA_PRESSES["north"]] * 2))
    run_models(tmp_path, "accept", "rp-nova")
    stored = load_model(tmp_path / "data" / "models", "rp-nova")
    assert stored.screen.screens[0].held == (1280, 960)
    for name, arrangement in stored.controller.arrangements.items():
        assert arrangement.slots["north"] is not None
        assert {**arrangement.slots, "north": None} == {**first.controller.arrangements[name].slots, "north": None}


def test_models_accept_refuses_a_session_whose_blocks_are_two_models(tmp_path, no_waiting):
    run_models(tmp_path, "probe")
    folder = probes(tmp_path) / "rp-nova-2026-10-19"
    facts = load_model(folder, "facts")
    other = replace(facts, screen=replace(facts.screen, probed=replace(facts.screen.probed, model="AYN Thor")))
    (folder / "facts.json").write_text(dump_model(other), encoding="utf-8")
    code, _out, err = run_models(tmp_path, "accept", "rp-nova")
    assert code == 1 and "facts.json is for model AYN Thor, not rp-nova's Retroid Pocket Nova" in err


# --- reap-scan folders ---------------------------------------------------------------------------------


LAYOUT = {"format": 6, "label": "ES-DE", "reviewed": {"release": "v3.5.0", "commits": {}}, "roms": "{dst}/ROMs/{dir}",
          "systems": {"nintendo_snes": {"rom_dirs": ["snes"]}, "sony_playstation": {"rom_dirs": ["psx"]}}}


def write_defaults(tmp_path, systems):
    data = tmp_path / "data"
    data.mkdir(exist_ok=True)
    (data / "defaults.yaml").write_text("systems:\n" + "".join(f"  {s}: {{enabled: false}}\n" for s in systems), encoding="utf-8")


def write_json(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def store_frontend(tmp_path, app, folders):
    """A stored scan for `app` listing a system for each of `folders`, or no systems when `folders` is None."""
    systems = None if folders is None else {folder: System(folder) for folder in folders}
    facts = Facts(Build("org.example.frontend", None, 30), "1.0", {}, None, (), systems)
    save_stored(apps_dir(tmp_path), StoredScan(app, Source(URL, "v1", "v1-commit"), facts))


def test_folders_import_writes_the_table(tmp_path):
    write_defaults(tmp_path, ["nintendo_snes", "sony_playstation"]); layout = write_json(tmp_path / "esde.json", LAYOUT)
    code, out, err = run(tmp_path, FakeCache({}), "folders", "import", str(layout))
    assert code == 0 and out == f"folders: imported 2 systems from {layout} (ES-DE, reviewed v3.5.0)\n"
    assert load_folders(tmp_path / "data").folders == {"nintendo_snes": "snes", "sony_playstation": "psx"}


def test_folders_import_records_the_layout_and_its_reviewed(tmp_path):
    write_defaults(tmp_path, ["nintendo_snes", "sony_playstation"]); layout = write_json(tmp_path / "esde.json", LAYOUT)
    run(tmp_path, FakeCache({}), "folders", "import", str(layout))
    table = load_folders(tmp_path / "data")
    assert (table.layout, table.reviewed) == ("esde", {"release": "v3.5.0", "commits": {}})


def test_folders_import_refuses_a_system_set_that_differs(tmp_path):
    write_defaults(tmp_path, ["nintendo_snes", "sony_playstation", "sega_cd"])
    layout = write_json(tmp_path / "esde.json", {**LAYOUT, "systems": {**LAYOUT["systems"], "atari_2600": {"rom_dirs": ["atari2600"]}}})
    code, out, err = run(tmp_path, FakeCache({}), "folders", "import", str(layout))
    assert code == 1 and "missing sega_cd" in err and "extra atari_2600" in err and not (tmp_path / "data" / "folders.json").exists()


def test_folders_import_refuses_two_rom_dirs(tmp_path):
    write_defaults(tmp_path, ["nintendo_snes", "sony_playstation"])
    layout = write_json(tmp_path / "esde.json", {**LAYOUT, "systems": {**LAYOUT["systems"], "nintendo_snes": {"rom_dirs": ["snes", "sfc"]}}})
    code, out, err = run(tmp_path, FakeCache({}), "folders", "import", str(layout))
    assert code == 1 and "systems.nintendo_snes: rom_dirs" in err and not (tmp_path / "data" / "folders.json").exists()


@pytest.mark.parametrize("layout, message", [
    ("{", "not readable JSON"),
    ([], "expected a JSON object, not a list"),
    ({k: v for k, v in LAYOUT.items() if k not in ("label", "reviewed")}, "needs label, reviewed"),
    ({**LAYOUT, "label": ""}, "label: expected non-empty text, not ''"),
    ({**LAYOUT, "reviewed": {"commits": {}}}, "reviewed: expected a map holding release as text"),
    ({**LAYOUT, "systems": []}, "systems: expected a map, not []"),
    ({**LAYOUT, "systems": {**LAYOUT["systems"], "nintendo_snes": "snes"}}, "systems.nintendo_snes: expected a map, not 'snes'"),
    ({**LAYOUT, "systems": {**LAYOUT["systems"], "nintendo_snes": {"rom_dirs": "snes"}}}, "systems.nintendo_snes: rom_dirs is a list of one folder, not 'snes'"),
    ({**LAYOUT, "systems": {**LAYOUT["systems"], "nintendo_snes": {"rom_dirs": [1]}}}, "systems.nintendo_snes: rom_dirs is a list of one folder, not [1]"),
    ({**LAYOUT, "systems": {**LAYOUT["systems"], "nintendo_snes": {}}}, "systems.nintendo_snes: rom_dirs is a list of one folder, not None"),
    ({**LAYOUT, "systems": {**LAYOUT["systems"], "nintendo_snes": {"rom_dirs": ["roms/snes"]}}}, "folders: nintendo_snes: roms/snes is one folder, with no /"),
], ids=["not-json", "a-list", "no-label-or-reviewed", "empty-label", "no-release", "systems-a-list", "entry-not-a-map",
        "rom-dirs-text", "rom-dirs-a-number", "no-rom-dirs", "a-slash"])
def test_folders_import_refuses_a_layout_it_cant_read(tmp_path, layout, message):
    write_defaults(tmp_path, ["nintendo_snes", "sony_playstation"])
    path = tmp_path / "esde.json"
    path.write_text(layout if isinstance(layout, str) else json.dumps(layout), encoding="utf-8")
    code, out, err = run(tmp_path, FakeCache({}), "folders", "import", str(path))
    assert code == 1 and f"reap-scan: error: {path}: {message}" in err and not (tmp_path / "data" / "folders.json").exists()


def test_folders_import_refuses_a_folder_the_frontend_doesnt_list(tmp_path):
    write_defaults(tmp_path, ["nintendo_snes", "sony_playstation"]); layout = write_json(tmp_path / "esde.json", LAYOUT)
    store_frontend(tmp_path, "esde", ["snes"])
    code, out, err = run(tmp_path, FakeCache({}), "folders", "import", str(layout))
    assert code == 1 and "sony_playstation: psx isn't a system of esde" in err and "nintendo_snes" not in err
    assert not (tmp_path / "data" / "folders.json").exists()


def test_folders_import_checks_against_the_frontend_named(tmp_path):
    write_defaults(tmp_path, ["nintendo_snes", "sony_playstation"]); layout = write_json(tmp_path / "esde.json", LAYOUT)
    store_frontend(tmp_path, "esde", ["snes"])
    store_frontend(tmp_path, "pegasus", ["snes", "psx", "gb"])
    code, out, err = run(tmp_path, FakeCache({}), "folders", "import", str(layout), "--frontend", "pegasus")
    assert (code, err) == (0, "") and load_folders(tmp_path / "data").folders == {"nintendo_snes": "snes", "sony_playstation": "psx"}


def test_folders_import_refuses_a_frontend_whose_scan_lists_no_systems(tmp_path):
    write_defaults(tmp_path, ["nintendo_snes", "sony_playstation"]); layout = write_json(tmp_path / "esde.json", LAYOUT)
    store_frontend(tmp_path, "retroarch", None)
    code, out, err = run(tmp_path, FakeCache({}), "folders", "import", str(layout), "--frontend", "retroarch")
    assert code == 1 and "retroarch's stored scan lists no systems" in err and not (tmp_path / "data" / "folders.json").exists()


# --- reap-scan cores -----------------------------------------------------------------------------------


class BranchCache:
    """A core's source at each branch's head, whose commit is "<branch>-head"; `heads` maps a branch to its files.
    FakeCache's fetch and read take a tag's ref and commit, never a branch's, so the cores get a cache of their own."""

    def __init__(self, heads):
        self.heads = heads

    def branch(self, url, name):
        return f"{name}-head"

    def fetch(self, url, ref, commit):
        """Like GitCache.fetch for a branch: `commit` must be the head `branch` gave for `ref`."""
        if not ref.startswith("refs/heads/") or commit != self.branch(url, ref.removeprefix("refs/heads/")):
            raise ScanError(f"{ref} isn't a branch head this cache holds at {commit}")
        return commit

    def committed(self, url, commit):
        assert commit in {f"{head}-head" for head in self.heads}
        return datetime.datetime(2026, 12, 20, tzinfo=datetime.timezone.utc)

    def fetch_files(self, url, commit, paths):
        """Nothing to bring: read has every file."""

    def lines_holding(self, url, commit, texts, endings, prefix=""):
        return [(path, line) for path in self.paths(url, commit, prefix) if path.startswith(prefix) and path.endswith(endings) for line in self.read(url, commit, path).split("\n") if any(text in line for text in texts)]

    def paths(self, url, commit, prefix=""):
        return sorted(self.heads[commit.removesuffix("-head")])

    def read(self, url, commit, path):
        return self.heads[commit.removesuffix("-head")].get(path)


CORE = Spec("https://example.invalid/app-libretro.git", "master", "libretro.c")  # its options are read by no reader
UNREAD = f"  {NOT_READ}\n"


def core_source(name):
    return {"libretro.c": f'void retro_get_system_info(struct retro_system_info *info)\n{{\n   info->library_name = "{name}";\n}}\n'}


def run_cores(tmp_path, cache, *argv, spec=CORE, web=None):
    """`web` is the buildbot; without one, a request to it fails the test."""
    out, err = io.StringIO(), io.StringIO()
    code = main(["--workspace", str(tmp_path), "cores", *argv], out=out, err=err, cache=cache, specs={"app": spec}, data=tmp_path / "data", http=Http(transport=web or FakeWeb({})))
    return code, out.getvalue(), err.getvalue()


def test_cores_scan_reports_no_stored_facts_then_accept_stores_them_then_scan_says_no_change(tmp_path):
    cache = BranchCache({"master": core_source("App")})
    code, out, _err = run_cores(tmp_path, cache, "scan", "app")
    assert code == 0
    assert out == 'app master (master-) against no stored facts\n  No stored facts yet: library_name "App". Accept to store it.\n' + UNREAD
    code, out, _err = run_cores(tmp_path, cache, "accept", "app")
    assert code == 0 and out.startswith("app: accepted master (")
    assert out == 'app: accepted master (master-): library_name "App"\n' + UNREAD
    stored = load_core(tmp_path / "data" / "cores", "app")
    assert (stored.library_name, stored.source.repository, stored.source.branch, stored.source.commit) == (
        "App", CORE.repository, "master", "master-head"
    )
    code, out, _err = run_cores(tmp_path, cache, "scan")
    assert code == 0 and out.endswith("against the stored facts (master-)\n  No change.\n" + UNREAD)


def test_cores_scan_reports_a_scanner_problem_and_fails(tmp_path):
    code, out, _err = run_cores(tmp_path, BranchCache({"master": {"libretro.c": "int main(void) { return 0; }\n"}}), "scan")
    assert code == 1
    assert "app master (master-) against no stored facts\n  Scanner problem (1):\n    libretro.c: " in out
    code, _out, err = run_cores(tmp_path, BranchCache({"master": {}}), "accept", "app")
    assert code == 1 and "reap-scan: error: libretro.c isn't in" in err
    assert not (tmp_path / "data" / "cores").exists()


def test_cores_accept_replaces_a_hand_edited_file_and_scan_refuses_it(tmp_path):
    run_cores(tmp_path, BranchCache({"master": core_source("App")}), "accept", "app")
    path = tmp_path / "data" / "cores" / "app.scan.json"
    path.write_text(path.read_text(encoding="utf-8").replace(", ", ","), encoding="utf-8")
    code, _out, err = run_cores(tmp_path, BranchCache({"master": core_source("App")}), "scan")
    assert code == 1 and err.startswith("reap-scan: error: ") and "accept the core again" in err
    code, out, err = run_cores(tmp_path, BranchCache({"master": core_source("App")}), "accept", "app")
    assert code == 0 and load_core(tmp_path / "data" / "cores", "app").library_name == "App"
    assert err.startswith("app: the stored facts can't be read, so they're replaced as if there were none: ") and "edited by hand" in err
    _code, _out, err = run_cores(tmp_path, BranchCache({"master": core_source("App")}), "accept", "app")
    assert err == ""  # a readable file is replaced without a word


DRAWS = replace(CORE, native={
    "arcade": PerGame((("video.c", "vis_w;"),)),
    "gb": Frame(Read("video.c", r"^#define W (\d+)$"), Read("video.c", r"^#define H (\d+)$"), Stated(160 / 144, (("video.c", "aspect = W / H;"),))),
})


def drawing(width, aspect="W / H", name="App"):
    return BranchCache({"master": {**core_source(name), "video.c": f"#define W {width}\n#define H 144\naspect = {aspect};\nbase = vis_w;\n"}})


def test_cores_scan_and_accept_carry_the_frames(tmp_path):
    code, out, _err = run_cores(tmp_path, drawing(160), "scan", spec=DRAWS)
    assert code == 0 and out.endswith('  No stored facts yet: library_name "App", with 2 systems. Accept to store them.\n' + UNREAD)
    code, out, _err = run_cores(tmp_path, drawing(160), "accept", "app", spec=DRAWS)
    assert code == 0 and out == 'app: accepted master (master-): library_name "App", with 2 systems\n' + UNREAD
    assert load_core(tmp_path / "data" / "cores", "app").native == {"arcade": CoreFrame(), "gb": CoreFrame(Native((160, 144), 1.111))}
    code, out, _err = run_cores(tmp_path, drawing(160), "scan", spec=DRAWS)
    assert code == 0 and out.endswith("  No change.\n" + UNREAD)


def test_cores_scan_reports_a_changed_size_and_a_line_that_matches_nothing(tmp_path):
    run_cores(tmp_path, drawing(160), "accept", "app", spec=DRAWS)
    code, out, _err = run_cores(tmp_path, drawing(240), "scan", spec=DRAWS)
    assert code == 0  # a change isn't Broken
    assert "  Changed (1):\n    native gb: size [160, 144] -> [240, 144] (video.c:1, video.c:2, video.c:3)" in out
    code, out, _err = run_cores(tmp_path, drawing(160, aspect="4.0 / 3.0"), "scan", spec=DRAWS)
    assert code == 1 and "  Scanner problem (1):\n    video.c: 'aspect = W / H;', which gb aspect rests on, matches nothing" in out
    code, _out, err = run_cores(tmp_path, drawing(160, aspect="4.0 / 3.0"), "accept", "app", spec=DRAWS)
    assert code == 1 and "which gb aspect rests on" in err
    assert load_core(tmp_path / "data" / "cores", "app").native["gb"].native == Native((160, 144), 1.111)  # the stored facts stand


def test_cores_scan_reports_a_changed_library_name_beside_a_frame_it_cant_read(tmp_path):
    now = drawing(240, aspect="4.0 / 3.0", name="App2")
    problem = (
        "  Scanner problem (1):\n"
        "    video.c: 'aspect = W / H;', which gb aspect rests on, matches nothing: read how the source works it out now, and fix its Frame or PerGame\n"
    )
    code, out, _err = run_cores(tmp_path, now, "scan", spec=DRAWS)
    assert code == 1 and out == "app master (master-) against no stored facts\n" + problem + UNREAD
    run_cores(tmp_path, drawing(160), "accept", "app", spec=DRAWS)
    code, out, _err = run_cores(tmp_path, now, "scan", spec=DRAWS)
    assert code == 1 and out == (
        "app master (master-) against the stored facts (master-)\n" + problem + "  Changed (1):\n"
        '    library_name: "App" -> "App2" (libretro.c:3)\n'  # and nothing of the width, which changed too
        + UNREAD
    )
    code, _out, err = run_cores(tmp_path, now, "accept", "app", spec=DRAWS)
    assert code == 1 and "which gb aspect rests on" in err and load_core(tmp_path / "data" / "cores", "app").library_name == "App"


def with_options(*keys, name="App", default="off"):
    """core_source's core, with an options file that declares `keys`."""
    rows = "".join(f'{{ "{key}", "Label", NULL, NULL, NULL, NULL, {{ {{ "off", NULL }}, {{ "on", NULL }} }}, "{default}" }},\n' for key in keys)
    return BranchCache({"master": {**core_source(name), "options.h": (
        f"struct retro_core_option_v2_definition defs[] = {{\n{rows}{{ NULL }},\n}};\nenviron_cb(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2, &defs);\n"
    )}})


BUILT = b"\0app_a\0app_b\0"


def test_cores_scan_and_accept_carry_the_options(tmp_path):
    spec = replace(CORE, options=Options("options.h"))
    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_b"), "accept", "app", spec=spec, web=buildbot(BUILT))
    assert code == 0 and out == 'app: accepted master (master-): library_name "App", with 2 options\n'
    assert sorted(load_core(tmp_path / "data" / "cores", "app").options) == ["app_a", "app_b"]
    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_b"), "scan", spec=spec, web=buildbot(BUILT))
    assert code == 0 and out.endswith("(master-)\n  No change.\n")
    code, out, _err = run_cores(tmp_path, with_options("app_a", default="on"), "scan", spec=spec, web=buildbot(BUILT))
    assert code == 0  # a change isn't Broken
    assert out.endswith('  Gone (1):\n    option app_b (was "Label")\n  Changed (1):\n    option app_a: default "off" -> "on" (options.h:2)\n')


def test_a_frame_read_at_an_options_default_stops_the_scan_once_the_default_is_another(tmp_path):
    frame = Frame(*(Stated(value, (("libretro.c", "library_name = "),)) for value in (160, 144, 160 / 144)), at={"app_a": "off"})
    spec = replace(CORE, options=Options("options.h"), native={"gb": frame})
    code, _out, _err = run_cores(tmp_path, with_options("app_a"), "accept", "app", spec=spec, web=buildbot(BUILT))
    accepted = load_core(tmp_path / "data" / "cores", "app")
    assert code == 0 and accepted.native == {"gb": CoreFrame(Native((160, 144), 1.111), {"app_a": "off"})}
    now = with_options("app_a", default="on")
    wider = replace(spec, native={"gb": replace(frame, width=Stated(320, frame.width.rests_on))})
    code, out, _err = run_cores(tmp_path, now, "scan", spec=wider, web=buildbot(BUILT))
    said = 'the size app draws gb at is the one with app_a at "off", and its default is "on" now (options.h:2)'
    assert code == 1 and said in out and '  Changed (1):\n    option app_a: default "off" -> "on"' in out
    assert "native gb" not in out  # nothing of the frame, which would show as another size
    code, _out, err = run_cores(tmp_path, now, "accept", "app", spec=spec, web=buildbot(BUILT))
    assert code == 1 and said in err and load_core(tmp_path / "data" / "cores", "app") == accepted
    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_a"), "scan", spec=spec, web=buildbot(BUILT))
    assert code == 1 and "the size" not in out and "native" not in out  # the options can't be read: the frame is compared, with none


def test_an_option_reaps_data_uses_and_a_release_takes_away_is_broken_and_never_accepted(tmp_path):
    frame = Frame(*(Stated(value, (("libretro.c", "library_name = "),)) for value in (160, 144, 160 / 144)), at={"app_a": "off"})
    spec = replace(CORE, options=Options("options.h"), native={"gb": frame})
    data = tmp_path / "data"
    run_cores(tmp_path, with_options("app_a", "app_b"), "accept", "app", spec=spec, web=buildbot(BUILT))
    accepted = load_core(data / "cores", "app")
    shutil.copy(data_dir() / "settings.json", data / "settings.json")
    (data / "cores" / "app.yaml").write_text("settings: {display.filter: {option: app_b, values: {nearest: 'off', bilinear: 'on'}}}\n", encoding="utf-8")
    (data / "defaults.yaml").write_text("cores: {app: {options: {app_b: off}}, other: {options: {x: y}}}\nsystems: {gb: {options: {b_other: x}}}\n", encoding="utf-8")
    (data / "profiles.yaml").write_text("profiles:\n  - name: nova\n    match: {model: N}\n    systems: {gb: {options: {app_b: on}}}\n", encoding="utf-8")
    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_b"), "scan", spec=spec, web=buildbot(BUILT))
    assert code == 0 and out.endswith("  No change.\n")
    now = with_options("app_c")
    code, out, _err = run_cores(tmp_path, now, "scan", spec=spec, web=buildbot(b"\0app_c\0"))
    assert code == 1 and (
        "  Broken (4):\n"
        "    app.yaml: settings.display.filter: the core has no option app_b (did you mean `app_c`?)\n"
        "    cores.app.options: app_b is gone\n"
        "    profile nova: systems.gb.options: app_b is gone\n"
        '    the size app draws gb at is the one with app_a at "off", and the core has no such option now: read the size again'
    ) in out
    assert "  Gone (2):" in out and "Scanner problem" not in out and "native gb" not in out
    code, out, _err = run_cores(tmp_path, now, "accept", "app", spec=spec, web=buildbot(b"\0app_c\0"))
    assert code == 1 and "  Broken (4):" in out and out.endswith("app: not accepted while anything is Broken\n")
    assert load_core(data / "cores", "app") == accepted


def test_a_core_that_puts_its_list_together_is_read_by_the_reader_for_it(tmp_path):
    source = (
        'static struct retro_core_option_v2_definition opt = { "app_a", "Label", NULL, NULL, NULL, NULL, { { "off", NULL }, { "on", NULL } }, "off" };\n'
        "void build(void)\n{\nadd(&opt);\nsend(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2, &list);\n}\n"
    )
    cache = BranchCache({"master": {**core_source("App"), "options.c": source}})
    how = Structs("build", r"add \( & (?P<struct>\w+) \)", ("list",), (("options.c", "^send"),))
    code, out, _err = run_cores(tmp_path, cache, "accept", "app", spec=replace(CORE, options=Options("options.c", assembled=how)), web=buildbot(BUILT))
    assert code == 0 and out == 'app: accepted master (master-): library_name "App", with 1 option\n'


def test_accept_stores_the_keys_the_core_makes_as_it_runs(tmp_path):
    spec = replace(CORE, options=Options("options.h", families={"app_dip_*": Family("each switch", (("options.h", "^environ_cb"),))}))
    run_cores(tmp_path, with_options("app_a", "app_b"), "accept", "app", spec=spec, web=buildbot(BUILT))
    assert load_core(tmp_path / "data" / "cores", "app").made_keys == {"app_dip_*": "each switch"}
    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_b"), "scan", spec=spec, web=buildbot(BUILT))
    assert code == 0 and out.endswith("(master-)\n  No change.\n")


def test_options_that_cant_be_read_stop_accept_and_leave_the_rest_of_the_report(tmp_path):
    spec = replace(CORE, options=Options("options.h"))
    run_cores(tmp_path, with_options("app_a"), "accept", "app", spec=spec, web=buildbot(BUILT))
    now = with_options("app_a", "app_a", name="App2")
    code, out, _err = run_cores(tmp_path, now, "scan", spec=spec)
    assert code == 1 and "  Scanner problem (1):\n    options.h:3: app_a is declared twice" in out and 'library_name: "App" -> "App2"' in out
    code, _out, err = run_cores(tmp_path, now, "accept", "app", spec=spec)
    assert code == 1 and "app_a is declared twice" in err and load_core(tmp_path / "data" / "cores", "app").library_name == "App"


def test_an_option_the_built_core_lacks_stops_the_scan_and_accept(tmp_path):
    spec = replace(CORE, options=Options("options.h"), build="app_gles3")
    web = buildbot(b"\0app_a\0", build="app_gles3")
    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_b", name="App2"), "scan", spec=spec, web=web)
    assert code == 1 and "  Scanner problem (1):\n    1 option not in the built core app_gles3 (2026-12-25): app_b (options.h:3). The core doesn't hold master-, the commit read, and it names the one it was built from" in out
    assert (tmp_path / "var" / "sources" / "cores").is_dir()
    code, _out, err = run_cores(tmp_path, with_options("app_a", "app_b"), "accept", "app", spec=spec, web=web)
    assert code == 1 and "reap-scan: error: 1 option not in the built core app_gles3" in err and not (tmp_path / "data" / "cores").exists()
    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_b"), "scan", spec=replace(spec, names_commit=False), web=web)
    assert code == 1 and "The core names no commit, and the one read was made on 2026-12-20" in out
    # and so does a core that can't be had: the options are then checked by nothing
    down = FakeWeb({url: Page(status=503) for url in web.pages})
    code, out, _err = run_cores(tmp_path, with_options("app_a"), "scan", spec=spec, web=down)
    assert code == 1 and "couldn't check the options against the built core: could not read the core index" in out
    code, _out, err = run_cores(tmp_path, with_options("app_a"), "accept", "app", spec=spec, web=down)
    assert code == 1 and "couldn't check the options against the built core" in err and not (tmp_path / "data" / "cores").exists()


def test_a_left_out_option_the_built_core_holds_is_noted_by_scan_and_accept(tmp_path):
    cache = with_options("app_a")
    cache.heads["master"]["options.h"] = cache.heads["master"]["options.h"].replace("{ NULL },", '#ifdef PSP\n{ "app_b", "Label", NULL, NULL, NULL, NULL, { { "off", NULL }, { "on", NULL } }, "off" },\n#endif\n{ NULL },')
    cache.heads["master"]["Android.mk"] = "\n"
    spec = replace(CORE, options=Options("options.h", flags={"PSP": Unset(("Android.mk",))}))
    code, out, _err = run_cores(tmp_path, cache, "accept", "app", spec=spec, web=buildbot(BUILT))
    accepted, note = out.splitlines()
    assert code == 0 and accepted.endswith("with 1 option") and "holds the name: app_b (options.h:4)" in note
    code, out, _err = run_cores(tmp_path, cache, "scan", spec=spec, web=buildbot(BUILT))
    assert code == 0 and out.endswith(f"  No change.\n{note}\n")


def test_an_unknown_core_is_an_error(tmp_path):
    code, _out, err = run_cores(tmp_path, BranchCache({}), "scan", "nope")
    assert code == 1
    assert "reap-scan: error: unknown core nope; Specs exist for: app" in err


# reap-scan shaders

def shader_data(tmp_path):
    data = tmp_path / "data"
    data.mkdir(exist_ok=True)
    (data / "defaults.yaml").write_text('apps:\n  retroarch: {pack_id: "487343354", package: com.retroarch.aarch64}\n', encoding="utf-8")
    return data


def run_shaders(tmp_path, *argv, http=None):
    out, err = io.StringIO(), io.StringIO()
    code = main(["--workspace", str(tmp_path), "shaders", *argv], out=out, err=err, data=shader_data(tmp_path), http=http)
    return code, out.getvalue(), err.getvalue()


def test_shaders_scan_then_accept_then_no_change(tmp_path):
    pack = shader_apk(tmp_path, SHADER_PACK)
    code, out, _err = run_shaders(tmp_path, "scan", "--apk", str(pack))
    assert code == 0 and "No stored facts yet: 3 presets (0 unusable), 2 values files, 1 shader file, 2 parameters." in out
    assert not (tmp_path / "data" / "shaders").exists()
    code, out, _err = run_shaders(tmp_path, "accept", "--apk", str(pack))
    assert code == 0
    assert out == "retroarch shaders: accepted 1.22.2_GIT (build 1763607214): 3 presets (0 unusable), 2 values files, 1 shader file, 2 parameters\n"
    assert resolve_preset(load_shaders(tmp_path / "data" / "shaders", "retroarch"), "top").values == {"sat": 1.5, "warpY": 0.1}
    code, out, _err = run_shaders(tmp_path, "scan", "--apk", str(pack))
    assert code == 0 and out.splitlines()[1:] == ["  No change."]


def test_shaders_scan_reports_a_changed_pack(tmp_path):
    run_shaders(tmp_path, "accept", "--apk", str(shader_apk(tmp_path, SHADER_PACK)))
    newer = shader_apk(tmp_path, {**SHADER_PACK, "crt/mid.slangp": '#reference "one.slangp"\nsat = "1.35"\n'}, version_code=1771000000, name="new.apk")
    code, out, _err = run_shaders(tmp_path, "scan", "--apk", str(newer))
    assert code == 0  # a change isn't Broken
    assert "  Changed (2):" in out and "    preset crt/mid: values (sat)" in out


def test_the_shader_scan_calls_a_built_in_name_broken(tmp_path):
    data = shader_data(tmp_path)
    with (data / "defaults.yaml").open("a", encoding="utf-8") as defaults:
        defaults.write("shaders:\n  crt: {presets: [top], parameters: {sat: 1.0}}\n  old: {presets: [crt/gone]}\n  two: {presets: [top, crt/later]}\n")
    (data / "profiles.yaml").write_text(
        "profiles:\n  - name: nova\n    match: {model: N}\n    shaders: {crt: {parameters: {profile: 2.0}}}\n", encoding="utf-8")
    out, err = io.StringIO(), io.StringIO()
    argv = ["--workspace", str(tmp_path), "shaders", "accept", "--apk", str(shader_apk(tmp_path, SHADER_PACK))]
    code = main(argv, out=out, err=err, data=data)
    assert code == 1 and not (data / "shaders").exists()  # never accepted while a built-in look is Broken
    report = out.getvalue()
    assert "  Broken (3):" in report
    assert "    shaders.two: preset crt/later is gone" in report  # every preset of a look counts, not its first
    assert "    shaders.crt: top doesn't declare profile" in report  # the model profile's id counts for the name
    assert "    shaders.old: preset crt/gone is gone" in report


def test_shaders_accept_refuses_an_apk_of_another_package(tmp_path):
    other = shader_apk(tmp_path, SHADER_PACK, package="com.retroarch", name="other.apk")
    code, out, _err = run_shaders(tmp_path, "accept", "--apk", str(other))
    assert code == 1
    assert "other.apk is com.retroarch, not reap's RetroArch, com.retroarch.aarch64" in out
    assert "not accepted while a scanner problem is open or anything is Broken" in out
    assert not (tmp_path / "data" / "shaders").exists()


def test_a_shader_scanner_problem_stops_accept_and_fails_scan(tmp_path):
    odd = shader_apk(tmp_path, {**SHADER_PACK, "crt/odd.slangp": "sat = 1\n"})
    for action in ("scan", "accept"):
        code, out, _err = run_shaders(tmp_path, action, "--apk", str(odd))
        assert code == 1 and "  Scanner problem (1):" in out and "crt/odd.slangp: it has no #reference line and no shaders line" in out
    assert not (tmp_path / "data" / "shaders").exists()


def test_shaders_accept_replaces_a_stored_file_it_cant_read(tmp_path):
    pack = shader_apk(tmp_path, SHADER_PACK)
    run_shaders(tmp_path, "accept", "--apk", str(pack))
    stored = tmp_path / "data" / "shaders" / "retroarch.json"
    stored.write_text(stored.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    code, _out, err = run_shaders(tmp_path, "scan", "--apk", str(pack))
    assert code == 1 and "edited by hand" in err
    code, _out, err = run_shaders(tmp_path, "accept", "--apk", str(pack))
    assert code == 0 and "the stored facts can't be read, so they're replaced" in err
    assert load_shaders(tmp_path / "data" / "shaders", "retroarch") is not None


def test_shaders_scan_without_an_apk_downloads_the_packs(tmp_path):
    body = shader_apk(tmp_path, SHADER_PACK).read_bytes()
    net = shader_web(body)
    code, out, _err = run_shaders(tmp_path, "scan", http=Http(transport=net))
    assert code == 0 and "No stored facts yet: 3 presets" in out
    assert len(list((tmp_path / "var" / "sources" / "apks").glob("*.apk"))) == 1
    assert (tmp_path / "var" / "cache" / "packs" / "v9.0.0" / "pack.json").exists()


def test_shaders_scan_says_when_the_apk_cant_be_fetched(tmp_path):
    code, out, _err = run_shaders(tmp_path, "scan", http=Http(transport=FakeWeb({f"{PACK_API}/releases/latest": Page(status=500)})))
    assert code == 1 and "retroarch shaders: couldn't fetch its APK:" in out and "HTTP 500" in out
