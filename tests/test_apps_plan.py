import io
import json
from pathlib import Path
from types import SimpleNamespace

from reap.apk.axml import Permission
from reap.apk.inspect import ApkInfo
from reap.commands.common import load_configs
from reap.config.resolve import resolve
from reap.context import Context
from reap.device.facts import installed_packages, read_facts
from reap.install.grants import Grant
from reap.install.plan import AppPlan
from reap.install.step import AppsPlan, AppsStep, GrantsStep, settle_packages
from reap.install.wanted import Want
from reap.net import Http
from reap.pack.model import Pack, parse_pack
from reap.run import DeviceRun, StepPlan
from reap.state import DeviceState
from reap.workspace import Workspace
from tests.apkbuild import make_apk
from tests.fakenet import FakeWeb, Page
from tests.fakes import FakeDevice


def app(key, package, outcome, code=2, kind="pack"):
    apk = ApkInfo(package, code, "2.0", 21, ("arm64-v8a",), ("k",), "sha")
    return AppPlan(Want(key, kind, None, package, False, None), outcome, package, None, apk, None, None)


def extra(name, package, outcome="install", **storage):
    apk = ApkInfo(package, 5, "5.0", 21, ("arm64-v8a",), ("k",), "sha", **storage)
    path = Path("extra-apks") / name
    return AppPlan(Want(name, "extra", None, None, False, path), outcome, package, None, apk, path, None)


PLAN = AppsPlan((
    app("retroarch", "com.retroarch.aarch64", "install"),
    app("ppsspp", "org.ppsspp.ppsspp", "upgrade", code=9),
    app("dolphin", "org.dolphinemu.dolphinemu", "blocked"),
    app("melonds", "me.magnum.melonds", "unchanged"),
))


def test_get_finds_an_app_by_key_and_the_plan_iterates_in_order():
    assert PLAN.get("ppsspp").package == "org.ppsspp.ppsspp"
    assert PLAN.get("eden") is None
    assert [a.want.key for a in PLAN] == ["retroarch", "ppsspp", "dolphin", "melonds"]


def test_installed_after_adds_installs_and_upgrades_only():
    now = {"org.ppsspp.ppsspp": 7, "me.magnum.melonds": 2, "org.dolphinemu.dolphinemu": 1}
    assert PLAN.installed_after(now) == {
        "org.ppsspp.ppsspp": 9, "me.magnum.melonds": 2, "org.dolphinemu.dolphinemu": 1, "com.retroarch.aarch64": 2,
    }


READ = "android.permission.READ_EXTERNAL_STORAGE"
WRITE = "android.permission.WRITE_EXTERNAL_STORAGE"


def test_an_extra_that_replaces_a_pack_app_takes_its_key_and_its_grants():
    storage = {"target_sdk": 28, "permissions": (Permission(READ, None), Permission(WRITE, None))}
    mine = extra("my-retroarch.apk", "com.retroarch.aarch64", **storage)
    kept, failures, notes = settle_packages([app("retroarch", "com.retroarch.aarch64", "install"), mine])
    apps = AppsPlan(tuple(kept))
    retroarch = apps.get("retroarch")
    assert (retroarch.want.kind, retroarch.want.path, retroarch.apk_path) == ("extra", mine.want.path, mine.apk_path)
    assert [a.want.key for a in apps] == ["retroarch"]
    assert failures == {}
    assert notes == ["retroarch (com.retroarch.aarch64) is replaced by extra-apks/my-retroarch.apk"]
    run = SimpleNamespace(device=FakeDevice(), facts=SimpleNamespace(sdk=33))
    grants = GrantsStep().plan(run, {"apps": StepPlan("apps", data=apps)})
    assert grants.data == [
        Grant("com.retroarch.aarch64", "permission", READ),
        Grant("com.retroarch.aarch64", "permission", WRITE),
    ]


