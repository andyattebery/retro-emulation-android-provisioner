from reap.install.grants import Grant, apply_grant, needed_grants
from reap.install.plan import AppPlan
from reap.install.wanted import Want
from tests.fakes import FakeDevice

READ = "android.permission.READ_EXTERNAL_STORAGE"
WRITE = "android.permission.WRITE_EXTERNAL_STORAGE"


def app_plan(key, package, outcome):
    return AppPlan(Want(key, "pack", None, package, False, None), outcome, package, None, None, None, None)


def test_new_installs_always_need_their_grants():
    dev = FakeDevice()
    grants = needed_grants(dev, [app_plan("retroarch", "com.retroarch.aarch64", "install"), app_plan("ppsspp", "org.ppsspp.ppsspp", "install")])
    assert grants == [Grant("com.retroarch.aarch64", "permission", READ), Grant("com.retroarch.aarch64", "permission", WRITE)]
    assert dev.commands == []


def test_installed_apps_are_asked_first():
    dev = FakeDevice(dumpsys={"com.retroarch.aarch64": f"      {READ}: granted=true, flags=[ ]\n      {WRITE}: granted=false, flags=[ ]\n"})
    dev.on("appops get dev.imranr.obtainium REQUEST_INSTALL_PACKAGES", lambda c: "REQUEST_INSTALL_PACKAGES: default\n")
    grants = needed_grants(dev, [app_plan("retroarch", "com.retroarch.aarch64", "unchanged"), app_plan("obtainium", "dev.imranr.obtainium", "unchanged")])
    assert grants == [
        Grant("com.retroarch.aarch64", "permission", WRITE),
        Grant("dev.imranr.obtainium", "appop", "REQUEST_INSTALL_PACKAGES"),
    ]


def test_blocked_apps_get_no_grant():
    assert needed_grants(FakeDevice(), [app_plan("retroarch", "com.retroarch.aarch64", "blocked")]) == []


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
