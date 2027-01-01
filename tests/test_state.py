import json

from reap import state as state_module
from reap.state import DeviceState, OptionsRecord


def test_settings_records_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(state_module, "now", lambda: "2026-10-20T20:00:00+00:00")
    path = tmp_path / "S1" / "state.json"
    path.parent.mkdir()
    path.write_text(json.dumps({"pack": None, "apps": {}, "cores": {}, "retroarch": {}, "obtainium_import": None}))
    state = DeviceState.load(path)  # a file from before the two sections gets them
    assert (state.listed("melonds"), state.places_found("ppsspp"), state.settings_first_install("melonds")) == ({}, {}, None)
    state.record_listed("melonds", "controls.layout", "A on the south button", "2026-10-19 12:00:00")
    state.record_listed("melonds", "folders.roms", "pick /storage/emulated/0/ROMs as melonds's roms folder", "2026-10-19 12:00:00")
    assert state.listed("melonds") == {
        "controls.layout": "A on the south button",
        "folders.roms": "pick /storage/emulated/0/ROMs as melonds's roms folder",
    }
    assert state.settings_first_install("melonds") == "2026-10-19 12:00:00"
    state.record_place("ppsspp", "data", "/storage/emulated/0/Emulators/PPSSPP")
    state.save()
    saved = json.loads(path.read_text())
    assert saved["settings"]["melonds"]["listed"]["controls.layout"] == {"text": "A on the south button", "at": "2026-10-20T20:00:00+00:00"}
    assert saved["places"] == {"ppsspp": {"data": {"found": "/storage/emulated/0/Emulators/PPSSPP", "at": "2026-10-20T20:00:00+00:00"}}}
    state = DeviceState.load(path)
    assert state.places_found("ppsspp") == {"data": "/storage/emulated/0/Emulators/PPSSPP"}
    state.forget_settings("melonds")
    assert state.listed("melonds") == {} and state.settings_first_install("melonds") is None
    state.forget_settings("melonds")  # nothing to forget: no error


def test_records_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(state_module, "now", lambda: "2026-10-12T17:00:00+00:00")
    path = tmp_path / "S1" / "state.json"
    state = DeviceState.load(path)
    state.record_pack("v8.0.1")
    state.record_app("org.ppsspp.ppsspp", "ppsspp", 7, "1.19.3", "abc", "https://dl/p.apk")
    state.save()
    saved = json.loads(path.read_text())
    assert saved["pack"] == {"tag": "v8.0.1"}
    assert saved["apps"]["org.ppsspp.ppsspp"] == {
        "key": "ppsspp", "version_code": 7, "version_name": "1.19.3", "source_url": "https://dl/p.apk",
        "sha256": "abc", "installed_at": "2026-10-12T17:00:00+00:00",
    }
    assert DeviceState.load(path).data == saved
    assert not path.with_suffix(".json.tmp").exists()


def test_a_state_file_from_before_one_pack_file_loads_and_drops_the_variant(tmp_path):
    path = tmp_path / "S1" / "state.json"
    path.parent.mkdir()
    sent = {"tag": "v7.19.0", "obtainium_first_install_time": "2026-10-12 11:00:02", "sent_at": "2026-10-13T17:00:00+00:00"}
    path.write_text(json.dumps({
        "pack": {"tag": "v7.19.0", "variant": "dual-screen"},
        "apps": {}, "cores": {}, "retroarch": {},
        "obtainium_import": {**sent, "variant": "dual-screen"},
    }), encoding="utf-8")
    state = DeviceState.load(path)
    assert (state.data["pack"], state.data["obtainium_import"]) == ({"tag": "v7.19.0"}, sent)
    state.save()
    assert "variant" not in path.read_text(encoding="utf-8")


def test_a_preset_reap_wrote_is_on_record_until_the_app_is_reinstalled(tmp_path, monkeypatch):
    monkeypatch.setattr(state_module, "now", lambda: "2026-12-24T17:00:00+00:00")
    path = tmp_path / "S1" / "state.json"
    path.parent.mkdir()
    path.write_text(json.dumps({"pack": None, "apps": {}, "cores": {}, "settings": {}, "places": {}}))
    state = DeviceState.load(path)  # a file from before the section gets it
    installed = "2026-12-24 00:00:17"
    assert state.presets_written("retroarch", installed) == {}
    state.record_preset("retroarch", "/sd/config/Snes9x/snes.slangp", "#reference \"a\"\n", installed)
    state.record_preset("retroarch", "/sd/config/Mesen/nes.slangp", "#reference \"b\"\n", installed)
    state.save()
    state = DeviceState.load(path)
    assert state.presets_written("retroarch", installed) == {
        "/sd/config/Snes9x/snes.slangp": "#reference \"a\"\n", "/sd/config/Mesen/nes.slangp": "#reference \"b\"\n"}
    assert json.loads(path.read_text())["presets"]["retroarch"]["written"]["/sd/config/Mesen/nes.slangp"]["at"] == "2026-12-24T17:00:00+00:00"
    assert state.presets_written("retroarch", "2026-12-25 09:00:00") == {}  # reinstalled: its records are another install's
    assert state.presets_written("ppsspp", installed) == {}
    state.record_preset("retroarch", "/sd/config/Mesen/nes.slangp", "#reference \"c\"\n", "2026-12-25 09:00:00")
    assert state.presets_written("retroarch", "2026-12-25 09:00:00") == {"/sd/config/Mesen/nes.slangp": "#reference \"c\"\n"}