def test_an_extra_takes_over_obtainium_which_is_planned_after_the_extras():
    plans = [extra("my-obtainium.apk", "dev.imranr.obtainium"), app("obtainium", "dev.imranr.obtainium", "install", kind="source")]
    kept, _, notes = settle_packages(plans)
    assert [(a.want.key, a.want.kind) for a in kept] == [("obtainium", "extra")]
    assert notes == ["obtainium (dev.imranr.obtainium) is replaced by extra-apks/my-obtainium.apk"]


def test_two_extras_with_one_package_stop_both_and_the_app_they_replace():
    plans = [app("retroarch", "com.retroarch.aarch64", "install"), app("ppsspp", "org.ppsspp.ppsspp", "install"),
             extra("a.apk", "com.retroarch.aarch64"), extra("b.apk", "com.retroarch.aarch64")]
    kept, failures, notes = settle_packages(plans)
    assert [a.want.key for a in kept] == ["ppsspp"]
    problem = "a.apk and b.apk are both com.retroarch.aarch64; keep one in extra-apks/"
    assert failures == {"retroarch": problem, "a.apk": problem, "b.apk": problem}
    assert notes == []


def device_run(tmp_path, pack, config, pages=None):
    (tmp_path / "config.yaml").write_text(config, encoding="utf-8")
    ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO(), http=Http(transport=FakeWeb(pages or {})))
    builtin, user = load_configs(ctx)
    device = FakeDevice()
    facts = read_facts(device)
    state = DeviceState.load(ctx.workspace.device_dir(facts.serial) / "state.json")
    return DeviceRun(ctx, device, facts, resolve(builtin, user, facts), pack, installed_packages(device), state)


PPSSPP_PAGE = "https://www.ppsspp.example/download/"
PPSSPP_APK = "https://www.ppsspp.example/files/1_19_3/ppsspp.apk"
PSP_ONLY = "systems: {sony_playstation_portable: {enabled: true}}\napps: {obtainium: {install: false}}\n"


def ppsspp_pack():
    entry = {"id": "org.ppsspp.ppsspp", "url": PPSSPP_PAGE, "name": "PPSSPP", "overrideSource": "HTML", "preferredApkIndex": 0,
             "additionalSettings": json.dumps({"sortMethodChoice": "date", "customLinkFilterRegex": r"ppsspp\.apk$"})}
    return parse_pack({"apps": [entry]}, "v7.19.0")


def test_a_wanted_app_missing_from_the_pack_is_a_failure_not_unwanted(tmp_path):
    run = device_run(tmp_path, Pack("v7.19.0", ()), "systems: {nintendo_snes: {enabled: true}}\napps: {obtainium: {install: false}}\n")
    plan = AppsStep(run.ctx.http).plan(run, {})
    missing = "retroarch: pack v7.19.0 has no entry 487343354"
    assert plan.data.get("retroarch") is None
    assert plan.data.failure("retroarch") == missing
    assert plan.data.failure("ppsspp") is None
    assert plan.failed and plan.problems == [missing]


def test_an_app_that_fails_to_resolve_is_a_failure_of_that_app(tmp_path):
    run = device_run(tmp_path, ppsspp_pack(), PSP_ONLY, {PPSSPP_PAGE: "<p>no links today</p>"})
    plan = AppsStep(run.ctx.http).plan(run, {})
    assert plan.data.get("ppsspp") is None
    assert plan.data.failure("ppsspp") == f"ppsspp: PPSSPP: no APK link on {PPSSPP_PAGE}"
    assert plan.problems == [plan.data.failure("ppsspp")]


def test_the_plan_names_the_cached_download_as_the_apk_to_install(tmp_path):
    pages = {PPSSPP_PAGE: '<a href="/files/1_19_3/ppsspp.apk">dl</a>', PPSSPP_APK: Page(make_apk("org.ppsspp.ppsspp", 7))}
    run = device_run(tmp_path, ppsspp_pack(), PSP_ONLY, pages)
    ppsspp = AppsStep(run.ctx.http).plan(run, {}).data.get("ppsspp")
    assert ppsspp.apk_path == tmp_path / "var" / "cache" / "apks" / f"{ppsspp.apk.sha256}.apk"
    assert ppsspp.apk_path.is_file()
