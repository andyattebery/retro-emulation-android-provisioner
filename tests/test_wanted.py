import json
from pathlib import Path

import pytest

from reap.config.builtin import load_builtin
from reap.install.wanted import Problem, wanted_apps
from reap.pack.model import Pack, parse_pack


def pack_with(*ids):
    apps = [{"id": i, "url": f"https://github.com/o/{i}", "name": i, "overrideSource": "GitHub",
             "preferredApkIndex": 0, "additionalSettings": json.dumps({"sortMethodChoice": "date"})} for i in ids]
    return parse_pack({"apps": apps}, "v7.19.0")


def values():
    return {
        "systems": {
            "nintendo_snes": {"enabled": True, "emulator": "retroarch", "core": "snes9x"},
            "nintendo_nes": {"enabled": True, "emulator": "retroarch", "core": "mesen"},
            "sony_playstation_portable": {"enabled": True, "emulator": "ppsspp"},
            "nintendo_ds": {"enabled": False, "emulator": "melonds"},
        },
        "apps": {
            "retroarch": {"pack_id": "487343354", "package": "com.retroarch.aarch64", "install": False, "hold": False},
            "ppsspp": {"pack_id": "org.ppsspp.ppsspp", "install": False, "hold": True},
            "melonds": {"pack_id": "me.magnum.melonds", "install": False, "hold": False},
            "syncthing": {"pack_id": "com.github.catfriend1.syncthingfork", "install": True, "hold": False},
            "obtainium": {"package": "dev.imranr.obtainium", "install": True, "hold": False,
                          "source": {"url": "https://github.com/ImranR98/Obtainium", "overrideSource": "GitHub",
                                     "additionalSettings": {"sortMethodChoice": "date"}}},
        },
        "obtainium": {"import": True},
    }


def test_enabled_systems_install_flags_extras_then_obtainium(tmp_path):
    extra = tmp_path / "extra-apks"
    extra.mkdir()
    (extra / "ES-DE.apk").write_bytes(b"x")
    (extra / "notes.txt").write_text("ignored")
    wants, problems = wanted_apps(values(), pack_with("487343354", "org.ppsspp.ppsspp", "com.github.catfriend1.syncthingfork"), extra)
    assert problems == []
    assert [(w.key, w.kind) for w in wants] == [
        ("retroarch", "pack"), ("ppsspp", "pack"), ("syncthing", "pack"), ("ES-DE.apk", "extra"), ("obtainium", "source"),
    ]
    assert wants[0].expected_package == "com.retroarch.aarch64"
    assert wants[1].hold is True and wants[1].expected_package == "org.ppsspp.ppsspp"


def test_extra_apks_are_top_level_apk_files_in_any_case_by_name(tmp_path):
    extra = tmp_path / "extra-apks"
    (extra / "sub").mkdir(parents=True)
    (extra / "dir.apk").mkdir()
    for name in ("a.apk", "X.APK", "._a.apk", ".hidden.apk", "sub/d.apk"):
        (extra / name).write_bytes(b"x")
    wants, problems = wanted_apps(values(), pack_with("487343354", "org.ppsspp.ppsspp", "com.github.catfriend1.syncthingfork"), extra)
    assert problems == []
    assert [(w.key, w.path) for w in wants if w.kind == "extra"] == [("a.apk", extra / "a.apk"), ("X.APK", extra / "X.APK")]


@pytest.mark.parametrize("call", ["iterdir", "is_file"])  # is_file: a folder that can be read but not searched
def test_an_unreadable_extra_apks_folder_is_a_problem(tmp_path, monkeypatch, call):
    extra = tmp_path / "extra-apks"
    extra.mkdir()
    (extra / "a.apk").write_bytes(b"x")

    def denied(self, *args, **kwargs):
        raise PermissionError(13, "Permission denied", str(self))

    monkeypatch.setattr(Path, call, denied)
    wants, problems = wanted_apps(values(), pack_with("487343354", "org.ppsspp.ppsspp", "com.github.catfriend1.syncthingfork"), extra)
    assert problems == [Problem(f"{extra}: can't list the extra APKs (Permission denied)")]
    assert [w.key for w in wants] == ["retroarch", "ppsspp", "syncthing", "obtainium"]


def test_obtainium_is_left_out_when_its_install_is_off(tmp_path):
    v = values()
    v["apps"]["obtainium"]["install"] = False
    wants, _ = wanted_apps(v, pack_with("487343354", "org.ppsspp.ppsspp", "com.github.catfriend1.syncthingfork"), tmp_path / "none")
    assert "obtainium" not in [w.key for w in wants]


def test_the_built_in_defaults_want_obtainium_and_nothing_else(tmp_path):
    defaults = load_builtin().defaults
    assert defaults["apps"]["obtainium"]["install"] is True
    wants, problems = wanted_apps(defaults, Pack("v7.19.0", ()), tmp_path / "none")
    assert problems == []
    assert [(w.key, w.kind) for w in wants] == [("obtainium", "source")]


def test_an_app_with_only_a_package_is_left_to_the_extras(tmp_path):
    v = values()
    v["apps"]["esde"] = {"package": "org.es_de.frontend", "install": True, "hold": False}
    wants, problems = wanted_apps(v, pack_with("487343354", "org.ppsspp.ppsspp", "com.github.catfriend1.syncthingfork"), tmp_path / "none")
    assert problems == []  # the extras' packages are known only once the apps step has read the files
    assert "esde" not in [w.key for w in wants]


def test_an_app_missing_from_the_pack_is_a_problem(tmp_path):
    wants, problems = wanted_apps(values(), pack_with("487343354", "com.github.catfriend1.syncthingfork"), tmp_path / "none")
    assert problems == [Problem("ppsspp: pack v7.19.0 has no entry org.ppsspp.ppsspp", "ppsspp")]
    assert "ppsspp" not in [w.key for w in wants]
