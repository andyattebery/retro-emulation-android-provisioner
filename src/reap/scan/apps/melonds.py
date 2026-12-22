"""melonDS's scanner: its keys and places, read from melonDS-android's source with the readers in
reap.scan.apps.melondsfamily, which melonDS-android and its forks share, over the generic ones in
reap.scan.apps.android.

At the release's commit it reads the preference screens from pref_main.xml; the settings repository, the
RetroAchievements store and repository, the migrator, the backup manager (its restore takes its keys from the backup
file and is skipped by name) and the gitHubProd update repository for the keys no screen declares; the saves,
save-state and ROM-scan rules; the BIOS verifier; the picker and its persisted grant; the input processor; and the
build files. The tokens below are the facts the places rest on: one that has gone is a
ScanError (docs/topics/scanning.md#building-or-fixing-a-scanner). The private binds file controller_config.json
and the per-ROM rom_data.json are not places: no reap setting reaches them.
"""

from __future__ import annotations

from reap.appdata import Scan
from reap.scan.apps import melondsfamily
from reap.scan.apps.android import CodeFile, Unread
from reap.scan.apps.melondsfamily import (  # the tree melonDS shares with its forks; the tests name these through this module
    APP_CONFIG,
    APP_MODULE,
    ARRAYS,
    BACKUP_MANAGER,
    BIOS_PICKER,
    GITHUB_CONSTANTS,
    GITHUB_MODULE,
    GRADLE,
    INPUT_PROCESSOR,
    MIGRATOR,
    PERMISSIONS,
    PICKER_CONTRACT,
    PKG,
    PREFERENCE_HELPER,
    RA_AUTH,
    RA_REPOSITORY,
    REPOSITORY,
    ROM_LIST,
    ROMS_REPOSITORY,
    SRAM,
    STRINGS,
    THEME_STRINGS,
    THEME_STRINGS_V29,
    UPDATES,
    VERIFIER,
    WORKFLOW,
    BiosPick,
    Spec,
)
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, highest_tag
from reap.scan.tree import Tree

__all__ = [
    "APP_CONFIG", "APP_MODULE", "ARRAYS", "BACKUP_MANAGER", "BIOS_PICKER", "GITHUB_CONSTANTS", "GITHUB_MODULE", "GRADLE",
    "INPUT_PROCESSOR", "MIGRATOR", "PERMISSIONS", "PICKER_CONTRACT", "PREFERENCE_HELPER", "RA_AUTH", "RA_REPOSITORY",
    "REPOSITORY", "ROM_LIST", "ROMS_REPOSITORY", "SRAM", "STRINGS", "THEME_STRINGS", "THEME_STRINGS_V29", "UPDATES",
    "VERIFIER", "WORKFLOW", "SOURCE", "FLAVOR", "SECRETS", "SPEC", "BEYOND", "newest", "is_secret", "scan",
]

SOURCE = "https://github.com/rafaelvcaetano/melonDS-android.git"
FLAVOR = "gitHubProd"
SECRETS = frozenset({"ra_token", "ra_username", "firmware_settings_nickname"})

