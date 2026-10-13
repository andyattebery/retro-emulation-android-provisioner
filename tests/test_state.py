import json

from reap import state as state_module
from reap.state import DeviceState, write_json_atomic


def test_new_state_has_empty_sections(tmp_path):
    state = DeviceState.load(tmp_path / "S1" / "state.json")
    assert state.data == {"pack": None, "apps": {}, "cores": {}, "retroarch": {}, "obtainium_import": None}


def test_records_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(state_module, "now", lambda: "2026-10-12T17:00:00+00:00")
    path = tmp_path / "S1" / "state.json"
    state = DeviceState.load(path)
    state.record_pack("v7.19.0", "dual-screen")
    state.record_app("org.ppsspp.ppsspp", "ppsspp", 7, "1.19.3", "abc", "https://dl/p.apk")
    state.save()
    saved = json.loads(path.read_text())
    assert saved["pack"] == {"tag": "v7.19.0", "variant": "dual-screen"}
    assert saved["apps"]["org.ppsspp.ppsspp"] == {
        "key": "ppsspp", "version_code": 7, "version_name": "1.19.3", "source_url": "https://dl/p.apk",
        "sha256": "abc", "installed_at": "2026-10-12T17:00:00+00:00",
    }
    assert DeviceState.load(path).data == saved
    assert not path.with_suffix(".json.tmp").exists()


def test_write_json_atomic_replaces_the_file_and_leaves_no_temp_file(tmp_path):
    path = tmp_path / "new" / "index.json"
    write_json_atomic(path, {"old": 1})
    write_json_atomic(path, {"b": [1], "a": None})
    assert path.read_text(encoding="utf-8") == '{\n  "a": null,\n  "b": [\n    1\n  ]\n}'
    assert [p.name for p in path.parent.iterdir()] == ["index.json"]


def test_write_json_atomic_can_write_compact(tmp_path):
    path = tmp_path / "org.example-5.json"
    write_json_atomic(path, ["b", "a"], indent=None)
    assert path.read_text(encoding="utf-8") == '["b", "a"]'