def test_a_preset_begun_is_on_record_until_it_is_written(tmp_path):
    state, path, installed = DeviceState.load(tmp_path / "state.json"), "/sd/config/Snes9x/snes.slangp", "2026-12-24 00:00:17"
    state.record_preset("retroarch", path, "old", installed)
    state.begin_preset("retroarch", path, "new", installed)
    state.save()
    state = DeviceState.load(tmp_path / "state.json")
    assert state.presets_begun("retroarch", installed) == {path: "new"} and state.presets_written("retroarch", installed) == {path: "old"}
    assert state.presets_begun("retroarch", "2026-12-25 09:00:00") == {} == state.presets_begun("ppsspp", installed)
    state.record_preset("retroarch", path, "new", installed)
    assert state.presets_begun("retroarch", installed) == {} and state.presets_written("retroarch", installed) == {path: "new"}


def test_option_records_round_trip_and_go_with_a_reinstall(tmp_path, monkeypatch):
    monkeypatch.setattr(state_module, "now", lambda: "2026-12-26T20:00:00+00:00")
    path = tmp_path / "S1" / "state.json"
    state = DeviceState.load(path)
    assert state.options_recorded("retroarch", "t1") == {} == state.options_recorded("retroarch", None)  # None: not installed yet
    state.record_options("retroarch", "/a.opt", {"x": "1", "y": "2"}, "xy", "t1", made=True)
    state.record_options("retroarch", "/a.opt", {"x": "3"}, "x", "t1")  # over what is on record; still a file reap made
    state.begin_options("retroarch", "/b.opt", {"z": (None, "1", True)}, "t1", made=False)
    state.save()
    state = DeviceState.load(path)
    assert state.options_recorded("retroarch", "t1") == {
        "/a.opt": OptionsRecord({"x": "3", "y": "2"}, True), "/b.opt": OptionsRecord({}, False, {"z": (None, "1", True)}),
    }
    state.record_options("retroarch", "/b.opt", {"z": "1"}, "z", "t1")
    state.record_options("retroarch", "/a.opt", {"x": "4"}, "x", "t1", made=True)  # made again
    assert state.options_recorded("retroarch", "t1") == {"/a.opt": OptionsRecord({"x": "4"}, True), "/b.opt": OptionsRecord({"z": "1"})}
    state.keep_options("retroarch", {"/a.opt": {}, "/c.opt": {"x": True}}, "t1")
    assert state.options_recorded("retroarch", "t1") == {
        "/a.opt": OptionsRecord({}, True, {}, {"x": "4"}), "/b.opt": OptionsRecord({"z": "1"}),
    }
    record = state.options_recorded("retroarch", "t1")["/a.opt"]  # reap's own value still tells as reap's; yours starts anew
    assert record.known({}.get, typed=False) == {"x": "4"} and record.known({}.get, typed=True) == {}
    state.record_options("retroarch", "/a.opt", {"x": "4"}, "x", "t1")
    state.keep_options("retroarch", {"/a.opt": {"x": False}}, "t1")  # still wanted, but nobody types it any more
    assert state.options_recorded("retroarch", "t1")["/a.opt"] == OptionsRecord({}, True, {}, {"x": "4"})
    state.record_options("retroarch", "/a.opt", {"x": "5", "w": "1"}, "x", "t1")  # one you typed, and one a rule worked out
    record = state.options_recorded("retroarch", "t1")["/a.opt"]
    assert record == OptionsRecord({"x": "5"}, True, {}, {"w": "1"}) and record.known({}.get, typed=True) == {"x": "5"}
    state.record_options("retroarch", "/a.opt", {"x": "5"}, "x", "t1", made=True)
    assert state.options_recorded("retroarch", "t1")["/a.opt"] == OptionsRecord({"x": "5"}, True)
    state.record_options("retroarch", "/a.opt", {"y": "1"}, "y", "t1", there=False)  # the file is gone, and what it had
    state.record_options("retroarch", "/a.opt", {"z": "2"}, "z", "t1", there=False)  # and one more that is right without it
    assert state.options_recorded("retroarch", "t1")["/a.opt"] == OptionsRecord({"y": "1", "z": "2"}, there=False)
    assert state.options_recorded("retroarch", "t2") == {}
    state.record_options("retroarch", "/b.opt", {"z": "5"}, "z", "t2")
    assert state.options_recorded("retroarch", "t2") == {"/b.opt": OptionsRecord({"z": "5"})}


