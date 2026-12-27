"""Where ES-DE keeps its artwork, from the settings step's plan, and `library.artwork`, which moves it (reap.settings.artwork)."""

import pytest

from reap.errors import DeviceError
from reap.install.grants import Grant
from reap.library.step import ArtworkFolder, LibraryPlan
from reap.run import Outcome, StepPlan
from reap.settings.artwork import artwork_folder
from reap.settings.step import SettingsStep
from tests.test_settings_formats import ES
from tests.test_settings_step import ES_SETTINGS, ESDE, MANAGE, STORAGE, TREE, bench, install, nova_device, planned, set_lines

CARD_MEDIA = "/storage/1234-ABCD/ES-DE/downloaded_media"


def set_up(tmp_path, dev, outcome="unchanged", config="", library=None, move_files=False,
           grants=(Grant(ESDE, "appop", "MANAGE_EXTERNAL_STORAGE"),)):
    """ES-DE's settings step on a device, in a run whose library's steps come with `library`, where that is given."""
    apps = [planned(tmp_path, "esde", ESDE, outcome=outcome, target_sdk=34, permissions=(MANAGE,))]
    b = bench(tmp_path, dev, apps, grants=grants, step=SettingsStep(move_files=move_files),
              config=f"apps: {{obtainium: {{install: false}}, esde: {{{config}}}}}\n"
                     + (f"library: {{command: copy-library, {library}}}\n" if library is not None else ""))
    if library is not None:
        b.earlier["library files"] = StepPlan("library files", data=LibraryPlan())
    b.plan = b.step.plan(b.run, b.earlier)
    b.folder = artwork_folder(b.run, b.plan)
    assert not [line for line in b.plan.lines if "library.artwork" in line]  # the games step's to say, and to have written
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


def test_library_artwork_points_es_de_at_the_card_with_es_de_closed(tmp_path, carded):
    carded.remote_files[f"{STORAGE}/ES-DE/downloaded_media/snes/covers/a.png"] = b"a"
    b = set_up(tmp_path, carded, library="artwork: card", config="settings: {controls: {layout: nintendo}}")
    assert b.folder.path == CARD_MEDIA
    change, left = b.folder.lines  # ES-DE has a file of its own to write, so the settings step's line says that it's closed
    assert change.startswith("  set              esde           es_settings.xml          MediaDirectory ")
    assert change.endswith(f"'' -> '{CARD_MEDIA}'   (library.artwork)")
    assert left == (f"  {'warning':<16} {'esde':<14} 1 item in {STORAGE}/ES-DE/downloaded_media won't be seen after the change;"
                    " reap never moves artwork")
    b.step.apply(b.run, b.plan, b.earlier)
    assert CARD_MEDIA.encode() not in carded.remote_files[ES_SETTINGS]  # the games step may find that the artwork can't come
    before = len(carded.commands)
    assert b.step.point_artwork(b.run, b.plan) == Outcome(True, "esde: wrote 1 key in es_settings.xml")
    assert f'<string name="MediaDirectory" value="{CARD_MEDIA}" />'.encode() in carded.remote_files[ES_SETTINGS]
    did = carded.commands[before:]
    assert did.index(f"mkdir -p {CARD_MEDIA}") < did.index(f"am force-stop {ESDE}") < did.index(f"cp {ES_SETTINGS}.reap-tmp {ES_SETTINGS}")
    assert not [command for command in did if command.startswith("mv ")]
    again = set_up(tmp_path, carded, library="artwork: card")
    assert again.folder == ArtworkFolder(CARD_MEDIA) and again.step.point_artwork(again.run, again.plan) is None


def test_plan_says_es_de_is_closed_where_the_settings_step_doesnt(tmp_path, carded):
    b = set_up(tmp_path, carded, library="artwork: card", config="settings: {controls: {layout: nintendo}}")
    b.step.apply(b.run, b.plan, b.earlier)
    b = set_up(tmp_path, carded, library="artwork: card", config="settings: {controls: {layout: nintendo}}")
    said = [line for line in b.plan.lines if "writing settings closes" in line] + [line for line in b.folder.lines if "is closed" in line]
    assert said == [f"  {'warning':<16} {'esde':<14} is closed for this change"]


def test_library_artwork_brings_it_back_to_internal_storage(tmp_path, opened):
    opened.remote_files[ES_SETTINGS] = ES + f'<string name="MediaDirectory" value="{CARD_MEDIA}" />\n'.encode()
    b = set_up(tmp_path, opened, library="artwork: internal")
    assert b.folder.lines[0].endswith(f"'{CARD_MEDIA}' -> '{STORAGE}/ES-DE/downloaded_media'   (library.artwork)")
    assert b.folder.path == f"{STORAGE}/ES-DE/downloaded_media" and "sm list-volumes public" not in opened.commands


