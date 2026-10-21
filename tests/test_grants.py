from types import SimpleNamespace

from reap.access import MANAGE
from reap.apk.inspect import inspect_apk
from reap.install.grants import Grant, apply_grant, needed_grants
from reap.install.plan import AppPlan
from reap.install.step import GrantsStep
from reap.install.wanted import Want
from reap.run import Outcome, StepPlan
from tests.apkbuild import make_apk
from tests.fakes import FakeDevice

READ = "android.permission.READ_EXTERNAL_STORAGE"
WRITE = "android.permission.WRITE_EXTERNAL_STORAGE"


def app_plan(key, package, outcome, apk=None):
    return AppPlan(Want(key, "pack", None, package, False, None), outcome, package, None, apk, None, None)


def inspected(tmp_path, package, **manifest):
    path = tmp_path / f"{package}.apk"
    path.write_bytes(make_apk(package, 1, **manifest))
    return inspect_apk(path)


def retroarch(tmp_path, outcome):
    apk = inspected(tmp_path, "com.retroarch.aarch64", target_sdk=28, permissions=((READ, None), (WRITE, None)))
    return app_plan("retroarch", "com.retroarch.aarch64", outcome, apk)


def test_new_installs_always_need_their_grants(tmp_path):
    dev = FakeDevice()
    grants = needed_grants(dev, [retroarch(tmp_path, "install"), app_plan("ppsspp", "org.ppsspp.ppsspp", "install")], 33)
    assert grants == [Grant("com.retroarch.aarch64", "permission", READ), Grant("com.retroarch.aarch64", "permission", WRITE)]
    assert dev.commands == []


def test_installed_apps_are_asked_first(tmp_path):
    state = f"    versionName=1.22.2\n      {READ}: granted=true, flags=[ ]\n      {WRITE}: granted=false, flags=[ ]\n"
    dev = FakeDevice(dumpsys={"com.retroarch.aarch64": state})
    dev.on("appops get dev.imranr.obtainium REQUEST_INSTALL_PACKAGES", lambda c: "REQUEST_INSTALL_PACKAGES: default\n")
    grants = needed_grants(dev, [retroarch(tmp_path, "unchanged"), app_plan("obtainium", "dev.imranr.obtainium", "unchanged")], 33)
    assert grants == [
        Grant("com.retroarch.aarch64", "permission", WRITE),
        Grant("dev.imranr.obtainium", "appop", "REQUEST_INSTALL_PACKAGES"),
    ]


def test_blocked_apps_get_no_grant(tmp_path):
    assert needed_grants(FakeDevice(), [retroarch(tmp_path, "blocked")], 33) == []


def test_an_all_files_app_needs_its_app_op(tmp_path):
    apk = inspected(tmp_path, "org.es_de.frontend", target_sdk=34, permissions=((MANAGE, None),))
    grant = Grant("org.es_de.frontend", "appop", "MANAGE_EXTERNAL_STORAGE")
    assert needed_grants(FakeDevice(), [app_plan("esde", "org.es_de.frontend", "install", apk)], 33) == [grant]
    dev = FakeDevice()
    dev.on("appops get org.es_de.frontend MANAGE_EXTERNAL_STORAGE", lambda c: "MANAGE_EXTERNAL_STORAGE: allow\n")
    assert needed_grants(dev, [app_plan("esde", "org.es_de.frontend", "unchanged", apk)], 33) == []


def test_a_scoped_app_needs_no_storage_grant(tmp_path):
    apk = inspected(tmp_path, "org.ppsspp.ppsspp", target_sdk=36, permissions=((READ, None), (WRITE, None)))
    assert needed_grants(FakeDevice(), [app_plan("ppsspp", "org.ppsspp.ppsspp", "install", apk)], 33) == []


def test_each_grant_is_read_back_and_one_that_did_not_take_fails():
    dev = FakeDevice(dumpsys={"com.retroarch.aarch64": f"    versionName=1.22.2\n      {READ}: granted=false, flags=[ ]\n"})
    dev.on("pm grant", lambda c: "")  # accepted, but dumpsys still shows the permission off
    ops = {}
    dev.on("appops set ", lambda c: ops.__setitem__(tuple(c.split()[2:4]), "allow") or "")
    dev.on("appops get ", lambda c: f"{c.split()[3]}: {ops.get(tuple(c.split()[2:4]), 'default')}\n")
    grants = [Grant("com.retroarch.aarch64", "permission", READ), Grant("dev.imranr.obtainium", "appop", "REQUEST_INSTALL_PACKAGES")]
    run = SimpleNamespace(device=dev, installed={"com.retroarch.aarch64": 1, "dev.imranr.obtainium": 1})
    assert GrantsStep().apply(run, StepPlan("grants", data=grants), {}) == [
        Outcome(False, f"grant {READ} to com.retroarch.aarch64: not in place after granting"),
        Outcome(True, "granted REQUEST_INSTALL_PACKAGES to dev.imranr.obtainium"),
    ]
    assert dev.commands[-2:] == ["appops set dev.imranr.obtainium REQUEST_INSTALL_PACKAGES allow",
                                 "appops get dev.imranr.obtainium REQUEST_INSTALL_PACKAGES"]


def test_apply_grant_uses_pm_for_permissions_and_appops_for_app_ops():
    dev = FakeDevice()
    dev.on("pm grant", lambda c: "")
    dev.on("appops set", lambda c: "")
    apply_grant(dev, Grant("com.retroarch.aarch64", "permission", READ))
    apply_grant(dev, Grant("dev.imranr.obtainium", "appop", "REQUEST_INSTALL_PACKAGES"))
    assert dev.commands == [
        f"pm grant com.retroarch.aarch64 {READ}",
        "appops set dev.imranr.obtainium REQUEST_INSTALL_PACKAGES allow",
    ]
