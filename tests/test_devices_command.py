import io

import pytest

from reap import cli
from reap.commands.common import load_configs, select
from reap.context import Context
from reap.errors import DeviceError
from reap.workspace import Workspace
from tests.fakes import FakeAdb, FakeDevice, device_props


def ctx_for(tmp_path, adb):
    return Context(Workspace(tmp_path), adb, io.StringIO(), io.StringIO())


def two_devices():
    return FakeAdb([
        FakeDevice("T1", props=device_props(**{"ro.serialno": "S1"})),
        FakeDevice("T2", props=device_props(**{"ro.serialno": "S2", "ro.product.model": "Other"})),
    ])


def test_select_refuses_to_guess_between_devices(tmp_path):
    ctx = ctx_for(tmp_path, two_devices())
    builtin, user = load_configs(ctx)
    with pytest.raises(DeviceError, match="S1, S2"):
        select(ctx, builtin, user, None, False)


def test_select_by_serial_connection_id_or_serial_profile_name(tmp_path):
    (tmp_path / "config.yaml").write_text(
        "profiles:\n  - name: other\n    match: {serial: S2}\n", encoding="utf-8"
    )
    ctx = ctx_for(tmp_path, two_devices())
    builtin, user = load_configs(ctx)
    assert [c.facts.serial for c in select(ctx, builtin, user, "S1", False)] == ["S1"]
    assert [c.facts.serial for c in select(ctx, builtin, user, "T2", False)] == ["S2"]
    assert [c.facts.serial for c in select(ctx, builtin, user, "other", False)] == ["S2"]
    assert [c.facts.serial for c in select(ctx, builtin, user, None, True)] == ["S1", "S2"]


def test_select_refuses_a_profile_that_can_cover_several_devices(tmp_path):
    (tmp_path / "config.yaml").write_text(
        "profiles:\n  - name: others\n    match: {model: Other}\n", encoding="utf-8"
    )
    ctx = ctx_for(tmp_path, two_devices())
    builtin, user = load_configs(ctx)
    with pytest.raises(DeviceError, match="matches by model"):
        select(ctx, builtin, user, "others", False)


def test_select_with_no_usable_device_explains_why(tmp_path):
    adb = FakeAdb([FakeDevice("T1")], states={"T1": "unauthorized"})
    ctx = ctx_for(tmp_path, adb)
    builtin, user = load_configs(ctx)
    with pytest.raises(DeviceError, match="T1 is unauthorized"):
        select(ctx, builtin, user, None, False)


def ready_and_unauthorized():
    return FakeAdb(
        [FakeDevice("T1", props=device_props(**{"ro.serialno": "S1"})), FakeDevice("T2")],
        states={"T2": "unauthorized"},
    )


def test_all_refuses_while_a_connected_device_is_unusable(tmp_path):
    ctx = ctx_for(tmp_path, ready_and_unauthorized())
    builtin, user = load_configs(ctx)
    with pytest.raises(DeviceError, match="T2 is unauthorized: accept the USB debugging prompt"):
        select(ctx, builtin, user, None, True)


def test_one_ready_and_one_unusable_device_is_still_a_choice(tmp_path):
    ctx = ctx_for(tmp_path, ready_and_unauthorized())
    builtin, user = load_configs(ctx)
    with pytest.raises(DeviceError, match="S1; T2 is unauthorized"):
        select(ctx, builtin, user, None, False)


def test_d_naming_an_unusable_device_says_why(tmp_path):
    ctx = ctx_for(tmp_path, ready_and_unauthorized())
    builtin, user = load_configs(ctx)
    with pytest.raises(DeviceError, match="T2 is unauthorized: accept the USB debugging prompt"):
        select(ctx, builtin, user, "T2", False)


def test_a_device_whose_facts_cant_be_read_does_not_block_the_others(tmp_path):
    adb = FakeAdb([
        FakeDevice("T1", props=device_props(**{"ro.serialno": "S1"})),
        FakeDevice("T2", props=device_props(**{"ro.serialno": ""})),
    ])
    ctx = ctx_for(tmp_path, adb)
    builtin, user = load_configs(ctx)
    assert [c.facts.serial for c in select(ctx, builtin, user, "S1", False)] == ["S1"]
    out = io.StringIO()
    assert cli.main(["--workspace", str(tmp_path), "devices"], adb=adb, out=out) == 0
    assert "S1  (T1)" in out.getvalue()
    assert "T2  unreadable: the device reports no ro.serialno" in out.getvalue()


def test_two_devices_with_one_serial_are_told_apart_by_connection_id(tmp_path):
    adb = FakeAdb([
        FakeDevice("T1", props=device_props(**{"ro.serialno": "S1"})),
        FakeDevice("T2", props=device_props(**{"ro.serialno": "S1"})),
    ])
    ctx = ctx_for(tmp_path, adb)
    builtin, user = load_configs(ctx)
    with pytest.raises(DeviceError, match=r"S1 \(T1\), S1 \(T2\)"):
        select(ctx, builtin, user, None, False)
    with pytest.raises(DeviceError, match="use a connection id: T1, T2"):
        select(ctx, builtin, user, "S1", False)


def test_the_advice_offers_all_only_where_the_command_has_it(tmp_path):
    ctx = ctx_for(tmp_path, two_devices())
    builtin, user = load_configs(ctx)
    with pytest.raises(DeviceError) as without:
        select(ctx, builtin, user, None, False)
    with pytest.raises(DeviceError) as with_all:
        select(ctx, builtin, user, None, False, offer_all=True)
    assert "--all" not in str(without.value)
    assert "pick one with -d or use --all" in str(with_all.value)


def test_devices_command_lists_facts_and_matches(tmp_path):
    (tmp_path / "config.yaml").write_text(
        "profiles:\n  - name: mine\n    match: {serial: S1}\n", encoding="utf-8"
    )
    adb = FakeAdb([FakeDevice("T1", props=device_props(**{"ro.serialno": "S1"}))])
    out = io.StringIO()
    assert cli.main(["--workspace", str(tmp_path), "devices"], adb=adb, out=out) == 0
    text = out.getvalue()
    assert "S1  (T1)" in text
    assert "SM8550 -> snapdragon_8_gen_2" in text
    assert "codename thor" in text
    assert "profiles   built-in: none; config.yaml: mine" in text


def test_devices_lists_unknown_family(tmp_path):
    adb = FakeAdb([FakeDevice("T1", props=device_props(**{"ro.soc.model": ""}))])
    out = io.StringIO()
    cli.main(["--workspace", str(tmp_path), "devices"], adb=adb, out=out)
    assert "(empty ro.soc.model) -> no family" in out.getvalue()


def test_devices_command_shows_unauthorized_with_a_hint(tmp_path):
    adb = FakeAdb([FakeDevice("T1")], states={"T1": "unauthorized"})
    out = io.StringIO()
    assert cli.main(["--workspace", str(tmp_path), "devices"], adb=adb, out=out) == 0
    assert "T1  unauthorized: accept the USB debugging prompt on the device" in out.getvalue()


def test_devices_shows_the_chipset_description(tmp_path):
    out = io.StringIO()
    cli.main(["--workspace", str(tmp_path), "devices"], adb=FakeAdb([FakeDevice("T1")]), out=out)
    assert "SM8550 -> snapdragon_8_gen_2 (Snapdragon 8 Gen 2 class, Adreno 740)" in out.getvalue()
