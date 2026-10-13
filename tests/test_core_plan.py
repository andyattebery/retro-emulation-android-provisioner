from reap.cores.plan import effective_record, plan_cores, wanted_cores

CRCS = {"snes9x_libretro_android.so.zip": "aaaa0001", "gambatte_libretro_android.so.zip": "bbbb0002"}


def values(updates_cores=True):
    return {
        "systems": {
            "nintendo_snes": {"enabled": True, "emulator": "retroarch", "core": "snes9x"},
            "nintendo_game_boy": {"enabled": True, "emulator": "retroarch", "core": "gambatte"},
            "nintendo_game_boy_color": {"enabled": True, "emulator": "retroarch", "core": "gambatte"},
            "sega_saturn": {"enabled": False, "emulator": "retroarch", "core": "yabasanshiro"},
            "sony_playstation_portable": {"enabled": True, "emulator": "ppsspp"},
        },
        "cores": {"snes9x": {"builds": [{"id": "snes9x"}]}, "gambatte": {"builds": [{"id": "gambatte"}]},
                  "yabasanshiro": {"builds": [{"id": "yabasanshiro"}]}},
        "updates": {"apps": True, "cores": updates_cores},
    }


def actions(plans):
    return {p.core: p.action for p in plans}


def actions_and_reasons(plans):
    return {p.core: (p.action, p.reason) for p in plans}


def test_only_enabled_retroarch_systems_count_and_each_core_once():
    assert wanted_cores(values()) == ["gambatte", "snes9x"]


def test_unrecorded_cores_install_and_matching_crc_is_unchanged():
    record = {"snes9x": {"build": "snes9x", "crc": "aaaa0001"}}
    assert actions(plan_cores(values(), CRCS, 3, record, False)) == {"gambatte": "install", "snes9x": "unchanged"}


def test_changed_crc_updates_unless_updates_are_off():
    record = {"snes9x": {"build": "snes9x", "crc": "old00000"}, "gambatte": {"build": "gambatte", "crc": "bbbb0002"}}
    assert actions(plan_cores(values(), CRCS, 3, record, False))["snes9x"] == "update"
    assert actions(plan_cores(values(updates_cores=False), CRCS, 3, record, False))["snes9x"] == "update available"


def test_reinstall_flag_installs_everything():
    record = {"snes9x": {"build": "snes9x", "crc": "aaaa0001"}, "gambatte": {"build": "gambatte", "crc": "bbbb0002"}}
    assert set(actions(plan_cores(values(), CRCS, 3, record, True)).values()) == {"install"}


def test_a_reinstall_with_updates_off_says_it_takes_the_buildbots_current_build():
    # snes9x's CRC and gambatte's build changed. With updates on, or for an unchanged core, the reinstall needs no reason.
    changed = {"snes9x": {"build": "snes9x", "crc": "old00000"}, "gambatte": {"build": "gambatte_old", "crc": "bbbb0002"}}
    unchanged = {"snes9x": {"build": "snes9x", "crc": "aaaa0001"}, "gambatte": {"build": "gambatte", "crc": "bbbb0002"}}
    current = ("install", "installs the buildbot's current build, not the recorded one (updates.cores is off)")
    no_reason = {"gambatte": ("install", ""), "snes9x": ("install", "")}
    assert actions_and_reasons(plan_cores(values(updates_cores=False), CRCS, 3, changed, True)) == {
        "gambatte": current, "snes9x": current}
    assert actions_and_reasons(plan_cores(values(), CRCS, 3, changed, True)) == no_reason
    assert actions_and_reasons(plan_cores(values(updates_cores=False), CRCS, 3, unchanged, True)) == no_reason


def test_cores_dropped_with_a_reinstalled_retroarch_say_why():
    dropped = {"snes9x": {"build": "snes9x", "crc": "aaaa0001"}}  # gambatte wasn't in the record
    gone = ("install", "RetroArch was reinstalled (its firstInstallTime changed), so its cores are gone")
    assert actions_and_reasons(plan_cores(values(), CRCS, 3, {}, False, dropped=dropped)) == {
        "gambatte": ("install", ""), "snes9x": gone}
    # --reinstall-cores asked for the reinstall: no reason needed
    assert actions_and_reasons(plan_cores(values(), CRCS, 3, {}, True, dropped=dropped)) == {
        "gambatte": ("install", ""), "snes9x": ("install", "")}


def test_core_missing_from_the_index_fails_with_a_reason():
    plans = plan_cores(values(), {"snes9x_libretro_android.so.zip": "aaaa0001"}, 3, {}, False)
    failed = [p for p in plans if p.action == "failed"]
    assert [p.core for p in failed] == ["gambatte"]
    assert "no Android build" in failed[0].reason


def test_reinstalled_retroarch_drops_the_record():
    state = {"retroarch": {"first_install_time": "2026-10-01 10:00:00"}, "cores": {"snes9x": {"crc": "x"}}}
    assert effective_record(state, "2026-10-01 10:00:00") == {"snes9x": {"crc": "x"}}
    assert effective_record(state, "2026-10-12 09:00:00") == {}
    assert effective_record(state, None) == {}


def test_an_unreadable_install_time_still_settles():
    state = {"retroarch": {"first_install_time": ""}, "cores": {"snes9x": {"crc": "x"}}}
    assert effective_record(state, "") == {"snes9x": {"crc": "x"}}
    recorded = {"retroarch": {"first_install_time": "2026-10-01 10:00:00"}, "cores": {"snes9x": {"crc": "x"}}}
    assert effective_record(recorded, "") == {}