@pytest.mark.parametrize("held", [b"", b'<string name="MediaDirectory" value="/sdcard/es-de/downloaded_media/" />\n'])
def test_where_es_de_looks_there_already_nothing_is_written(tmp_path, opened, held):
    opened.remote_files[ES_SETTINGS] = ES + held
    b = set_up(tmp_path, opened, library="artwork: internal")
    assert b.folder.lines == () and b.folder.path is not None


def test_until_es_de_was_opened_the_artwork_waits(tmp_path):
    dev = nova_device()
    dev.on("sm list-volumes public", lambda command: "public:179,1 mounted 1234-ABCD\n")
    b = set_up(tmp_path / "a", dev, outcome="install", library="artwork: card")
    assert b.folder == ArtworkFolder(None, "library.artwork puts it on the card, and esde makes es_settings.xml, which says so, when you first"
                                           " open it: open esde, then run reap apply again")
    b = set_up(tmp_path / "b", dev, outcome="install", library="artwork: internal")  # where ES-DE will look by itself
    assert b.folder == ArtworkFolder(f"{STORAGE}/ES-DE/downloaded_media")


def test_a_settings_file_reap_cant_read_holds_the_artwork_back(tmp_path, carded):
    carded.remote_files[ES_SETTINGS] = b"<string name="
    b = set_up(tmp_path, carded, library="artwork: card")
    assert b.folder == ArtworkFolder(None, "library.artwork puts it on the card, and reap can't read esde's es_settings.xml, which says so")


@pytest.mark.parametrize("move_files", [False, True])
def test_a_data_folder_still_to_be_picked_holds_the_artwork_back(tmp_path, carded, move_files):
    """Its settings file is another one after the pick, and --move-files moves the one there is."""
    b = set_up(tmp_path, carded, library="artwork: card", config="data_folder: Frontend", move_files=move_files)
    assert b.folder.path is None and "esde's data folder, which has the es_settings.xml that says so, is still to be picked" in b.folder.why


@pytest.mark.parametrize("volumes, why", [
    ("", "library.artwork is card, and this device has no SD card"),
    ("public:179,1 unmounted null\n", "library.artwork is card, and this device has no SD card"),
    ("public:179,1 mounted 1234-ABCD\npublic:8,1 mounted 9ABC-0123\n",
     "library.artwork is card, and this device has 2 removable volumes, /storage/1234-ABCD and /storage/9ABC-0123"),
])
def test_without_one_card_es_de_is_left_as_it_is(tmp_path, opened, volumes, why):
    opened.on("sm list-volumes public", lambda command: volumes)
    b = set_up(tmp_path, opened, library="artwork: card")
    assert b.folder == ArtworkFolder(None, why) and not b.plan.problems


def test_an_es_de_that_cant_write_to_the_card_is_left_as_it_is(tmp_path, carded):
    carded.allowed.clear()
    b = set_up(tmp_path, carded, library="artwork: card", grants=())
    assert b.folder == ArtworkFolder(None, "library.artwork is card, and esde can't read and write on the card")


def test_a_raw_media_directory_stands(tmp_path, carded):
    b = set_up(tmp_path, carded, library="artwork: card", config="raw: {es_settings.xml: {MediaDirectory: /storage/1234-ABCD/Media}}")
    assert b.folder == ArtworkFolder("/storage/1234-ABCD/Media", set_by="apps.esde.raw")
    b.step.apply(b.run, b.plan, b.earlier)
    assert b.step.point_artwork(b.run, b.plan) is None


def test_a_raw_media_directory_that_wasnt_written_holds_the_copy_back(tmp_path, carded):
    b = set_up(tmp_path, carded, library="", config="raw: {es_settings.xml: {MediaDirectory: /storage/1234-ABCD/Media}}")
    missed = Outcome(False, "esde: es_settings.xml doesn't have MediaDirectory = /storage/1234-ABCD/Media; run plan again")
    assert b.step.point_artwork(b.run, b.plan) == missed
    del carded.remote_files[ES_SETTINGS]
    assert b.step.point_artwork(b.run, b.plan) == missed


def test_a_library_that_copies_no_artwork_leaves_es_de_alone(tmp_path, carded):
    b = set_up(tmp_path, carded, library="artwork: card, copy: [games]")
    assert b.folder.lines == () and b.step.point_artwork(b.run, b.plan) is None and "sm list-volumes public" not in carded.commands


def test_a_key_that_cant_be_written_is_a_failure(tmp_path, carded):
    b = set_up(tmp_path, carded, library="artwork: card")

    def refused(command):
        raise DeviceError("mkdir: Read-only file system")
    carded.on(f"mkdir -p {CARD_MEDIA}", refused)
    assert b.step.point_artwork(b.run, b.plan) == Outcome(False, "esde: es_settings.xml: mkdir: Read-only file system")