SPEC = Spec(
    source=SOURCE,
    flavor=FLAVOR,
    named_files=((GITHUB_MODULE, "github"),),
    code_files=(
        CodeFile(REPOSITORY),
        CodeFile(RA_AUTH),
        CodeFile(RA_REPOSITORY),
        CodeFile(MIGRATOR),
        # restore writes whatever keys the backup file holds.
        CodeFile(BACKUP_MANAGER, skip=("restore",)),
        CodeFile(UPDATES, "github"),
    ),
    constants_from=((GITHUB_CONSTANTS, None),),
    # The tokens the saves and states places rest on (docs/topics/scanning.md, melonDS's cases).
    saves_tokens=(
        'preferences.getBoolean("use_rom_dir", true)',
        'preferences.getStringSet("sram_dir", null)',
        "if (!saveNextToRomFile() && getSaveFileDirectory() != null) {",
        "if (rom.parentTreeUri != null) {",
        'File(externalFilesDir, "saves")',
        "uriHandler.getUriTreeDocument(rom.parentTreeUri)",  # getRomParentDirectory: the ROM's own folder
    ),
    rom_branch="if (rom.parentTreeUri != null) {",  # the next line must be the ROM branch's getRomParentDirectory(rom)
    states_tokens=(
        'preferences.getString("save_state_location", "save_dir")!!',
        "SaveStateLocation.SAVE_DIR -> getSaveFileDirectory(rom)",
        'File(context.getExternalFilesDir(null), "savestates")',
    ),
    rom_tokens=(("getRomFromUri(uri, null)", "a ROM opened by URI"), ("getRomFromUri(file.uri, directory.uri)", "a scanned ROM")),
    sram_tokens=(("replaceAfterLast('.', \"sav\"", "the save file's name"),),
    # Every pick goes through the picker and persists its grant: the readable copy of the pick (kept: grant).
    grant_tokens=(
        (PICKER_CONTRACT, "Intent.ACTION_OPEN_DOCUMENT_TREE", "the folder picker"),
        (PICKER_CONTRACT, "Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION", "the folder picker"),
        (PERMISSIONS, "takePersistableUriPermission(", "the grant"),
        (PREFERENCE_HELPER, "persistDirectoryPermissions(", "a screen's pick"),
        (ROM_LIST, "persistDirectoryPermissions(", "the ROM list's pick"),
        (ROM_LIST, "addRomSearchDirectory(", "the ROM list's pick"),
        (BIOS_PICKER, "persistPermissions = true", "the BIOS picker"),
    ),
    bios_places=(BiosPick("DS", "bios_ds", "bios_dir"), BiosPick("DSi", "bios_dsi", "dsi_bios_dir")),
    secrets=SECRETS,
    built=("main", "gitHub", "prod", "gitHubProd", "release"),
    unbuilt=("androidTest", "debug", "gitHubNightly", "nightly", "playStore", "playStoreProd", "test"),
    markers=("sharedpreferences",),
    unread=(
        Unread(PKG + "di/MelonModule.kt", "wiring: which preferences file each class receives; a pin for later"),
        Unread(PKG + "di/MigrationModule.kt", "wiring: which preferences file each class receives; a pin for later"),
        Unread(PKG + "di/RAModule.kt", "wiring: which preferences file each class receives; a pin for later"),
        Unread(PKG + "migrations/Migration34to35.kt", "a one-time upgrade step: renames input_show_soft to soft_input_behaviour"),
        Unread(PKG + "migrations/Migration6to7.kt", "a one-time upgrade step: resets bios_dir, rom_search_dirs and sram_dir to empty sets"),
        Unread(PKG + "ui/settings/PreferenceFragmentHelper.kt", "reads any bound element and writes picks through the element's key; names no key"),
        Unread(PKG + "ui/settings/fragments/GeneralPreferencesFragment.kt", "a screen fragment: it reads by keys its screens declare and writes none"),
        Unread(PKG + "ui/settings/fragments/InputPreferencesFragment.kt", "a screen fragment: it reads by keys its screens declare and writes none"),
    ),
    beyond=("controller_config.json, the binds", "rom_data.json, the per-ROM settings"),
)
BEYOND = SPEC.beyond


def newest(cache: GitCache) -> Release:
    """The highest N.N.N tag on GitHub; beta-N.N.N, alpha-N.N and nightly-release don't fit."""
    return highest_tag(cache, SOURCE, r"(\d+)\.(\d+)\.(\d+)")


def is_secret(name: str) -> bool:
    """The RetroAchievements token and user name, and the DS nickname other players see."""
    return name in SECRETS


def scan(tree: Tree) -> Scan:
    return melondsfamily.scan(SPEC, tree)
