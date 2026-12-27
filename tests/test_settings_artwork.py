"""Where ES-DE keeps its artwork, from the settings step's plan, and `library.artwork`, which moves it (reap.settings.artwork)."""

import pytest

from reap.errors import DeviceError
from reap.install.grants import Grant
from reap.library.step import ArtworkFolder, LibraryPlan
from reap.run import Outcome, StepPlan
from reap.settings.artwork import artwork_folder, artwork_missed
from reap.settings.step import SettingsStep
from tests.test_settings_formats import ES
from tests.test_settings_step import ES_SETTINGS, ESDE, MANAGE, STORAGE, TREE, bench, install, nova_device, planned, set_lines

CARD_MEDIA = "/storage/1234-ABCD/ES-DE/downloaded_media"


def set_up(tmp_path, dev, outcome="unchanged", config="", library=None, move_files=False):
    """ES-DE's settings step on a device, in a run whose library's steps come with `library`, where that is given."""
    apps = [planned(tmp_path, "esde", ESDE, outcome=outcome, target_sdk=34, permissions=(MANAGE,))]
    b = bench(tmp_path, dev, apps, grants=[Grant(ESDE, "appop", "MANAGE_EXTERNAL_STORAGE")], step=SettingsStep(move_files=move_files),
              config=f"apps: {{obtainium: {{install: false}}, esde: {{{config}}}}}\n"
                     + (f"library: {{command: copy-library, {library}}}\n" if library is not None else ""))
    if library is not None:
        b.earlier["library files"] = StepPlan("library files", data=LibraryPlan())
    b.plan = b.step.plan(b.run, b.earlier)
    b.folder = artwork_folder(b.run, b.plan)
    return b


def esde(tmp_path, dev, **given):
    return set_up(tmp_path, dev, **given).folder.path


@pytest.fixture
def opened():
    """A Nova where ES-DE has been set up, with its data folder picked in ES-DE."""
    dev = nova_device()
    install(dev, ESDE, 34, "3.5.0", uid=10140, requested=(MANAGE,))
    dev.allowed.add((ESDE, "MANAGE_EXTERNAL_STORAGE"))
    dev.grant_table = f"  * UID 10140 holds:\n    UriPermission{{1a2b {TREE}primary%3AES-DE [user 0]}}\n"
    dev.remote_files[ES_SETTINGS] = ES
    return dev


def test_in_its_data_folder(tmp_path, opened):
    assert esde(tmp_path, opened) == f"{STORAGE}/ES-DE/downloaded_media"


def test_where_its_key_says(tmp_path, opened):
    opened.remote_files[ES_SETTINGS] = ES + b'<string name="MediaDirectory" value="/storage/1234-ABCD/Media" />\n'
    assert esde(tmp_path, opened) == "/storage/1234-ABCD/Media"


def test_where_your_config_puts_it_in_this_run(tmp_path, opened):
    def raw(value):
        return f"raw: {{es_settings.xml: {{MediaDirectory: '{value}'}}}}"

    moved = "/storage/1234-ABCD/ES-DE/downloaded_media"
    assert esde(tmp_path / "a", opened, config=raw(moved)) == moved
    assert esde(tmp_path / "b", nova_device(), outcome="install", config=raw(moved)) == moved
    opened.remote_files[ES_SETTINGS] = ES + b'<string name="MediaDirectory" value="/storage/1234-ABCD/Media" />\n'
    assert esde(tmp_path / "c", opened, config=raw("")) == f"{STORAGE}/ES-DE/downloaded_media"


def test_where_its_data_folder_will_be_once_you_pick_it(tmp_path, opened):
    assert esde(tmp_path, opened, config="data_folder: Emulators/ES-DE") == f"{STORAGE}/Emulators/ES-DE/downloaded_media"


def test_before_it_has_ever_been_opened(tmp_path):
    assert esde(tmp_path / "a", nova_device(), outcome="install") == f"{STORAGE}/ES-DE/downloaded_media"
    assert esde(tmp_path / "b", nova_device(), outcome="install", config="data_folder: Emulators/ES-DE") \
        == f"{STORAGE}/Emulators/ES-DE/downloaded_media"


def test_no_frontend_and_one_reap_doesnt_set_up_are_told_apart(tmp_path, opened):
    b = bench(tmp_path / "a", nova_device(), [])
    assert artwork_folder(b.run, b.step.plan(b.run, b.earlier)) == ArtworkFolder(None, "this device has no ES-DE")
    b = bench(tmp_path / "b", opened, [])
    folder = artwork_folder(b.run, b.step.plan(b.run, b.earlier))
    assert folder.path is None and folder.why.startswith("esde is on this device and reap isn't setting it up")


@pytest.fixture
def carded(opened):
    """The same Nova with an SD card in."""
    opened.on("sm list-volumes public", lambda command: "public:179,1 mounted 1234-ABCD\n")
    return opened


def media_lines(b):
    return [line for line in set_lines(b.plan) if "MediaDirectory" in line]


