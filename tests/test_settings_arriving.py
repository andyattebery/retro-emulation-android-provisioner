"""The settings step's `plan` when your library is to bring system files first (docs/topics/library.md#the-system-files): it goes by
your folder as it will be. The library step's plan here is made up; no copy tool is started."""

import pytest

from reap.library.report import Report, Transfer
from reap.library.step import Copying, LibraryPlan
from reap.run import StepPlan
from reap.settings.arriving import Arriving
from tests.test_settings_step import CFG, CFG_PATH, STORAGE, enabled
from tests.test_settings_system_files import ASKED, BIOS, KIB, MIB, PS2_BIOS, SYSTEM, copied, left_as_it_is, of, ps2_bench, retro_bench
from tests.test_settings_system_files_run import YOURS, about_files, five_apps

CD, SEGA = f"{BIOS}/sega_cd", enabled("sega_cd")
LATER = "   (once copied from your library)"


def brings(b, files):
    """The library step's plan, before the settings step's: it copies `files`, each by its path in your folder, with its size."""
    systems = dict.fromkeys(name.split("/")[0] for name in files)
    transfers = tuple(
        Transfer("system_files", system, "internal", f"{BIOS}/{system}", 1, 1, 1, 1,
                 names={name.split("/", 1)[1]: size for name, size in files.items() if name.startswith(f"{system}/")})
        for system in systems)
    data = LibraryPlan(Report("NOVA0001", {}, transfers, (), 0), [Copying("system_files", len(transfers), 1, BIOS)])
    b.earlier["library files"] = StepPlan("library files", data=data)


def arrive(b, files):
    b.dev.remote_files.update({f"{BIOS}/{name}": bytes(size) for name, size in files.items()})


def not_compared(source, place):
    return (f"retroarch: 1 file in {source} can't be compared yet with the one of the same size that has its place in {place}: your"
            " library is still to bring one of them. The next plan says if they differ")


def test_five_apps_are_planned_as_if_the_files_were_there(tmp_path):
    """What `plan` says before the copy is what it says after it, but for the end of the lines that wait for it; and `apply`, once the
    files have come, does what was listed."""
    mine = {name: size for name, size in YOURS.items() if name.split("/")[0] in ("ps2", "readme.txt")}
    theirs = {name: size for name, size in YOURS.items() if name not in mine}
    before, after = five_apps(tmp_path / "before"), five_apps(tmp_path / "after")
    for name in theirs:
        del before.dev.remote_files[f"{BIOS}/{name}"]
    brings(before, theirs)
    plan = before.step.plan(before.run, before.earlier)
    lines, notes = about_files(plan)
    copies = [line for line in lines if line.startswith("copy ")]
    assert copies and all(line.endswith(LATER.strip()) for line in copies)
    there = about_files(after.step.plan(after.run, after.earlier))
    assert ([line.removesuffix(f" {LATER.strip()}") for line in lines], notes) == there
    arrive(before, theirs)
    outcomes = before.step.apply(before.run, plan, before.earlier)
    assert all(outcome.ok for outcome in outcomes) and sum(": copied " in outcome.message for outcome in outcomes) == len(copies)


def test_some_there_and_some_on_their_way(tmp_path):
    b = retro_bench(tmp_path, SEGA, {f"{CD}/bios_CD_U.bin": 128 * KIB})
    brings(b, {"sega_cd/BIOS_CD_U.BIN": 128 * KIB, "sega_cd/bios_CD_E.bin": 128 * KIB, "sega_cd/.nomedia": 0})  # every file wanted, there or not
    assert of(b.step.plan(b.run, b.earlier), "copy") == [copied(CD, SYSTEM, 2) + "   (1 of them once copied from your library)"]
    arrive(b, {"sega_cd/bios_CD_E.bin": 128 * KIB})
    assert of(b.step.plan(b.run, b.earlier), "copy") == [copied(CD, SYSTEM, 2)]


def test_a_file_there_at_another_size_counts_at_its_new_one(tmp_path):
    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/scph90001.bin": 12})  # left short by a copy that was stopped
    assert of(b.step.plan(b.run, b.earlier), "pick") == []
    brings(b, {"sony_playstation_2/SCPH90001.bin": 4 * MIB})
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "pick", "warning") == [ASKED]
    [asked] = [each for each in plan.asked if "BIOS page" in each.text]
    assert asked.text.endswith(" (once copied from your library)")  # to whoever reads only `reap by-hand`, there is nothing to pick yet


def test_what_has_its_place_in_the_app_is_compared_by_size_until_it_has_come(tmp_path):
    b = retro_bench(tmp_path, SEGA, {f"{SYSTEM}/bios_CD_U.bin": b"older", f"{SYSTEM}/bios_CD_E.bin": b"another size"})
    files = {"sega_cd/bios_CD_U.bin": 5, "sega_cd/bios_CD_E.bin": 5}
    brings(b, files)
    plan = b.step.plan(b.run, b.earlier)
    other = left_as_it_is(f"{SYSTEM}/bios_CD_E.bin", f"{CD}/bios_CD_E.bin")
    assert [note for note in plan.notes if CD in note] == [other, not_compared(CD, SYSTEM)] and of(plan, "copy") == []
    assert not any(command.startswith("cmp ") for command in b.dev.commands)  # what isn't there can't be opened
    arrive(b, files)
    notes = b.step.plan(b.run, b.earlier).notes
    assert {other, left_as_it_is(f"{SYSTEM}/bios_CD_U.bin", f"{CD}/bios_CD_U.bin")} <= set(notes) and not_compared(CD, SYSTEM) not in notes


