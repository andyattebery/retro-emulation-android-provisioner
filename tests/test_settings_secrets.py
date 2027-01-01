"""A secret on its way to an app's file, and what earlier runs left (docs/topics/writing.md#secrets), through the settings step. Every value
is made up."""

from reap.errors import DeviceError
from reap.install.apply import NOT_ATTEMPTED
from reap.run import Outcome
from reap.settings.kept import left_on_computer
from tests.test_settings_step import CFG, CFG_PATH, ES_SETTINGS, ESDE, PPSSPP, RA_CONFIG, RETROARCH, STORAGE, nova_bench, original_of

THEIRS = "zqTHEIRSzq"


def test_the_original_is_kept_without_its_secrets_and_the_file_itself_keeps_them(tmp_path):
    b = nova_bench(tmp_path)  # no secret in the config: the account was typed on the device
    b.dev.remote_files[CFG_PATH] = CFG + f'cheevos_password = "{THEIRS}"\nmenu_driver = "ozone"\n'.encode()
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert original_of(b, RETROARCH, CFG_PATH).read_bytes() == CFG + b'cheevos_password = ""\nmenu_driver = "ozone"\n'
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

    b.dev.on("rm -f ", remove)
    b.dev.on("true", alive)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert not outcomes[0].ok and outcomes[0].message.endswith("a copy that a stopped run left: refused")
    assert outcomes[-1].ok and outcomes[-1].message.startswith("retroarch: wrote")

    def gone(command):
        raise DeviceError("gone")

    c = nova_bench(tmp_path / "lost")
    c.dev.remote_files[f"{CFG_PATH}.reap-tmp"] = b"x"
    plan = c.step.plan(c.run, c.earlier)
    for command in ("rm -f ", "true"):
        c.dev.on(command, gone)
    lost = c.step.apply(c.run, plan, c.earlier)
    assert [each.ok for each in lost] == [False, False] and lost[1].message == f"retroarch: {NOT_ATTEMPTED}"
