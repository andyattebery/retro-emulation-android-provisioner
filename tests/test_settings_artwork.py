"""Where ES-DE keeps its artwork, from the settings step's plan, and `library.artwork`, which moves it (reap.settings.artwork)."""

import pytest

from reap.access import Access
from reap.errors import DeviceError
from reap.install.grants import Grant
from reap.library.step import ArtworkFolder, LibraryPlan
from reap.run import Outcome, StepPlan
from reap.settings.artwork import artwork_folder, artwork_missed
from reap.settings.step import SettingsStep
from tests.fakes import with_card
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
    return with_card(opened)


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
    assert artwork_missed(b.run, b.plan) == "esde doesn't look there yet, since its es_settings.xml doesn't say so"
    before = len(carded.commands)
    assert b.step.point_artwork(b.run, b.plan) == Outcome(True, "esde: wrote 1 key in es_settings.xml")
    assert f'<string name="MediaDirectory" value="{CARD_MEDIA}" />'.encode() in carded.remote_files[ES_SETTINGS]
    did = carded.commands[before:]
    assert did.index(f"mkdir -p {CARD_MEDIA}") < did.index(f"am force-stop {ESDE}") < did.index(f"cp {ES_SETTINGS}.reap-tmp {ES_SETTINGS}")
    assert not [command for command in did if command.startswith("mv ")]
    again = set_up(tmp_path, carded, library="artwork: card")
    assert again.folder == ArtworkFolder(CARD_MEDIA) and artwork_missed(b.run, b.plan) is None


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
    dev = with_card(nova_device())
    b = set_up(tmp_path / "a", dev, outcome="install", library="artwork: card")
    assert b.folder == ArtworkFolder(None, "library.artwork puts it on the card, and esde makes es_settings.xml, which says so, when you first"
                                           " open it: open esde, then run reap apply again")
    b = set_up(tmp_path / "b", dev, outcome="install", library="artwork: internal")  # where ES-DE will look by itself
    assert b.folder == ArtworkFolder(f"{STORAGE}/ES-DE/downloaded_media")


@pytest.mark.parametrize("given", [
    {}, {"library": "artwork: internal"}, {"library": "artwork: card"}, {"config": "raw: {es_settings.xml: {MediaDirectory: /storage/1234-ABCD/Media}}"},
])
def test_a_settings_file_reap_cant_read_holds_the_artwork_back(tmp_path, carded, given):
    carded.remote_files[ES_SETTINGS] = b"<string name="
    assert set_up(tmp_path, carded, **given).folder == ArtworkFolder(None, "reap can't read esde's es_settings.xml, which says where its artwork is")


@pytest.mark.parametrize("move_files", [False, True])
def test_a_data_folder_still_to_be_picked_holds_the_artwork_back(tmp_path, carded, move_files):
    """Its settings file is another one after the pick, and --move-files moves the one there is."""
    b = set_up(tmp_path, carded, library="artwork: card", config="data_folder: Frontend", move_files=move_files)
    assert b.folder.path is None and "esde's data folder, which has the es_settings.xml that says so, is still to be picked" in b.folder.why


@pytest.mark.parametrize("volumes, why", [
    ("", "this device has no SD card. Put a card in, or"),
    ("public:179,1 mounted 1234-ABCD\npublic:8,1 mounted 9ABC-0123\n",
     "this device has 2 removable volumes, /storage/1234-ABCD and /storage/9ABC-0123, and reap doesn't guess which is the card: take one out, or"),
])
def test_without_one_card_es_de_is_left_as_it_is(tmp_path, opened, volumes, why):
    b = set_up(tmp_path, with_card(opened, volumes), library="artwork: card")
    assert b.folder == ArtworkFolder(None, f"library.artwork (card): {why} set library.artwork to internal") and not b.plan.problems


@pytest.mark.parametrize("model", ["scoped", "legacy"])
def test_an_es_de_that_cant_write_to_the_card_is_left_as_it_is(tmp_path, carded, monkeypatch, model):
    monkeypatch.setattr("reap.settings.step._access", lambda *given: Access(model, True, predicted=True))  # legacy storage reads a card only
    b = set_up(tmp_path, carded, library="artwork: card")
    assert b.folder == ArtworkFolder(None, "library.artwork is card, and esde can't read and write on the card")


def test_a_raw_media_directory_stands(tmp_path, carded):
    b = set_up(tmp_path, carded, library="artwork: card", config="raw: {es_settings.xml: {MediaDirectory: /storage/1234-ABCD/Media}}")
    assert b.folder == ArtworkFolder("/storage/1234-ABCD/Media", set_by="apps.esde.raw")
    assert artwork_missed(b.run, b.plan) == "esde doesn't look there yet, since its es_settings.xml doesn't say so"
    b.step.apply(b.run, b.plan, b.earlier)
    assert artwork_missed(b.run, b.plan) is None
    for damaged in (b"<string name=", None):
        carded.remote_files.update({ES_SETTINGS: damaged}) if damaged else carded.remote_files.pop(ES_SETTINGS)
        assert artwork_missed(b.run, b.plan) is not None


@pytest.mark.parametrize("value, folder", [("Media", f"{STORAGE}/ES-DE/Media"), ("''", f"{STORAGE}/ES-DE/downloaded_media")])
def test_a_raw_media_directory_that_is_relative_or_empty(tmp_path, carded, value, folder):
    b = set_up(tmp_path, carded, library="artwork: card", config=f"raw: {{es_settings.xml: {{MediaDirectory: {value}}}}}")
    assert b.folder == ArtworkFolder(folder, set_by="apps.esde.raw")


def test_a_raw_media_directory_in_a_file_that_moved_with_the_data_folder(tmp_path, carded):
    raw = "raw: {es_settings.xml: {MediaDirectory: /storage/1234-ABCD/Media}}"
    b = set_up(tmp_path, carded, library="", config=f"data_folder: Frontend, {raw}", move_files=True)
    b.step.apply(b.run, b.plan, b.earlier)
    assert ES_SETTINGS not in carded.remote_files and artwork_missed(b.run, b.plan) is None


def test_a_folder_reap_cant_list_or_a_whole_volume_is_no_reason_to_stop(tmp_path, carded):
    carded.remote_files[f"{STORAGE}/ES-DE/downloaded_media/a.png"] = b"a"

    def refused(command):
        raise DeviceError("ls: Permission denied")
    carded.on(f"ls -A1 {STORAGE}/ES-DE/downloaded_media", refused)
    lines = set_up(tmp_path / "a", carded, library="artwork: card").folder.lines
    assert any("can't list" in line for line in lines)
    carded.remote_files[ES_SETTINGS] = ES + f'<string name="MediaDirectory" value="{STORAGE}" />\n'.encode()
    lines = set_up(tmp_path / "b", carded, library="artwork: card").folder.lines
    assert not any("won't be seen" in line for line in lines)


def test_a_library_that_copies_no_artwork_leaves_es_de_alone(tmp_path, carded):
    b = set_up(tmp_path, carded, library="artwork: card, copy: [games]")
    assert b.folder.lines == () and "sm list-volumes public" not in carded.commands


def test_a_key_that_cant_be_written_is_a_failure(tmp_path, carded):
    b = set_up(tmp_path, carded, library="artwork: card")

    def refused(command):
        raise DeviceError("mkdir: Read-only file system")
    carded.on(f"mkdir -p {CARD_MEDIA}", refused)
    assert b.step.point_artwork(b.run, b.plan) == Outcome(False, "esde: es_settings.xml: mkdir: Read-only file system")