def test_library_artwork_points_es_de_at_the_card_with_es_de_closed(tmp_path, carded):
    carded.remote_files[f"{STORAGE}/ES-DE/downloaded_media/snes/covers/a.png"] = b"a"
    b = set_up(tmp_path, carded, library="artwork: card", move_files=True)
    [line] = media_lines(b)
    assert line.endswith(f"'' -> '{CARD_MEDIA}'   (library.artwork)") and b.folder == ArtworkFolder(CARD_MEDIA)
    assert (f"  {'warning':<16} {'esde':<14} 1 item in {STORAGE}/ES-DE/downloaded_media won't be seen after the change;"
            " reap never moves artwork") in b.plan.lines
    before = len(carded.commands)
    outcomes = b.step.apply(b.run, b.plan, b.earlier)
    assert all(outcome.ok for outcome in outcomes) and artwork_missed(b.run, b.plan) is None
    assert f'<string name="MediaDirectory" value="{CARD_MEDIA}" />'.encode() in carded.remote_files[ES_SETTINGS]
    did = carded.commands[before:]
    assert did.index(f"mkdir -p {CARD_MEDIA}") < did.index(f"am force-stop {ESDE}") < did.index(f"cp {ES_SETTINGS}.reap-tmp {ES_SETTINGS}")
    assert not [command for command in did if command.startswith("mv ")]
    again = set_up(tmp_path, carded, library="artwork: card")
    assert media_lines(again) == [] and again.folder.path == CARD_MEDIA and not [line for line in again.plan.lines if "won't be seen" in line]


def test_library_artwork_brings_it_back_to_internal_storage(tmp_path, opened):
    opened.remote_files[ES_SETTINGS] = ES + f'<string name="MediaDirectory" value="{CARD_MEDIA}" />\n'.encode()
    b = set_up(tmp_path, opened, library="artwork: internal")
    [line] = media_lines(b)
    assert line.endswith(f"'{CARD_MEDIA}' -> '{STORAGE}/ES-DE/downloaded_media'   (library.artwork)")
    assert b.folder.path == f"{STORAGE}/ES-DE/downloaded_media"
    assert "sm list-volumes public" not in opened.commands


@pytest.mark.parametrize("held", [b"", b'<string name="MediaDirectory" value="/sdcard/es-de/downloaded_media/" />\n'])
def test_where_es_de_looks_there_already_nothing_is_written(tmp_path, opened, held):
    opened.remote_files[ES_SETTINGS] = ES + held
    b = set_up(tmp_path, opened, library="artwork: internal")
    assert media_lines(b) == [] and b.folder.path is not None


def test_until_es_de_was_opened_the_artwork_waits(tmp_path):
    dev = nova_device()
    dev.on("sm list-volumes public", lambda command: "public:179,1 mounted 1234-ABCD\n")
    b = set_up(tmp_path / "a", dev, outcome="install", library="artwork: card")
    assert b.folder.path is None and b.folder.why == (
        "library.artwork puts it on the card, and esde makes es_settings.xml, which says so, when you first open it: open esde, then run"
        " reap apply again")
    assert not b.plan.problems
    b = set_up(tmp_path / "b", dev, outcome="install", library="artwork: internal")  # where ES-DE will look by itself
    assert b.folder == ArtworkFolder(f"{STORAGE}/ES-DE/downloaded_media")


def test_a_settings_file_reap_cant_read_holds_the_artwork_back(tmp_path, carded):
    carded.remote_files[ES_SETTINGS] = b"<string name="
    b = set_up(tmp_path, carded, library="artwork: card")
    assert b.folder.path is None and b.folder.why == (
        "library.artwork puts it on the card, and reap can't write esde's es_settings.xml, which says so, in this run")


@pytest.mark.parametrize("volumes, why", [
    ("", "library.artwork is card, and this device has no SD card"),
    ("public:179,1 unmounted null\n", "library.artwork is card, and this device has no SD card"),
    ("public:179,1 mounted 1234-ABCD\npublic:8,1 mounted 9ABC-0123\n",
     "library.artwork is card, and this device has 2 removable volumes, /storage/1234-ABCD and /storage/9ABC-0123"),
])
def test_without_one_card_es_de_is_left_as_it_is(tmp_path, opened, volumes, why):
    opened.on("sm list-volumes public", lambda command: volumes)
    b = set_up(tmp_path, opened, library="artwork: card")
    assert b.folder == ArtworkFolder(None, why) and media_lines(b) == [] and not b.plan.problems


def test_a_raw_media_directory_stands_and_is_noted(tmp_path, carded):
    b = set_up(tmp_path, carded, library="artwork: card", config="raw: {es_settings.xml: {MediaDirectory: /storage/1234-ABCD/Media}}")
    assert b.folder == ArtworkFolder("/storage/1234-ABCD/Media", set_by="apps.esde.raw")
    assert "esde library.artwork: apps.esde.raw sets MediaDirectory instead" in b.plan.notes
    [line] = media_lines(b)
    assert line.endswith("(apps.esde.raw)")


def test_a_run_that_copies_no_artwork_leaves_es_de_alone(tmp_path, carded):
    b = set_up(tmp_path, carded, library="artwork: card, copy: [games]")
    assert media_lines(b) == []
    del b.earlier["library files"]  # as with --no-library
    b.run.values["library"]["copy"] = ["artwork"]
    b.plan = b.step.plan(b.run, b.earlier)
    assert media_lines(b) == [] and "sm list-volumes public" not in carded.commands


def test_a_key_that_wasnt_written_is_seen_before_the_artwork_is_copied(tmp_path, carded):
    b = set_up(tmp_path, carded, library="artwork: card")

    def refused(command):
        raise DeviceError("cp: Permission denied")
    carded.on(f"cp {ES_SETTINGS}.reap-tmp", refused)
    assert Outcome(False, "esde: es_settings.xml: cp: Permission denied") in b.step.apply(b.run, b.plan, b.earlier)
    assert artwork_missed(b.run, b.plan) == "esde doesn't look there yet, since es_settings.xml wasn't written; run plan again"
    del carded.remote_files[ES_SETTINGS]
    assert artwork_missed(b.run, b.plan) is not None