def test_a_write_cut_off_counts_as_typed_only_where_the_value_was(tmp_path):
    state = DeviceState.load(tmp_path / "state.json")
    state.begin_options("retroarch", "/a.opt", {"x": ("1", "2", False), "y": ("1", "2", True), "z": ("1", "2", True)}, "t1", made=False)
    record = state.options_recorded("retroarch", "t1")["/a.opt"]
    assert record.known({"x": "2", "y": "2", "z": "1"}.get, typed=True) == {"y": "2"}  # z's never landed
    assert record.known({"x": "2", "y": "2", "z": "1"}.get, typed=False) == {"x": "2", "y": "2"}
    state.keep_options("retroarch", {"/a.opt": {"x": True, "y": False}}, "t1")  # y is typed no more, z not wanted
    assert state.options_recorded("retroarch", "t1")["/a.opt"].begun == {"x": ("1", "2", False), "y": ("1", "2", False)}


def test_the_record_of_a_kept_file_follows_it_to_another_path(tmp_path, monkeypatch):
    monkeypatch.setattr(state_module, "now", lambda: "2027-01-01T17:00:00+00:00")
    path = tmp_path / "S1" / "state.json"
    path.parent.mkdir()
    path.write_text(json.dumps({"options": {}}))  # a file from before the section gets it
    state = DeviceState.load(path)
    state.keep_kept("esde", "/a/s.xml", {"x": True}, "t1")  # nothing on record, so nothing is made
    assert state.data["kept"] == {} and state.kept_recorded("esde", "t1") == {}
    state.begin_kept("esde", "s.xml", "/a/s.xml", {"x": ("0", "1", True), "y": (None, "2", False)}, "t1")
    state.record_kept("esde", "s.xml", "/a/s.xml", {"x": "1", "y": "2", "z": "3"}, ["x", "z"], "t1")
    state.save()
    assert json.loads(path.read_text())["kept"]["esde"] == {"first_install_time": "t1", "files": {"/a/s.xml": {
        "place": "s.xml", "at": "2027-01-01T17:00:00+00:00", "values": {"x": "1", "z": "3"}, "untyped": {"y": "2"}, "begun": {}}}}
    state = DeviceState.load(path)
    assert state.options_recorded("esde", "t1") == {} == state.kept_recorded("esde", "t2")
    state.begin_kept("esde", "s.xml", "/a/s.xml", {"z": ("3", "4", True)}, "t1")
    monkeypatch.setattr(state_module, "now", lambda: "2027-01-02T17:00:00+00:00")
    state.keep_kept("esde", "/b/s.xml", {"x": False, "y": False}, "t1", was="/a/s.xml", drop=["z", "w"])
    got = state.kept_recorded("esde", "t1")
    assert got["/b/s.xml"].at > got["/a/s.xml"].at  # the later of the two, should the file move again
    assert got["/b/s.xml"] == OptionsRecord({}, untyped={"x": "1", "y": "2"}, place="s.xml") and got["/a/s.xml"].values == {"x": "1", "z": "3"}
    state.keep_kept("esde", "/a/s.xml", None, "t1", drop=["x"])  # a file that can't be read: nothing else of it changes
    assert state.kept_recorded("esde", "t1")["/a/s.xml"].values == {"z": "3"}
    state.forget_kept("esde", "/a/s.xml")
    state.forget_kept("ppsspp", "/a/s.xml")
    assert list(state.kept_recorded("esde", "t1")) == ["/b/s.xml"]


def test_a_write_cut_off_landed_only_where_the_value_is_another_one_to_the_app():
    record = OptionsRecord(begun={"x": ("0.5", "0.75", True)})
    assert record.known({"x": "0.500000"}.get, typed=True) == {"x": "0.75"}
    assert record.known({"x": "0.500000"}.get, typed=True, same=lambda one, other: float(one) == float(other)) == {}


def test_the_file_is_written_only_when_something_changed(tmp_path):
    path = tmp_path / "S1" / "state.json"
    state = DeviceState.load(path)
    state.record_pack("v1")
    state.save()
    path.write_text("another run's", encoding="utf-8")
    state.record_pack("v1")
    state.save()
    assert path.read_text(encoding="utf-8") == "another run's"
    state.record_pack("v2")
    state.save()
    assert DeviceState.load(path).data["pack"] == {"tag": "v2"}
