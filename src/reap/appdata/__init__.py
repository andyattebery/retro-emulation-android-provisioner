"""reap's stored facts about each app, core and model, and its settings list (docs/architecture.md#modules).

- `scan`: an app's stored scan, data/apps/<app>.scan.json, and what can be asked of its facts;
- `settings`: the settings list, data/settings.json;
- `mapping`: an app's mapping, data/apps/<app>.yaml, and its check against the stored scan and the settings list;
- `model`: a model's stored facts, data/models/<profile>.json, whose two blocks are `controller`'s and `screen`'s;
- `folders`: the folder table, data/folders.json;
- `native`: a native size, a core's for one system or an app's;
- `cores`: a core's stored facts, data/cores/<core>.scan.json;
- `coremap`: a core's mapping, data/cores/<core>.yaml, and its check against the core's options and the settings list;
- `shaders`: an app's shader facts, data/shaders/<app>.json, and a preset as RetroArch loads it;
- `presets`: a shader preset file on a device, by what RetroArch would load from it;
- `themes`: what a frontend's stored scan says of its themes, and what one theme declares;
- `apps`: Apps, which loads each of an app's files once;
- `common`: what those share.

Import from `reap.appdata`: every name the rest of reap uses is here. A new public name is added to its module and here."""

from __future__ import annotations

from reap.appdata.apps import Apps
from reap.appdata.common import BUTTONS, CARD, SLOTS, Probed, data_dir, no_folder, on_the_card, text
from reap.appdata.controller import (
    ARRANGEMENTS,
    LABELS,
    SETTINGS_TABLES,
    SIGNS,
    Arrangement,
    Controller,
    Pad,
    Signal,
    Switch,
    controller_from,
    controller_json,
)
from reap.appdata.coremap import CoreMapping, MappedOption, core_mapping_problems, load_core_mapping, scales
from reap.appdata.cores import CORE_FORMAT, CoreFrame, CoreOption, CoreSource, StoredCore, dump_core, load_core, option_json, save_core
from reap.appdata.folders import FOLDERS_FORMAT, Folders, dump_folders, load_folders, save_folders
from reap.appdata.mapping import (
    BIND_ROUTES,
    ENCODERS,
    FIRST_RUN,
    ROUTES,
    Binds,
    ByHand,
    Chords,
    Emulator,
    FirstRun,
    KeyRef,
    Mapping,
    NeededFile,
    PadName,
    Refusal,
    Reviewed,
    Route,
    Shader,
    SystemFeed,
    SystemFiles,
    ThemeKeys,
    check_mapping,
    load_mapping,
    raw_refusal,
    save_reviewed,
)
from reap.appdata.model import MODEL_FORMAT, StoredModel, dump_model, load_model, model_from, save_model
from reap.appdata.native import Native, native_from, native_json
from reap.appdata.scan import (
    AUTODETECT,
    BASES,
    FORMAT,
    FORMATS,
    KEPT,
    KEYS_FROM,
    KINDS,
    LAYERINGS,
    MADE,
    MOVED_BY,
    ONE_ACTION_FORMATS,
    PURPOSES,
    SCOPES,
    TAKES,
    TYPES,
    VALUES_FROM,
    VOLUMES,
    WHENS,
    WRITTEN,
    _LINE_FORMATS,  # tests/test_settings_formats.py compares it with the format handlers
    Alternative,
    BiosFile,
    Build,
    Carried,
    Command,
    Condition,
    Facts,
    Input,
    Key,
    ListRule,
    Mover,
    Place,
    Read,
    Scan,
    Source,
    StoredScan,
    System,
    TurnsOff,
    Written,
    bool_words,
    check_raw_value,
    command_json,
    data_folder_moves,
    dump_stored,
    find_key,
    input_json,
    is_private,
    key_item,
    key_json,
    load_stored,
    own_files,
    place_item,
    place_json,
    raw_files,
    raw_text,
    same_value,
    save_stored,
    spelled,
    system_item,
    system_json,
    theme_item,
    written_copies,
    you_pick,
)
from reap.appdata.presets import (
    Loaded,
    LoadedPass,
    LoadedTexture,
    Unfollowed,
    chain_problems,
    differences,
    loaded_look,
    loaded_pack,
    loaded_text,
    look_text,
    number_line,
    number_text,
    parse_lines,
    preset_text,
)
from reap.appdata.screen import Screen, ScreenFacts, screen_from, screen_json, stored_rate
from reap.appdata.settings import CARD_REFUSED, NO_SHADER, RULES, SETTING_TYPES, Setting, load_settings, shader_name
from reap.appdata.shaders import (
    PASS_LINES,
    PRESET_EXT,
    SHADERS_FORMAT,
    TEXTURE_LINES,
    WILDCARD,
    OddPreset,
    ResolvedPreset,
    ShaderBuild,
    ShaderFacts,
    ShaderFile,
    ShaderParameter,
    ShaderPass,
    ShaderPreset,
    ShaderTexture,
    ShaderValues,
    UnusablePreset,
    dump_shaders,
    float32,
    load_shaders,
    number,
    resolve_preset,
    save_shaders,
    shader_path,
)
from reap.appdata.themes import THEME_CHOICES, Theme, ThemeChoice, Themes, ThemeWords, UnreadableTheme, read_capabilities, theme_json, theme_line, themes_json