def test_two_on_their_way_to_one_place(tmp_path):
    b = retro_bench(tmp_path, enabled("snk_neo_geo"))
    geo = f"{BIOS}/snk_neo_geo"
    brings(b, {"snk_neo_geo/fbneo/neogeo.zip": 5, "snk_neo_geo/neogeo.zip": 5})
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy") == [copied(geo, f"{SYSTEM}/fbneo", 1) + LATER]
    assert not_compared(geo, f"{SYSTEM}") in plan.notes


def test_a_copy_whose_file_never_came_fails(tmp_path):
    b = retro_bench(tmp_path, SEGA)
    brings(b, {"sega_cd/bios_CD_U.bin": 128 * KIB, "sega_cd/bios_CD_E.bin": 128 * KIB})
    plan = b.step.plan(b.run, b.earlier)
    arrive(b, {"sega_cd/bios_CD_E.bin": 128 * KIB})
    said = [(outcome.ok, outcome.message) for outcome in b.step.apply(b.run, plan, b.earlier) if CD in outcome.message]
    assert said == [
        (False, f"retroarch: copying {CD} to {SYSTEM}: 1 file the plan listed can't be copied now, or needn't be; run plan again"),
        (True, f"retroarch: copied 1 file from {CD} to {SYSTEM}")]


def test_a_file_cut_short_on_its_way_never_reaches_the_app(tmp_path):
    """A copy that stops leaves the file it was at under its own name (docs/topics/library.md#the-long-copy). In the app's folder it would
    keep the whole one out."""
    b = retro_bench(tmp_path, enabled("snk_neo_geo"))
    brings(b, {"snk_neo_geo/neogeo.zip": 5000})
    plan = b.step.plan(b.run, b.earlier)
    arrive(b, {"snk_neo_geo/neogeo.zip": 1200})
    said = [(outcome.ok, outcome.message) for outcome in b.step.apply(b.run, plan, b.earlier) if "neo_geo" in outcome.message]
    assert said == [(False, f"retroarch: copying {BIOS}/snk_neo_geo to {SYSTEM}/fbneo: 1 file the plan listed can't be copied now, or"
                            " needn't be; run plan again")]
    assert not [path for path in b.dev.remote_files if path.startswith(SYSTEM)]


def test_a_pick_whose_files_never_came_is_said(tmp_path):
    b = ps2_bench(tmp_path)
    brings(b, {"sony_playstation_2/scph90001.bin": 4 * MIB})
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "pick") == [ASKED]
    said = [(outcome.ok, outcome.message) for outcome in b.step.apply(b.run, plan, b.earlier)]
    assert said == [(False, f"armsx2: {ASKED.split('armsx2')[1].strip()}: not all of what the plan counted on came from your library; run"
                            " plan again")]


@pytest.mark.parametrize("name, waits", [("scph39001.bin", True), ("docs/readme.txt", False)])
def test_a_pick_waits_only_for_files_the_app_takes_from_that_folder(tmp_path, name, waits):
    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/scph90001.bin": 4 * MIB})
    brings(b, {"sony_playstation_2/scph90001.bin": 4 * MIB, f"sony_playstation_2/{name}": 4 * MIB})
    [asked] = [each for each in b.step.plan(b.run, b.earlier).asked if "BIOS page" in each.text]
    assert asked.text.endswith("(once copied from your library)") == waits


def test_a_file_that_came_and_wasnt_in_the_plan_isnt_copied(tmp_path):
    b = retro_bench(tmp_path, SEGA)
    brings(b, {"sega_cd/bios_CD_U.bin": 128 * KIB})
    plan = b.step.plan(b.run, b.earlier)
    arrive(b, {"sega_cd/bios_CD_U.bin": 128 * KIB, "sega_cd/bios_CD_E.bin": 128 * KIB})  # new in your library since
    failed = [outcome.message for outcome in b.step.apply(b.run, plan, b.earlier) if not outcome.ok]
    assert failed == [f"retroarch: copying {CD}/bios_CD_E.bin: not in the plan; run plan again"]


def test_a_core_that_looks_in_your_folder_itself_will_find_them(tmp_path):
    b = retro_bench(tmp_path, SEGA)
    b.dev.remote_files[CFG_PATH] = CFG + f'system_directory = "{CD}"\n'.encode()
    assert len(of(b.step.plan(b.run, b.earlier), "warning")) == 1  # nothing for the Sega CD
    brings(b, {"sega_cd/bios_CD_U.bin": 128 * KIB})
    assert of(b.step.plan(b.run, b.earlier), "warning", "copy") == []


@pytest.mark.parametrize("folder", [f"{STORAGE}/BIOS/A", "/sdcard/bios/a", f"{STORAGE}/BIOS//A/"])
def test_a_folder_by_any_of_its_names(folder):
    coming = Arriving({f"{STORAGE}/BIOS/a/Sub/X.bin": 3, f"{STORAGE}/BIOS/ab/y.bin": 4})
    assert coming.added(folder, {"sub/x.BIN": 1, "old": 2}) == {"sub/x.BIN": 3, "old": 2}
    assert coming.added(folder, {}) == {"Sub/X.bin": 3}
    assert coming.holds(folder) and not coming.brings(folder) and coming.brings(f"{folder}/sub/x.bin")
    assert not coming.holds(f"{folder}/su") and coming.holds(STORAGE)
    assert coming.fills(f"{folder}/sub") and not coming.fills(folder)
