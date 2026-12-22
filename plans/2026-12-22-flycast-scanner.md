# Flycast Scanner Implementation Plan (stage 1)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> Every subagent runs on Opus. Each implementer commits its own task on this branch.

**Goal:** Store Flycast's facts (145 `emu.cfg` keys, one private preference, 8 places), read by a deterministic scanner
from its source, with a mapping that lists its hotkeys and face buttons by hand.

**Architecture:** Two modules in `reap.scan.apps`. `flycastoptions` reads the C++ `Option<…>` declarations as an Android
arm64 build compiles them. `flycast` turns them into keys, reads the places, the build and the version, and runs
`android.sweep` over the Java files. The stored scan is what `reap-scan apps accept flycast` writes; the mapping is
edited by hand.

**Tech Stack:** Python ≥ 3.11, PyYAML, pytest, `git` 2.45+ (maintainers only).

**Spec:** `plans/2026-12-22-flycast-scanner-design.md` (approved 2026-12-22, stage 1 only), with the facts in
`tasks/2026-12-22-flycast-research.md`.

**Not in this plan:** stage 2 (writing the pad's file: `flycast_mapping`, `flycast_binding`, `{controller}`), which waits
for Dolphin's step changes; the one-pick-for-each-system rule (Dolphin's step thread); placing BIOS files.

## Before Task 1

- [ ] **Merge `main` into this branch,** once it holds ARMSX2's work (next line). The user has allowed it: "Yes, they may"
  (2026-12-22, in the orchestration session). In `tasks/backlog.md`, keep both sides' lines.
- [ ] **ARMSX2's scanner is in `main` first,** for Task 1 of `plans/2026-12-22-armsx2-scanner.md` (on its branch today).
  This plan uses three things from it, and was tested with that task's diffs applied:
  - `Tree.release: str | None`, the release's name. Flycast's source names no version, so it's the only place to get one;
  - `Tree.fetch(paths)`, which brings many files in one go. The scan reads about 560;
  - `DictTree(files, release=None)`, for the made-up tree.

  If it lands with another name or shape, `scan` in `flycast.py` and `tree` in `tests/flycast_tree.py` are the two places
  to change.

## After the build

Built 2026-12-22 as `faea125`, `1aecedb`, `1bfcb2a`, with the final review's fixes in `7e73434`. The code blocks below are the plan as
run, except the by-hand lines, which name the controller's own Map button now. What the fixes changed since:

- `SETTERS` also counts each line that opens the screen where a home folder is picked (Flycast 2.3 had a button for it), and
  the Java sweep also looks for `pref_home` and `SaveAndroidSettings`.
- An option defined in `option.h` stops the scan; only its option classes and `extern` lines are read there.

## Global Constraints

- **Files this plan may touch:** `src/reap/scan/apps/flycast.py`, `src/reap/scan/apps/flycastoptions.py`,
  `src/reap/scan/apps/__init__.py`, `src/reap/data/apps/flycast.scan.json`, `src/reap/data/apps/flycast.yaml`,
  `tests/flycast_tree.py`, `tests/test_scan_flycastoptions.py`, `tests/test_scan_flycast.py`, Flycast's own rows in
  `docs/topics/scanning.md`, `settings.md` and `devices.md`, `tasks/`, `plans/`.
- **Never** `src/reap/settings/`, `scan/tree.py`, `scan/gitcache.py`, `scan/cli.py`, or `scan/apps/android.py`.
- **No schema change and no `format` bump.** The stored scan stays at `format` 5. If one seems needed, stop and report.
- **Layers:** `reap.scan` imports only layers 0 to 2 and itself (`tests/test_architecture.py`).
- **Pass every `android.Layout` field explicitly.** The hakuX thread is giving them defaults.
- **Nothing is guessed:** a line, a type, a default or an `#if` the scanner can't read is a `ScanError` naming the file and
  line.
- **Docs hold current facts only.** `docs/spec.md`'s Status and the count sentences ("8 of the 20 apps") are not edited;
  their wording is in the task file for the orchestrator.
- **No network in tests, no device commands.**
- **Both suites before calling a task done,** run at the same time: `uv run pytest -q` and
  `uv run --isolated --python 3.11 pytest -q`.
- **Commits:** on this branch only, a subject line and nothing else. No merge into `main`, no push.

## Review Focus

1. **An option defined outside `option.cpp`.** Its key would be missing with no sign. `option.h`'s `extern` lines are
   compared with what `option.cpp` defines, and every native file is searched for another. Tests: Task 1, the "different
   options: DNS" and `#include` cases; Task 2,
   `test_a_native_file_read_for_nothing_else_may_not_move_the_home_folder_or_define_an_option`.
2. **Flycast gives its home folder a control again.** The `data` place, and the BIOS, saves and states inside it, would be
   wrong. Every setter of the folder or of its preference is counted, in every native and Java file (`SETTERS`). Tests: Task 2, the same
   one and `test_a_home_folder_that_may_move_is_a_scanner_problem`.
3. **A new text key that holds a password.** `reap plan` would print it. A text key named like a secret and not listed stops
   the scan; a switch or a number doesn't. Test: Task 2, `test_a_key_named_like_a_secret_that_isnt_listed_is_a_scanner_problem`.
4. **A new Java file that keeps a preference,** in a Gradle project that isn't at the repository's root, which no test
   covers today. Test: Task 2, `test_the_sweep_reads_a_gradle_project_in_a_subfolder`.
5. **A scan that isn't told its release.** The version must not become `None`. Test: Task 2,
   `test_the_version_is_the_releases_tag`.

## File Structure

| file | holds |
|---|---|
| `src/reap/scan/apps/flycastoptions.py` (new) | `read_options(read)`: every option by its C++ name, with its section, name, type, default, values and line |
| `src/reap/scan/apps/flycast.py` (new) | `SOURCE`, `newest`, `scan(tree)`, `BEYOND`: keys, places, build, version, sweep |
| `src/reap/scan/apps/__init__.py` | one entry in `SCANNERS` |
| `tests/flycast_tree.py` (new) | the made-up source tree both test files use |
| `tests/test_scan_flycastoptions.py`, `tests/test_scan_flycast.py` (new) | the tests |

---

### Task 1: Read the options

**Files:**
- Create: `src/reap/scan/apps/flycastoptions.py`
- Create: `tests/flycast_tree.py`, `tests/test_scan_flycastoptions.py`

**Interfaces:**
- Consumes: `reap.scan.apps.cpp`: `find(lines, token, file, context) -> int`, `strip_comment(line) -> str`,
  `compiled_lines(lines, start, end, condition, file) -> list[tuple[int, str]]`; `DictTree(files, release)`.
- Produces: `read_options(read: Callable[[str], str]) -> dict[str, Option]`, keyed by C++ name, an array's as `Name[0]`;
  `Option(section, name, type, default, values, at)`, where `type` is the C++ type, `default` is text as `emu.cfg` would
  hold it or `None`, `values` is `((number, label), …)` or `None`, and `at` is `path:line`; `KINDS` (C++ type to the stored
  scan's type), `STRING`, `FILES` (the five files it reads) and their paths `OPTION_CPP`, `OPTION_H`, `TYPES_H`, `MAPLE_H`,
  `GDB_H`; `compiled(lines, file, defined, known) -> list[str]`, a file's lines with comments gone and what the build leaves
  out blank.
- Produces for tests: `tests.flycast_tree`: `FILES`, `tree(release="v2.7", **changes)`, `edit(path, old, new)`,
  `line_of(path, text)`.

- [ ] **Step 1: Write the made-up tree,** `tests/flycast_tree.py`:

````python
"""A made-up source tree in the shape of Flycast's at v2.7: the lines its scanner reads, cut
down, with one option of each shape."""

from reap.scan.apps import flycastoptions
from reap.scan.tree import DictTree

OPTION_CPP = """\
#include "option.h"

namespace config {

// Dynarec

Option<bool> DynarecEnabled("Dynarec.Enabled", true);
Option<int> Cable("Dreamcast.Cable", 3);			// TV Composite; not VGA
Option<bool> AutoLoadState("Dreamcast.AutoLoadState");
Option<int, false> SavestateSlot("Dreamcast.SavestateSlot");
OptionString UILanguage("UILanguage", "");
#if HOST_CPU == CPU_ARM
Option<int> AudioBufferSize("aica.BufferSize", 5644);	// 128 ms
#else
Option<int> AudioBufferSize("aica.BufferSize", 2822);	// 64 ms
#endif
Option<bool> AutoLatency("aica.AutoLatency",
#ifdef __ANDROID__
		true
#else
		false
#endif
		);
OptionString AudioBackend("backend", "auto", "audio");
AudioVolumeOption AudioVolume;
RendererOption RendererType;
std::array<Option<int>, 2> CrosshairColor {
	Option<int>("rend.CrossHairColor1"),
	Option<int>("rend.CrossHairColor2"),
};
Option<int64_t> PixelBufferSize("rend.PixelBufferSize", 512_MB);
Option<float> ExtraDepthScale("rend.ExtraDepthScale", 1.f);
#ifdef VIDEO_ROUTING
Option<bool, false> VideoRouting("rend.VideoRouting", false);
#endif
Option<int> GDBPort("Debug.GDBPort", debugger::DEFAULT_PORT);
Option<std::vector<std::string>, false> ContentPath("Dreamcast.ContentPath");
Option<std::string, false> VMUPath("Dreamcast.VMUPath");
Option<std::vector<std::string>, false> SavestatePath("Dreamcast.SavestatePath");
Option<std::string, false> SavePath("Dreamcast.SavePath");
#if defined(__ANDROID__) && !defined(LIBRETRO)
Option<bool, false> UseSafFilePicker("UseSafFilePicker", true);
#endif
Option<float> ProfilerFrameWarningTime("Profiler.FrameWarningTime", 1.0f / 55.0f);
OptionString DNS("DNS", "dns.flyca.st", "network");
Option<int> LocalPort("LocalPort", defaultNaomiServerPort(), "network");
OptionString ISPUsername("ISPUsername", "flycast1", "network");
std::array<std::array<Option<MapleDeviceType>, 2>, 2> MapleExpansionDevices {{
	{{Option<MapleDeviceType>("device1.1", MDT_SegaVMU, "input"),
	Option<MapleDeviceType>("device1.2", MDT_SegaVMU, "input")}},

	{{Option<MapleDeviceType>("device2.1", MDT_None, "input"),
	Option<MapleDeviceType>("device2.2", MDT_None, "input")}},
}};
#ifdef _WIN32
Option<bool, false> UseRawInput("RawInput", false, "input");
#endif
OptionString AchievementsUserName("UserName", "", "achievements");
OptionString AchievementsToken("Token", "", "achievements");

} // namespace config
"""

OPTION_H = """\
#pragma once
#include <string>

namespace config {

#ifdef LIBRETRO
#include "option_lr.h"
#else

template<typename T, bool PerGameOption = true>
class Option : public BaseOption {
public:
	Option(const std::string& name, T defaultValue = T(), const std::string& section = "config")
		: section(section), name(name), value(defaultValue) {
	}

	doSave(const std::string& section, const std::string& name) const
	{
		saveInt(section, name, (int)value);
	}
};
#endif

using OptionString = Option<std::string>;

extern Option<bool> DynarecEnabled;
extern Option<int> Cable;		// 0 -> VGA, 3 -> TV Composite
extern Option<bool> AutoLoadState;
extern Option<int, false> SavestateSlot;
extern OptionString UILanguage;
extern Option<int> AudioBufferSize;	//In samples ,*4 for bytes
extern Option<bool> AutoLatency;
extern OptionString AudioBackend;

class AudioVolumeOption : public Option<int> {
public:
	AudioVolumeOption() : Option<int>("aica.Volume", 100) {};
	float logarithmic_volume_scale = 1.0;
};
extern AudioVolumeOption AudioVolume;

class RendererOption : public Option<RenderType> {
public:
#ifdef LIBRETRO
	RendererOption() : Option<RenderType>("",
#else
	RendererOption() : Option<RenderType>("pvr.rend",
#endif
#if defined(USE_DX11)
			RenderType::DirectX11
#elif defined(USE_DX9)
			RenderType::DirectX9
#elif !defined(USE_OPENGL)
			RenderType::Vulkan
#else
			RenderType::OpenGL
#endif
		) {}
};
extern RendererOption RendererType;
extern std::array<Option<int>, 2> CrosshairColor;
extern Option<int64_t> PixelBufferSize;
extern Option<float> ExtraDepthScale;
#ifdef VIDEO_ROUTING
extern Option<bool, false> VideoRouting;
#endif
extern Option<int> GDBPort;
extern Option<std::vector<std::string>, false> ContentPath;
extern Option<std::string, false> VMUPath;
extern Option<std::vector<std::string>, false> SavestatePath;
extern Option<std::string, false> SavePath;
#if defined(__ANDROID__) && !defined(LIBRETRO)
extern Option<bool, false> UseSafFilePicker;
#endif
extern Option<float> ProfilerFrameWarningTime;
extern OptionString DNS;
extern Option<int> LocalPort;
extern OptionString ISPUsername;
extern std::array<std::array<Option<MapleDeviceType>, 2>, 2> MapleExpansionDevices;
#ifdef _WIN32
extern Option<bool, false> UseRawInput;
#else
constexpr bool UseRawInput = false;
#endif
extern OptionString AchievementsUserName;
extern OptionString AchievementsToken;

} // namespace config
"""

TYPES_H = """\
enum class RenderType {
	OpenGL = 0,
	OpenGL_OIT = 3,
	Vulkan = 4,
	DirectX9 = 1,
	DirectX11 = 2,
};

constexpr size_t operator""_MB(unsigned long long  x)
{
	return x * 1024 * 1024;
}
"""

MAPLE_H = """\
#pragma once

enum MapleDeviceType
{
	MDT_SegaController   =  0,
	MDT_SegaVMU          =  1,
	MDT_None             = 10,
	MDT_RFIDReaderWriter = 11,

	MDT_Count
};
"""

GDB_H = """\
namespace debugger {
	static const int DEFAULT_PORT = 3263;
}
"""

FILES = {
    flycastoptions.OPTION_CPP: OPTION_CPP,
    flycastoptions.OPTION_H: OPTION_H,
    flycastoptions.TYPES_H: TYPES_H,
    flycastoptions.MAPLE_H: MAPLE_H,
    flycastoptions.GDB_H: GDB_H,
}


def tree(release="v2.7", **changes):
    """A `DictTree` over the made-up tree at a release, with named files replaced (`tree(**{path: text})`); a file set
    to None is missing."""
    return DictTree({path: text for path, text in {**FILES, **changes}.items() if text is not None}, release)


def edit(path, old, new):
    """The tree with one file's `old` text replaced by `new`; `old` must be there."""
    assert old in FILES[path], old
    return tree(**{path: FILES[path].replace(old, new)})


def line_of(path, text):
    """`path:line` of the one line of the made-up file that holds `text`."""
    (number,) = [number for number, line in enumerate(FILES[path].splitlines(), 1) if text in line]
    return f"{path}:{number}"
````

- [ ] **Step 2: Write the failing tests,** `tests/test_scan_flycastoptions.py`:

````python
import pytest

from reap.errors import ScanError
from reap.scan.apps.flycastoptions import GDB_H, MAPLE_H, OPTION_CPP, OPTION_H, TYPES_H, Option, read_options
from tests.flycast_tree import FILES, edit, line_of, tree


def options(read=None):
    return read_options(read or tree())


def test_an_option_is_its_section_name_type_and_default():
    got = options()
    assert got["DynarecEnabled"] == Option("config", "Dynarec.Enabled", "bool", "yes", None, line_of(OPTION_CPP, '"Dynarec.Enabled"'))
    assert got["DNS"] == Option("network", "DNS", "std::string", "dns.flyca.st", None, line_of(OPTION_CPP, '"DNS"'))
    assert got["ContentPath"] == Option("config", "Dreamcast.ContentPath", "std::vector<std::string>", "", None, line_of(OPTION_CPP, '"Dreamcast.ContentPath"'))
    assert len(got) == 30


@pytest.mark.parametrize(
    ("name", "default"),
    [
        ("AutoLoadState", "no"),  # none given: the type's zero
        ("SavestateSlot", "0"),
        ("UILanguage", ""),
        ("AutoLatency", "yes"),  # #ifdef __ANDROID__, over six lines
        ("AudioBufferSize", "2822"),  # HOST_CPU isn't CPU_ARM
        ("PixelBufferSize", "536870912"),  # 512_MB
        ("GDBPort", "3263"),  # a constant of another file
        ("ExtraDepthScale", "1"),
        ("ProfilerFrameWarningTime", "0.01818182"),  # 1/55 in the 7 digits Flycast writes
        ("LocalPort", None),  # a function gives it
        ("AudioVolume", "100"),  # an option class
        ("RendererType", "0"),
        ("MapleExpansionDevices[2]", "10"),  # MDT_None
    ],
)
def test_defaults_are_what_emu_cfg_would_hold(name, default):
    assert options()[name].default == default


def test_only_what_an_android_build_compiles_is_read():
    assert not {"VideoRouting", "UseRawInput"} & set(options())
    assert "UseSafFilePicker" in options()


def test_an_array_is_one_option_for_each_element():
    got = options()
    assert [got[f"CrosshairColor[{i}]"].name for i in range(2)] == ["rend.CrossHairColor1", "rend.CrossHairColor2"]
    assert [got[f"MapleExpansionDevices[{i}]"].name for i in range(4)] == ["device1.1", "device1.2", "device2.1", "device2.2"]


def test_an_option_is_reported_at_its_own_line():  # past #ifs, comments and blank lines, and inside an array
    for option in options().values():
        path, _colon, number = option.at.rpartition(":")
        assert f'"{option.name}"' in FILES[path].splitlines()[int(number) - 1], option
    assert options()["AudioBufferSize"].at == line_of(OPTION_CPP, "2822")


def test_enums_have_the_values_android_has():
    got = options()
    assert got["RendererType"].values == (("0", "OpenGL"), ("3", "OpenGL_OIT"), ("4", "Vulkan"))  # no Direct3D
    assert got["MapleExpansionDevices[0]"].values == (("0", "MDT_SegaController"), ("1", "MDT_SegaVMU"), ("10", "MDT_None"), ("11", "MDT_RFIDReaderWriter"))


def test_an_enumerator_without_a_number_counts_on():
    got = options(edit(MAPLE_H, "MDT_RFIDReaderWriter = 11,", "MDT_RFIDReaderWriter,\n\tMDT_Maracas,"))
    assert got["MapleExpansionDevices[0]"].values[-2:] == (("11", "MDT_RFIDReaderWriter"), ("12", "MDT_Maracas"))


@pytest.mark.parametrize(
    ("path", "old", "new", "message"),
    [
        (OPTION_CPP, "#ifdef _WIN32", "#ifdef __HAIKU__", r"option\.cpp:55: #if names __HAIKU__, which this scanner doesn't know"),
        (OPTION_CPP, "HOST_CPU == CPU_ARM", "HOST_CPU == CPU_RISCV", r"option\.cpp:12: #if names CPU_RISCV"),
        (OPTION_CPP, 'Option<bool> AutoLoadState(', 'Option<double> AutoLoadState(', r"option\.cpp:9: an option of type double, which this scanner doesn't know"),
        (OPTION_CPP, '"Dynarec.Enabled", true', '"Dynarec.Enabled", kDefault', r"option\.cpp:7: can't read the default kDefault"),
        (OPTION_CPP, '"device1.1", MDT_SegaVMU', '"device1.1", MDT_Gone', r"option\.cpp:49: MDT_Gone isn't a MapleDeviceType"),
        (OPTION_CPP, 'DynarecEnabled("Dynarec.Enabled", true)', 'DynarecEnabled(kName, true)', r"option\.cpp:7: can't read this option's arguments"),
        (OPTION_CPP, 'DynarecEnabled("Dynarec.Enabled", true)', 'DynarecEnabled("Dynarec.Enabled", true, "config", 1)', r"option\.cpp:7: can't read this option's arguments"),
        (OPTION_CPP, "Option<int, false> SavestateSlot", "Option<int, PER_GAME> SavestateSlot", r"option\.cpp:10: an Option's second argument is PER_GAME, not false"),
        (OPTION_CPP, "AudioVolumeOption AudioVolume;", "LoudnessOption AudioVolume;", r"option\.cpp:25: LoudnessOption isn't an option class of core/cfg/option\.h"),
        (OPTION_CPP, "AudioVolumeOption AudioVolume;", "static int counter = 0;\nAudioVolumeOption AudioVolume;", r"option\.cpp:25: can't read this statement: static int counter = 0"),
        (OPTION_CPP, '\tOption<int>("rend.CrossHairColor2"),', "\tmakeColor(2),", r"option\.cpp:27: can't read the options of CrosshairColor"),
        (OPTION_CPP, 'OptionString DNS("DNS", "dns.flyca.st", "network");\n', "", r"declares and core/cfg/option\.cpp defines different options: DNS"),
        (OPTION_CPP, "} // namespace config\n", "} // namespace config\nint after;\n", r"option\.cpp: the options are no longer all in namespace config"),
        (OPTION_H, "using OptionString = Option<std::string>;", "using OptionString = Option<std::string, false>;", r"option\.h: the string option no longer has"),
        (TYPES_H, 'operator""_MB', 'operator""_MiB', r"types\.h: the size suffix no longer has"),
        (GDB_H, "DEFAULT_PORT = 3263;", "DEFAULT_PORT = kPort;", r"gdb_server\.h: no DEFAULT_PORT"),
        (OPTION_H, 'section = "config")', 'section = kDefaultSection)', r"option\.h: the Option constructor no longer reads"),
        (OPTION_H, 'AudioVolumeOption() : Option<int>("aica.Volume", 100) {};', "AudioVolumeOption();", r"option\.h: AudioVolumeOption no longer names its key"),
        (OPTION_H, "saveInt(section, name, (int)value);", "saveStr(section, name, toString(value));", r"option\.h: how an enum is written no longer has"),
        (OPTION_CPP, "} // namespace config", '#include "option_net.inc"\n} // namespace config', r'option\.cpp:61: #include "option_net\.inc" is among the options'),
        (TYPES_H, "\tDirectX11 = 2,", "\tDirectX11 = 2,\n\tMetal = 7,", r"types\.h: RenderType has Metal, and the scanner doesn't say whether Android builds it"),
        (MAPLE_H, "MDT_None             = 10,", "MDT_None             = kNone,", r"maple_cfg\.h:7: can't read this line of enum MapleDeviceType"),
    ],
)
def test_a_shape_the_reader_doesnt_know_is_a_scanner_problem(path, old, new, message):
    with pytest.raises(ScanError, match=message):
        options(edit(path, old, new))
````

- [ ] **Step 3: Run them and see them fail**

Run: `uv run pytest -q tests/test_scan_flycastoptions.py`
Expected: an import error, `No module named 'reap.scan.apps.flycastoptions'`.

- [ ] **Step 4: Write `src/reap/scan/apps/flycastoptions.py`:**

````python
"""Reading Flycast's options from core/cfg/option.cpp and option.h, as an Android arm64 build takes them.

Every option is one `Option<T, per game>(name, default, section)`, alone, in an array, or in a class of its own in
option.h (the volume, the renderer). Both files are read whole: a statement of another shape, a type, a default or an
#if this reader doesn't know is a scanner problem, and so is an #include among the options, and an option option.h
declares and option.cpp doesn't define. Nothing is guessed and nothing is dropped silently.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import NamedTuple

from reap.errors import ScanError
from reap.scan.apps.cpp import compiled_lines, find, strip_comment

Reader = Callable[[str], str]

OPTION_CPP = "core/cfg/option.cpp"
OPTION_H = "core/cfg/option.h"
TYPES_H = "core/types.h"
MAPLE_H = "core/hw/maple/maple_cfg.h"
GDB_H = "core/debug/gdb_server.h"
FILES = (OPTION_CPP, OPTION_H, TYPES_H, MAPLE_H, GDB_H)

# What an Android arm64 build defines, and every other name the two option files' #ifs may ask for.
DEFINED = frozenset({"__ANDROID__", "USE_OPENGL"})
KNOWN = DEFINED | {"LIBRETRO", "_WIN32", "__APPLE__", "TARGET_UWP", "VIDEO_ROUTING", "USE_OMX", "USE_LUA", "USE_DX9", "USE_DX11"}
CPU = "CPU_ARM64"
CPUS = frozenset({"CPU_X86", "CPU_X64", "CPU_ARM", "CPU_ARM64"})

STRING, LIST = "std::string", "std::vector<std::string>"
KINDS = {"bool": "bool", "int": "int", "int64_t": "int", "float": "float", STRING: "string", LIST: "string"}  # each C++ type, as the stored scan names it
ENUMS = {"RenderType": TYPES_H, "MapleDeviceType": MAPLE_H}
RENDERERS = frozenset({"OpenGL", "OpenGL_OIT", "Vulkan", "Vulkan_OIT"})  # Android's; the DirectX ones aren't built

_TOKEN = re.compile(r"defined\s*\(\s*(\w+)\s*\)|HOST_CPU\s*==\s*(\w+)|(\w+)")
_CONSTRUCTOR = re.compile(r'Option\(const std::string& name, T defaultValue = T\(\), const std::string& section = "(\w+)"\)')
_CLASS = re.compile(r"\bclass (\w+) : public Option<(\w+)>")
_EXTERN = re.compile(r"^extern\b.*?(\w+)\s*;$", re.MULTILINE)
_NAMESPACE = "namespace config {"
_ARRAY = re.compile(r"^std::array<.*>\s*(\w+)\s*\{(.*)\}$", re.DOTALL)
_ELEMENT = re.compile(r"Option<([\w:<>, ]+?)>\(")
_DECLARED = re.compile(r"^(?:Option<(.+?)>|(OptionString))\s+(\w+)\s*\((.*)\)$", re.DOTALL)
_MEMBER = re.compile(r"^(\w+Option)\s+(\w+)$")
_STRING_LITERAL = re.compile(r'^"([^"\\]*)"$')
_WHOLE = re.compile(r"^-?\d+$")
_MEBIBYTES = re.compile(r"^(\d+)_MB$")
_REAL = r"(\d+\.\d*)f?"
_RATIO = re.compile(rf"^{_REAL}(?:\s*/\s*{_REAL})?$")
_CALL = re.compile(r"^\w+\(\)$")
_ENUMERATOR = re.compile(r"^(\w+)(?:\s*=\s*(\d+))?\s*,?$")


class Option(NamedTuple):
    """One option: its section and name in emu.cfg, its C++ type, its default as emu.cfg would hold it (None when a
    function gives it), an enum's values with their labels, and the file and line that declare it."""

    section: str
    name: str
    type: str
    default: str | None
    values: tuple[tuple[str, str], ...] | None
    at: str


def _condition_in(file: str, defined: frozenset[str], known: frozenset[str]) -> Callable[[str, int], bool]:
    """Whether an Android arm64 build takes a #if in `file`. A name the scanner doesn't know is a scanner problem, so
    a new platform can't silently keep or drop a key."""

    def condition(expression: str, number: int) -> bool:
        def value(match: re.Match[str]) -> str:
            inside, cpu, bare = match.groups()
            name, names, holds = (cpu, CPUS, {CPU}) if cpu else (inside or bare, known, defined)
            if name not in names:
                raise ScanError(f"{file}:{number}: #if names {name}, which this scanner doesn't know")
            return str(name in holds)

        text = _TOKEN.sub(value, expression).replace("!", " not ").replace("&&", " and ").replace("||", " or ")
        tokens = text.replace("(", " ( ").replace(")", " ) ").split()
        if not tokens or any(token not in ("True", "False", "not", "and", "or", "(", ")") for token in tokens):
            raise ScanError(f"{file}:{number}: can't read #if {expression.strip()}")
        try:
            return bool(eval(" ".join(tokens), {"__builtins__": {}}))  # only True, False, not, and, or and parentheses remain
        except SyntaxError as exc:
            raise ScanError(f"{file}:{number}: can't read #if {expression.strip()}") from exc

    return condition


def compiled(lines: list[str], file: str, defined: frozenset[str], known: frozenset[str]) -> list[str]:
    """A file's lines without their comments, each where the source has it, blank where a build that defines `defined`
    leaves it out."""
    out = [""] * len(lines)
    for number, line in compiled_lines(lines, 0, len(lines) - 1, _condition_in(file, defined, known), file):
        out[number - 1] = strip_comment(line).strip()
    return out


def _text(lines: list[str], file: str) -> str:
    """An option file's compiled text, so that a position's line is the newlines before it, plus one. A directive is
    blank; one among the options, such as an #include, could bring in more of them, so it's a scanner problem."""
    text = compiled(lines, file, DEFINED, KNOWN)
    inside = False
    for index, line in enumerate(text):
        if line.startswith("#"):
            if inside:
                raise ScanError(f"{file}:{index + 1}: {line} is among the options, and this scanner doesn't follow it")
            text[index] = ""
        inside = inside or line == _NAMESPACE
    return "\n".join(text)


def _line(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def _statements(text: str, start: int, end: int) -> list[tuple[int, str]]:
    """The statements between two positions, each with where it starts: text up to a `;` outside every parenthesis,
    brace and string."""
    out: list[tuple[int, str]] = []
    begin, depth, quoted = start, 0, False
    for position in range(start, end):
        char = text[position]
        if char == '"':
            quoted = not quoted
        elif not quoted and char in "({":
            depth += 1
        elif not quoted and char in ")}":
            depth -= 1
        elif not quoted and char == ";" and depth == 0:
            out.append((begin, text[begin:position]))
            begin = position + 1
    if text[begin:end].strip():
        raise ScanError(f"{OPTION_CPP}:{_line(text, begin + _indent(text[begin:end]))}: a statement never ends")
    return [(at + _indent(statement), statement.strip()) for at, statement in out]


def _indent(text: str) -> int:
    return len(text) - len(text.lstrip())


def _arguments(text: str, where: str) -> list[str]:
    """A C++ argument list split at its commas outside strings and parentheses."""
    arguments, current, depth, quoted = [], "", 0, False
    for char in text:
        if char == '"':
            quoted = not quoted
        elif not quoted and char in "()":
            depth += 1 if char == "(" else -1
        elif not quoted and char == "," and depth == 0:
            arguments.append(current.strip())
            current = ""
            continue
        current += char
    if quoted or depth:
        raise ScanError(f"{where}: can't read this option's arguments")
    return [*arguments, current.strip()]


def _call_end(text: str, start: int, where: str) -> int:
    """The index of the `)` that closes the call whose arguments start at `start`."""
    depth, quoted = 1, False
    for index in range(start, len(text)):
        char = text[index]
        if char == '"':
            quoted = not quoted
        elif not quoted and char in "()":
            depth += 1 if char == "(" else -1
            if depth == 0:
                return index
    raise ScanError(f"{where}: a call never closes")


def _enum(lines: list[str], name: str, file: str) -> dict[str, int]:
    """A C++ enum's enumerators and their numbers, a number left out counting on from the one before."""
    start = next((i for i, line in enumerate(lines) if re.match(rf"^enum (?:class )?{name}\b", line)), None)
    if start is None:
        raise ScanError(f"{file}: no enum {name}")
    values: dict[str, int] = {}
    following = 0
    for index in range(start + 1, len(lines)):
        text = strip_comment(lines[index]).strip()
        if text in ("", "{"):
            continue
        if text.startswith("}"):
            return values
        match = _ENUMERATOR.match(text)
        if match is None:
            raise ScanError(f"{file}:{index + 1}: can't read this line of enum {name}")
        following = int(match.group(2)) if match.group(2) is not None else following
        values[match.group(1)] = following
        following += 1
    raise ScanError(f"{file}: enum {name} never ends")


def read_options(read: Reader) -> dict[str, Option]:
    """Every option the build has, by its C++ name; an array's are `Name[0]` on."""
    lines = {path: read(path).splitlines() for path in FILES}
    header, source = _text(lines[OPTION_H], OPTION_H), _text(lines[OPTION_CPP], OPTION_CPP)
    section = _CONSTRUCTOR.search(header)
    if section is None:
        raise ScanError(f"{OPTION_H}: the Option constructor no longer reads (name, default, section = \"...\")")
    find(lines[OPTION_H], "using OptionString = Option<std::string>;", OPTION_H, "the string option")
    find(lines[OPTION_H], "saveInt(section, name, (int)value);", OPTION_H, "how an enum is written")
    find(lines[TYPES_H], 'operator""_MB', TYPES_H, "the size suffix")
    port = next((m.group(1) for line in lines[GDB_H] if (m := re.search(r"\bDEFAULT_PORT = (\d+);", line))), None)
    if port is None:
        raise ScanError(f"{GDB_H}: no DEFAULT_PORT")
    constants = {"debugger::DEFAULT_PORT": port}
    enums = {name: _enum(lines[file], name, file) for name, file in ENUMS.items()}
    unknown = [label for label in enums["RenderType"] if label not in RENDERERS and not label.startswith("DirectX")]
    if unknown:
        raise ScanError(f"{TYPES_H}: RenderType has {', '.join(unknown)}, and the scanner doesn't say whether Android builds it")

    def option(cpp_type: str, arguments: str, number: int, file: str) -> Option:
        at = f"{file}:{number}"
        base, _comma, per_game = cpp_type.partition(",")
        base = base.strip()
        if per_game.strip() not in ("", "false"):
            raise ScanError(f"{at}: an Option's second argument is {per_game.strip()}, not false")
        args = _arguments(arguments, at)
        literals = [_STRING_LITERAL.match(args[0]), _STRING_LITERAL.match(args[2]) if len(args) == 3 else None]
        if literals[0] is None or len(args) > 3 or (len(args) == 3 and literals[1] is None):
            raise ScanError(f"{at}: can't read this option's arguments")
        default = _default(base, args[1] if len(args) > 1 else None, constants, enums, at)
        return Option(literals[1].group(1) if literals[1] else section.group(1), literals[0].group(1), base, default, _values(enums.get(base)), at)

    classes: dict[str, Option] = {}
    for match in _CLASS.finditer(header):
        name, cpp_type = match.groups()
        head = f"{name}() : Option<{cpp_type}>("
        at = header.find(head)
        if at < 0:
            raise ScanError(f"{OPTION_H}: {name} no longer names its key in its constructor")
        begin, number = at + len(head), _line(header, at)
        classes[name] = option(cpp_type, header[begin : _call_end(header, begin, f"{OPTION_H}:{number}")], number, OPTION_H)

    options: dict[str, Option] = {}
    opening, closing = source.find(_NAMESPACE), source.rfind("}")
    if opening < 0 or source[closing + 1 :].strip():
        raise ScanError(f"{OPTION_CPP}: the options are no longer all in namespace config")
    for at, statement in _statements(source, opening + len(_NAMESPACE), closing):
        number = _line(source, at)
        if match := _MEMBER.match(statement):
            if match.group(1) not in classes:
                raise ScanError(f"{OPTION_CPP}:{number}: {match.group(1)} isn't an option class of {OPTION_H}")
            options[match.group(2)] = classes[match.group(1)]
        elif match := _ARRAY.match(statement):
            options.update(_elements(match.group(1), match.group(2), number + _line(statement, match.start(2)) - 1, option))
        elif match := _DECLARED.match(statement):
            options[match.group(3)] = option(match.group(1) or STRING, match.group(4), number, OPTION_CPP)
        else:
            raise ScanError(f"{OPTION_CPP}:{number}: can't read this statement: {statement.splitlines()[0]}")
    declared = set(_EXTERN.findall(header))
    defined = {name.partition("[")[0] for name in options}
    if declared != defined:
        raise ScanError(f"{OPTION_H} declares and {OPTION_CPP} defines different options: {', '.join(sorted(declared ^ defined))}")
    return options


def _elements(name: str, body: str, number: int, option: Callable[[str, str, int, str], Option]) -> dict[str, Option]:
    """The options of an array, `name[0]` on: every Option<T>(...) in its body, with only braces and commas between."""
    found: dict[str, Option] = {}
    position = 0
    rest = ""
    while match := _ELEMENT.search(body, position):
        rest += body[position : match.start()]
        end = _call_end(body, match.end(), f"{OPTION_CPP}:{number}")
        found[f"{name}[{len(found)}]"] = option(match.group(1), body[match.end() : end], number + _line(body, match.start()) - 1, OPTION_CPP)
        position = end + 1
    if (rest + body[position:]).strip("{}, \n") or not found:
        raise ScanError(f"{OPTION_CPP}:{number}: can't read the options of {name}")
    return found


def _default(cpp_type: str, expression: str | None, constants: dict[str, str], enums: dict[str, dict[str, int]], at: str) -> str | None:
    """A default as emu.cfg would hold it: yes or no, a whole number, a number of up to 7 digits, or the text; None
    when a function gives it. An option given none starts at its type's zero."""
    if cpp_type in enums:
        name = expression.rpartition("::")[2] if expression else None
        if name is not None and name not in enums[cpp_type]:
            raise ScanError(f"{at}: {expression} isn't a {cpp_type}")
        return str(enums[cpp_type][name]) if name is not None else "0"
    if cpp_type not in KINDS:
        raise ScanError(f"{at}: an option of type {cpp_type}, which this scanner doesn't know")
    if expression is None:
        return {"bool": "no", STRING: "", LIST: ""}.get(cpp_type, "0")
    if cpp_type == "bool" and expression in ("true", "false"):
        return "yes" if expression == "true" else "no"
    if cpp_type == STRING and (literal := _STRING_LITERAL.match(expression)):
        return literal.group(1)
    if cpp_type == "float" and (ratio := _RATIO.match(expression)):
        return f"{float(ratio.group(1)) / float(ratio.group(2) or 1):.7g}"
    if cpp_type in ("int", "int64_t"):
        if _WHOLE.match(expression):
            return expression
        if size := _MEBIBYTES.match(expression):
            return str(int(size.group(1)) * 1024 * 1024)
        if expression in constants:
            return constants[expression]
        if _CALL.match(expression):
            return None
    raise ScanError(f"{at}: can't read the default {expression}")


def _values(enum: dict[str, int] | None) -> tuple[tuple[str, str], ...] | None:
    """An enum's values as Flycast on Android has them: no Direct3D renderer, and no count of the devices."""
    if enum is None:
        return None
    kept = [(value, label) for label, value in enum.items() if not label.startswith("DirectX") and not label.endswith("_Count")]
    return tuple((str(value), label) for value, label in sorted(kept))
````

- [ ] **Step 5: Run the tests, then both suites**

Run: `uv run pytest -q tests/test_scan_flycastoptions.py`
Expected: 41 passed.
Then both suites: `main`'s count plus 41 passed, 1 skipped. (With ARMSX2's Task 1 alone on `main` at `7d39458`, that count
is 1213.)

- [ ] **Step 6: Commit**

```bash
git add src/reap/scan/apps/flycastoptions.py tests/flycast_tree.py tests/test_scan_flycastoptions.py
git commit -m "flycast scanner: the options, read from option.cpp and option.h as Android builds them"
```

---

### Task 2: The scanner

**Files:**
- Create: `src/reap/scan/apps/flycast.py`, `tests/test_scan_flycast.py`
- Modify: `src/reap/scan/apps/__init__.py` (the import and `SCANNERS`), `tests/flycast_tree.py`

**Interfaces:**
- Consumes: Task 1's `read_options`, `compiled`, `Option`, `KINDS`, `STRING`, `FILES`, `OPTION_CPP`; `android.sweep(tree, spec, parsed, opened,
  *, layout)`, `android.Spec`, `android.Layout`, `android.Unread`; `release.pack_release`; `tree.release`, `tree.fetch`, `tree.paths`.
- Produces: `flycast.SOURCE`, `flycast.PACK_ID`, `flycast.CFG` (`"emu.cfg"`), `flycast.BEYOND`,
  `flycast.newest(cache, http=None, pack_dir=None) -> Release`, `flycast.scan(tree) -> Scan`, and
  `SCANNERS["flycast"]`.

- [ ] **Step 1: Add the rest of the made-up tree** to `tests/flycast_tree.py`:
  1. the import line becomes `from reap.scan.apps import flycast, flycastoptions`;
  2. these constants go between `GDB_H` and `FILES`:

````python
CFG_CPP = """\
bool open()
{
	const char* filename = "emu.cfg";
	std::string config_path_read = get_readonly_config_path(filename);
	cfgPath = get_writable_config_path(filename);
}
"""

INI_H = """\
template<>
inline void IniFile::set(const std::string& section, const std::string& entry, bool value, bool transient) {
	setRaw(section, entry, value ? "yes" : "no", transient);
}
template<>
inline void IniFile::set(const std::string& section, const std::string& entry, float value, bool transient)
{
	ss.precision(7);
}
"""

INI_CPP = """\
void IniFile::load(const std::string& data, bool cEscape)
{
	for (std::string line; std::getline(fss, line); cline++)
	{
			if (entry.empty()) {
				continue;
			}
			set(curSection, entry, value);
	}
}

void IniFile::save(std::string& data) const
{
	for (const auto& [sectionName, section] : sections)
	{
		for (const auto& [name, entry] : section.entries)
			ss << name << " = " << entry.value << std::endl;
	}
}
"""

OSLIB = """\
std::string getVmuPath(const std::string& port, bool save)
{
	if (!config::VMUPath.get().empty())
		return fullpath;
	std::string wpath = get_writable_data_path(vmuName);
}

std::string getArcadeFlashPath()
{
	if (!config::SavePath.get().empty())
		return config::SavePath.get() + "/" + settings.content.fileName;
	else
		return get_game_save_prefix();
}

std::string findFlash(const std::string& prefix, const std::string& names)
{
		for (const auto& path : config::BiosPath.get())
			return fullpath;
		std::string fullpath = get_readonly_data_path(name);
		for (const auto& path : config::ContentPath.get())
			return fullpath;
}

std::string findNaomiBios(const std::string& name)
{
	for (const auto& path : config::BiosPath.get())
		return fullpath;
	std::string fullpath = get_readonly_data_path(name);
	for (const auto& path : config::ContentPath.get())
		return fullpath;
}

std::string getSavestatePath(int index, bool writable)
{
	for (const auto& userPath : config::SavestatePath.get())
		return fullpath;
	return get_writable_data_path(state_file);
}
"""

STDCLASS = """\
void set_user_config_dir(const std::string& dir)
{
	user_config_dir = dir;
}

void set_user_data_dir(const std::string& dir)
{
	user_data_dir = dir;
}

std::string get_game_save_prefix()
{
	return get_writable_data_path(settings.content.fileName);
}
"""

STDCLASS_H = """\
void set_user_config_dir(const std::string& dir);
void set_user_data_dir(const std::string& dir);
"""

NVMEM = """\
static std::string getRomPrefix()
{
	switch (settings.platform.system)
	{
	case DC_PLATFORM_DREAMCAST:
		return "dc_";
	case DC_PLATFORM_NAOMI:
		return "naomi_";
	}
}

bool loadFiles()
{
	if (sys_rom->Load(getRomPrefix(), "%boot.bin;%bios.bin", "bootrom"))
		return true;
}
"""

EMULATOR_CPP = """\
	switch (platform)
	{
	case DC_PLATFORM_DREAMCAST:
		settings.platform.ram_size = config::RamMod32MB ? 32_MB : 16_MB;
		settings.platform.bios_size = 2_MB;
		settings.platform.flash_size = 128_KB;
		break;
	case DC_PLATFORM_NAOMI:
		settings.platform.bios_size = 2_MB;
		break;
	case DC_PLATFORM_ATOMISWAVE:
		settings.platform.bios_size = 128_KB;
		break;
	}
"""

NAOMI_ROMS = """\
const BIOS_t BIOS[] =
{
	{
		"hod2bios",
		{
			{ 1, "epr-21329.ic27", 0x000000, 0x200000, 0xe2f4bba4 },
		}
	},
	{
		"naomi",
		{
			//ROM_SYSTEM_BIOS( 0, "bios0", "epr-21576h (Japan)" )
			{ 0, "epr-21576h.ic27", 0x000000, 0x200000, 0xd4895685 },
		}
	},
	{
		"naomigd",
		{
			{ 0, "epr-21576h.ic27", 0x000000, 0x200000, 0xd4895685 },
		},
	},
	{
		"naomi-jp-d",	// for marstv
		{
			{ 0, "epr-21576d.ic27", 0x000000, 0x200000, 0x3b2afa7b },
		},
		"naomi",
	},
	{
		nullptr
	}
};

const Game Games[] =
{
    // The House of the Dead 2
    {
        "hotd2",
        nullptr,
        "House of the Dead 2 (USA)",
        0x0a800000,
        0xffffffff,
        "hod2bios",
        M2,
        ROT0,
        {
            { "epr-21585.ic22", 0x0000000, 0x0200000, 0xb23d1a0c },
        }
    },
    // Mars TV
    {
        "marstv",
        nullptr,
        "Mars TV (Japan)",
        0x08000000,
        0x280b8ef5,
        "naomi-jp-d",
        M2,
        ROT0,
        {
            { "epr-22993.ic22", 0x0000000, 0x0400000, 0x0a0a0a0a },
        }
    },
};
"""

NAOMI_CART = """\
	std::string path = hostfs::findNaomiBios(arch_name + ".zip");
	if (path.empty())
		path = hostfs::findNaomiBios(arch_name + ".7z");
	const char *bios = "naomi";
"""

SETTINGS_UI = """\
static void managePathListCallback(const std::string& selection)
{
        g_currentPathList->push_back(selection);
}

static void managePathList(const char* label, const char *popupName, std::vector<std::string>& paths, const char* helpText)
{
		bool supported = hostfs::addStorage(true, false, T(popupName), [](bool cancelled, std::string selection) {
}

static void addContentPathCallback(const std::string& path)
{
		contentPath.push_back(path);
}

void addContentPath(bool start)
{
    	bool supported = hostfs::addStorage(true, false, title, [](bool cancelled, std::string selection) {
}

void gui_settings_general()
{
    managePathList(T("BIOS Folders"), T("Select a BIOS folder"), config::BiosPath.get(),
    		T("Folders containing BIOS files (e.g. dc_boot.bin or dc_bios.bin) and arcade BIOS"));
#if !defined(__ANDROID__)
    manageSinglePath(T("VMU Folder"), T("Select the VMU folder"), config::VMUPath,
    		T("Folder where VMU (.bin) saves are stored"));
    manageSinglePath(T("Game Save Folder"), T("Select the game save folder"), config::SavePath,
    		T("Folder for game save data (e.g. arcade NVRAM)"));
#endif
}
"""

GUI = """\
static bool systemdir_selected_callback(bool cancelled, std::string selection)
{
	set_user_config_dir(selection);
	set_user_data_dir(data_path);
}
"""

NULLDC = """\
		if (!config::open())
		{
			gui_open_onboarding();
		}
"""

GAMEPAD = """\
std::string GamepadDevice::make_mapping_filename(bool instance, int system, bool perGame /* = false */)
{
	std::string mapping_file = api_name() + "_" + name();
}
"""

CONFIG_JAVA = """\
package com.flycast.emulator.config;

public class Config {
	public static final String pref_home = "home_directory";
}
"""

ACTIVITY = """\
import android.content.SharedPreferences;

public abstract class BaseGLActivity extends Activity {
    protected SharedPreferences prefs;

    protected void onCreate(@Nullable Bundle savedInstanceState) {
        prefs = PreferenceManager.getDefaultSharedPreferences(this);
        String homeDir = prefs.getString(Config.pref_home, "");
        if (homeDir.isEmpty()) {
            homeDir = getDefaultHomeDir();
            prefs.edit().putString(Config.pref_home, homeDir).apply();
        }
        dlgAlert.setMessage(getResources().getString(R.string.init_failed_message) + message);
    }

    private String getDefaultHomeDir() {
        File dir = getExternalFilesDir(null);
        if (dir == null)
            dir = getFilesDir();
        return dir.getAbsolutePath();
    }
}
"""

APPLICATION = """\
import android.content.SharedPreferences;

public class Emulator extends Application {
    public void SaveAndroidSettings(String homeDirectory)
    {
        SharedPreferences prefs = PreferenceManager.getDefaultSharedPreferences(this);
        prefs.edit()
                .putString(Config.pref_home, homeDirectory).apply();
    }
}
"""

STORAGE = """\
    public void onAddStorageResult(Intent data)
    {
                activity.getContentResolver().takePersistableUriPermission(uri, storageIntentPerms);
            addStorageCallback(uri.toString());
    }

    public boolean addStorage(boolean isDirectory, boolean writeAccess, String description, String mimeType)
    {
        Intent intent = new Intent(isDirectory ? Intent.ACTION_OPEN_DOCUMENT_TREE : Intent.ACTION_OPEN_DOCUMENT);
    }
"""

ANDROID_CPP = """\
		set_user_config_dir(path);
		add_system_data_dir(path);
		std::string data_path = path + "data/";
		set_user_data_dir(data_path);
		if (!make_directory(data_path))
			set_user_data_dir(path);

	if (get_readonly_config_path("emu.cfg") == "emu.cfg") {
		set_user_config_dir(filesPath);
	}
"""

ANDROID_PAD = """\
	if (Arcade)
	{
		set_button(DC_BTN_A, AKEYCODE_BUTTON_A);
		set_button(DC_BTN_C, AKEYCODE_BUTTON_X);
	}
	else
	{
		set_button(DC_BTN_A, AKEYCODE_BUTTON_A);
		set_button(DC_BTN_X, AKEYCODE_BUTTON_X);
	}
"""

GRADLE = """\
fun gitVersionName(): String {
    return providers.exec {
        commandLine("git", "describe", "--tags", "--always")
    }.standardOutput.asText.get().trim()
}

android {
    defaultConfig {
        applicationId = "com.flycast.emulator"
        minSdk = 21
        targetSdk = 35
        versionCode = 8
        versionName = gitVersionName()
    }
}
"""

SETTINGS_GRADLE = """\
rootProject.name = "Flycast"
include(":flycast")
"""

RECEIVER = """\
import android.content.SharedPreferences;
"""
````

  3. these entries go at the end of `FILES`:

```python
    flycast.CFG_CPP: CFG_CPP,
    flycast.INI_H: INI_H,
    flycast.INI_CPP: INI_CPP,
    flycast.OSLIB: OSLIB,
    flycast.STDCLASS: STDCLASS,
    flycast.STDCLASS_H: STDCLASS_H,
    flycast.NVMEM: NVMEM,
    flycast.EMULATOR_CPP: EMULATOR_CPP,
    flycast.NAOMI_ROMS: NAOMI_ROMS,
    flycast.NAOMI_CART: NAOMI_CART,
    flycast.SETTINGS_UI: SETTINGS_UI,
    flycast.GUI: GUI,
    flycast.NULLDC: NULLDC,
    flycast.GAMEPAD: GAMEPAD,
    flycast.CONFIG_JAVA: CONFIG_JAVA,
    flycast.ACTIVITY: ACTIVITY,
    flycast.APPLICATION: APPLICATION,
    flycast.STORAGE: STORAGE,
    flycast.ANDROID_CPP: ANDROID_CPP,
    flycast.ANDROID_PAD: ANDROID_PAD,
    flycast.GRADLE: GRADLE,
    flycast.LAYOUT.settings: SETTINGS_GRADLE,
    flycast.JAVA + "RetroAchievementsHostOverrideReceiver.java": RECEIVER,
    flycast.STUDIO + "flycast/src/debug/res/values/strings.xml": "<resources/>",
    flycast.STUDIO + "flycast/src/androidTest/java/com/flycast/emulator/AndroidStorageTest.java": "import android.content.SharedPreferences;\n",
```

- [ ] **Step 2: Write the failing tests,** `tests/test_scan_flycast.py`:

````python
import json
import re

import pytest

from reap.appdata import Alternative, BiosFile, Build, Input, Mover, Place, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.pack.fetch import PACK_API
from reap.scan.apps import SCANNERS, flycast
from reap.scan.apps.flycastoptions import OPTION_CPP, OPTION_H
from tests.fakenet import FakeWeb
from tests.flycast_tree import FILES, edit, line_of, tree

CFG = flycast.CFG
PREFS = "com.flycast.emulator_preferences.xml"
HOME = (Alternative("data", "data"),)


def keys_of(scan, file=CFG):
    return {key.key: key for key in scan.facts.keys if key.file == file}


def test_the_scanner_is_registered():
    assert SCANNERS["flycast"] is flycast
    assert flycast.SOURCE == "https://github.com/flyinghead/flycast.git"


def test_keys_come_with_types_defaults_and_values():
    keys = keys_of(flycast.scan(tree()))
    assert len(keys) == 30
    assert (keys["config", "Dynarec.Enabled"].type, keys["config", "Dynarec.Enabled"].default) == ("bool", "yes")
    assert keys["config", "rend.PixelBufferSize"].type == "int"
    assert keys["config", "pvr.rend"].type == "enum"
    assert keys["config", "pvr.rend"].values[0] == ("0", "OpenGL")
    assert keys["config", "Dreamcast.ContentPath"].type == "string"  # a list, joined by ;
    assert keys["network", "LocalPort"].default is None


def test_a_string_the_settings_screen_shows_as_one_folder_is_a_path():
    keys = keys_of(flycast.scan(tree()))
    assert [name for name, key in keys.items() if key.type == "path"] == [("config", "Dreamcast.SavePath"), ("config", "Dreamcast.VMUPath")]


def test_secrets():
    keys = keys_of(flycast.scan(tree()))
    assert {name for name, key in keys.items() if key.secret} == {("achievements", "Token"), ("achievements", "UserName"), ("network", "ISPUsername")}


def test_a_key_named_like_a_secret_that_isnt_listed_is_a_scanner_problem():
    for name in ("ServerPassword", "DCNetPasswd", "ApiKey", "StreamKey", "Login", "AuthCode", "RAUser", "AccessToken"):
        with pytest.raises(ScanError, match=rf"network\.{name} is named like a secret"):
            flycast.scan(edit(OPTION_CPP, '"DNS", "dns.flyca.st"', f'"{name}", ""'))
    with pytest.raises(ScanError, match=r"option\.cpp: no longer has achievements\.Token, which the scanner keeps secret"):
        flycast.scan(edit(OPTION_CPP, '("Token", ""', '("Tok", ""'))


def test_a_switch_named_like_a_secret_is_no_secret():
    assert not keys_of(flycast.scan(edit(OPTION_CPP, '"Dreamcast.AutoLoadState"', '"aica.BypassDSP"')))["config", "aica.BypassDSP"].secret


def test_an_option_with_no_name_is_no_key():  # it lives in memory only: the load drops an entry with no name
    keys = keys_of(flycast.scan(edit(OPTION_CPP, '"Dreamcast.AutoLoadState"', '""')))
    assert len(keys) == 29 and ("config", "") not in keys


def test_two_options_with_one_key_are_a_scanner_problem():
    with pytest.raises(ScanError, match=r"option\.cpp:9: config\.Dynarec\.Enabled is declared twice"):
        flycast.scan(edit(OPTION_CPP, '"Dreamcast.AutoLoadState"', '"Dynarec.Enabled"'))


def test_the_home_folder_is_fixed_and_its_preference_private():
    scan = flycast.scan(tree())
    assert scan.facts.places["data"] == Place("folder", purpose="data", at=(Alternative("app_external"), Alternative("private", when="fallback")))
    assert scan.facts.places[PREFS] == Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{PREFS}"),))
    assert keys_of(scan, PREFS)[("home_directory",)].type == "path"


@pytest.mark.parametrize(
    ("path", "old", "new", "message"),
    [
        (flycast.ANDROID_CPP, "\t\tset_user_config_dir(filesPath);\n", "\t\tset_user_config_dir(filesPath);\n\t\tset_user_config_dir(picked);\n", r"Android\.cpp: sets the home or data folder 5 times \(1, 4, 6, 9, 10\), not 4, so it may no longer be fixed"),
        (flycast.GUI, "\tset_user_data_dir(data_path);\n", "\tset_user_data_dir(data_path);\n\tset_user_data_dir(other);\n", r"gui\.cpp: sets the home or data folder 3 times"),
        (flycast.GUI, "\tset_user_config_dir(selection);\n", "", r"gui\.cpp: sets the home or data folder 1 times \(3\), not 2"),
        (flycast.STDCLASS, "std::string get_game_save_prefix()", "void move_home(const std::string& dir) { set_user_config_dir(dir); set_user_data_dir(dir); }\nstd::string get_game_save_prefix()", r"stdclass\.cpp: sets the home or data folder 4 times"),
        (flycast.SETTINGS_UI, "        g_currentPathList->push_back(selection);", "        set_user_config_dir(selection); g_currentPathList->push_back(selection);", r"settings_general\.cpp: sets the home or data folder 1 times \(3\), not 0"),
        (flycast.NULLDC, "\t\t\tgui_open_onboarding();\n", "\t\t\tgui_open_onboarding();\n\t\tgui_open_onboarding();\n", r"nullDC\.cpp: opens onboarding, which picks a home folder, 2 times, not once"),
        (flycast.ACTIVITY, "File dir = getExternalFilesDir(null);", "File dir = getExternalMediaDirs()[0];", r"BaseGLActivity\.java: the default home folder no longer has"),
        (flycast.CONFIG_JAVA, "pref_home", "pref_root", r"Config\.java: no pref_home"),
        (flycast.ACTIVITY, "            homeDir = getDefaultHomeDir();", '            homeDir = getDefaultHomeDir();\n            prefs.getBoolean("first_run", true);', r'BaseGLActivity\.java:11: reads or writes a preference this scanner doesn\'t know'),
        (flycast.APPLICATION, "Config.pref_home, homeDirectory", "Config.pref_other, homeDirectory", r"Emulator\.java:8: reads or writes a preference this scanner doesn't know: Config\.pref_other"),
        (flycast.ACTIVITY, "R.string.init_failed_message", '"init_failed_message"', r'BaseGLActivity\.java:13: reads or writes a preference this scanner doesn\'t know: "init_failed_message"'),
        # a folder the user picked, kept in the known preference; a getter of another receiver, its name on the next line
        (flycast.ACTIVITY, "    private String getDefaultHomeDir() {", "    void picked(String folder) {\n        prefs.edit().putString(Config.pref_home, folder).apply();\n    }\n\n    private String getDefaultHomeDir() {", r"BaseGLActivity\.java: writes the home folder's preference 2 times, not once"),
        (flycast.ACTIVITY, "            homeDir = getDefaultHomeDir();", '            homeDir = getDefaultHomeDir();\n            other.getBoolean(\n                    "first_run", true);', r'BaseGLActivity\.java:12: reads or writes a preference this scanner doesn\'t know: "first_run"'),
    ],
)
def test_a_home_folder_that_may_move_is_a_scanner_problem(path, old, new, message):
    with pytest.raises(ScanError, match=message):
        flycast.scan(edit(path, old, new))


@pytest.mark.parametrize("path", ["core/ui/mover.cpp", "core/ui/mover.h", flycast.NATIVE + "mover.cpp"])
def test_a_native_file_read_for_nothing_else_may_not_move_the_home_folder_or_define_an_option(path):
    for line in ("set_user_config_dir(picked);", "set_user_data_dir(picked);"):
        with pytest.raises(ScanError, match=rf"{re.escape(path)}: sets the home or data folder 1 times \(2\), not 0"):
            flycast.scan(tree(**{path: f"// new\n{line}\n"}))
    for line in ('config::Option<bool> Voice("DCNetVoice", true, "network");', 'OptionString Voice("DCNetVoice");', "class VoiceOption : public config::Option<bool> {"):
        with pytest.raises(ScanError, match=rf"{re.escape(path)}:2: defines an option, and this scanner reads them in core/cfg/option\.cpp alone"):
            flycast.scan(tree(**{path: f"// new\n{line}\n"}))
    flycast.scan(tree(**{path: "// set_user_config_dir(picked);\n", "core/windows/mover.cpp": "set_user_config_dir(picked);\n"}))  # a comment, and a file Android doesn't build


@pytest.mark.parametrize("path", [flycast.GUI, flycast.ANDROID_CPP, flycast.STDCLASS])
def test_a_file_that_sets_the_home_folder_may_not_define_an_option(path):
    with pytest.raises(ScanError, match=rf"{re.escape(path)}:\d+: defines an option"):
        flycast.scan(tree(**{path: FILES[path] + 'static config::Option<bool> Voice("DCNetVoice", true, "network");\n'}))


def test_the_config_file_keeps_what_flycast_doesnt_know():
    scan = flycast.scan(tree())
    assert scan.facts.places[CFG] == Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", CFG),))
    with pytest.raises(ScanError, match=r"ini\.cpp: the save no longer has"):
        flycast.scan(edit(flycast.INI_CPP, "for (const auto& [name, entry] : section.entries)", "for (const auto *option : options)"))
    with pytest.raises(ScanError, match=r"ini\.h: how a bool is written no longer has"):
        flycast.scan(edit(flycast.INI_H, '"yes" : "no"', '"true" : "false"'))


def test_the_game_and_bios_folders_are_picked_and_the_grant_kept():
    places = flycast.scan(tree()).facts.places
    assert places["roms"] == Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    assert (places["bios"].purpose, places["bios"].at, places["bios"].moved_by) == ("bios", HOME, (Mover("picker", kept="grant"),))
    with pytest.raises(ScanError, match=r"AndroidStorage\.java: the folder picker no longer has"):
        flycast.scan(edit(flycast.STORAGE, "takePersistableUriPermission(uri, storageIntentPerms)", "grantUriPermission(uri)"))


def test_the_bios_folder_holds_the_boot_rom_and_the_sets_games_ask_for():
    boot = (BiosFile("dc_boot.bin", (2097152,)), BiosFile("dc_bios.bin", (2097152,)))
    # naomigd is in the table and no game asks for it; naomi-jp-d is a name for naomi's file
    assert flycast.scan(tree()).facts.places["bios"].holds == (*boot, BiosFile("hod2bios.zip"), BiosFile("naomi.zip"))
    commented = edit(flycast.NAOMI_ROMS, '        "hod2bios",\n        M2,', '        "hod2bios",    // Export only\n        M2,')
    assert flycast.scan(commented).facts.places["bios"].holds == (*boot, BiosFile("hod2bios.zip"), BiosFile("naomi.zip"))
    with pytest.raises(ScanError, match=r"naomi_roms\.cpp: no game asks for hod2bios, or the game list reads differently now"):
        flycast.scan(edit(flycast.NAOMI_ROMS, '        "hod2bios",\n        M2,', '        "hod2bios", M2,'))


def test_a_bios_pick_android_doesnt_show_is_a_scanner_problem():
    row = '    managePathList(T("BIOS Folders"), T("Select a BIOS folder"), config::BiosPath.get(),\n'
    with pytest.raises(ScanError, match=r"settings_general\.cpp: the BIOS folders' pick no longer has"):
        flycast.scan(edit(flycast.SETTINGS_UI, row, f"#if !defined(__ANDROID__)\n{row}#endif\n"))


@pytest.mark.parametrize(
    ("path", "old", "new", "message"),
    [
        (flycast.NVMEM, '"%boot.bin;%bios.bin"', "names", r"no longer give the Dreamcast BIOS's names and size"),
        (flycast.EMULATOR_CPP, "16_MB;\n\t\tsettings.platform.bios_size = 2_MB;\n", "16_MB;\n", r"no longer give the Dreamcast BIOS's names and size"),  # NAOMI's isn't taken for it
        (flycast.NAOMI_CART, '".7z"', '".rar"', r"naomi_cart\.cpp: a NAOMI BIOS set no longer has"),
        (flycast.NAOMI_ROMS, '\t\t"naomi",\n\t\t{', '\t\t"naomi1",\n\t\t{', r"naomi_roms\.cpp: the BIOS table has no naomi"),
        (flycast.OSLIB, "std::string fullpath = get_readonly_data_path(name);\n\tfor", "std::string fullpath = get_bios_path(name);\n\tfor", r"oslib\.cpp: std::string findNaomiBios\( no longer has 'get_readonly_data_path\(name\)'"),
    ],
)
def test_a_changed_bios_lookup_is_a_scanner_problem(path, old, new, message):
    with pytest.raises(ScanError, match=message):
        flycast.scan(edit(path, old, new))


def test_saves_move_by_a_key_and_states_dont():
    places = flycast.scan(tree()).facts.places
    assert places["vmus"] == Place("folder", purpose="saves", at=HOME, moved_by=(Mover("key", file=CFG, key=("config", "Dreamcast.VMUPath")),))
    assert places["arcade_saves"] == Place("folder", purpose="saves", at=HOME, moved_by=(Mover("key", file=CFG, key=("config", "Dreamcast.SavePath")),))
    assert places["states"] == Place("folder", purpose="states", at=HOME)
    with pytest.raises(ScanError, match=r"oslib\.cpp: std::string getVmuPath\( no longer has"):
        flycast.scan(edit(flycast.OSLIB, "get_writable_data_path(vmuName)", "get_vmu_dir(vmuName)"))
    one = edit(OPTION_CPP, "Option<std::vector<std::string>, false> SavestatePath", "Option<std::string, false> SavestatePath")
    assert flycast.scan(one).facts.places["states"].moved_by == (Mover("key", file=CFG, key=("config", "Dreamcast.SavestatePath")),)
    gone = {path: "".join(line for line in FILES[path].splitlines(True) if " SavePath" not in line) for path in (OPTION_CPP, OPTION_H)}
    with pytest.raises(ScanError, match=r"option\.cpp: no SavePath option"):
        flycast.scan(tree(**gone))


def test_build_version_and_input():
    scan = flycast.scan(tree())
    assert scan.facts.build == Build("com.flycast.emulator", None, 35)
    assert scan.facts.version == "v2.7"
    assert scan.facts.input == Input("by_keycode", None)
    assert scan.facts.systems is None
    assert (scan.where["build"], scan.where["version"]) == (line_of(flycast.GRADLE, "applicationId"), line_of(flycast.GRADLE, "versionName"))


def test_the_version_is_the_releases_tag():
    assert flycast.scan(tree(release="v2.8")).facts.version == "v2.8"
    with pytest.raises(ScanError, match=r"build\.gradle\.kts:13: the version is the release's tag, and the scan wasn't told it"):
        flycast.scan(tree(release=None))
    with pytest.raises(ScanError, match=r"build\.gradle\.kts: the version name no longer has"):
        flycast.scan(edit(flycast.GRADLE, "versionName = gitVersionName()", 'versionName = "2.7"'))


@pytest.mark.parametrize("shape", ["productFlavors {", 'applicationIdSuffix = ".dev"', 'versionNameSuffix = "-beta"'])
def test_more_than_one_build_is_a_scanner_problem(shape):
    with pytest.raises(ScanError, match=rf"build\.gradle\.kts: has {shape.split()[0]}, so there is more than one build"):
        flycast.scan(edit(flycast.GRADLE, "        minSdk = 21\n", f"        minSdk = 21\n        {shape}\n"))


def test_the_sweep_reads_a_gradle_project_in_a_subfolder():
    new = flycast.JAVA + "emu/Fresh.java"
    with pytest.raises(ScanError, match=r"emu/Fresh\.java:2 touches sharedpreferences, and the scanner neither parses it nor lists it as unread"):
        flycast.scan(tree(**{new: "package x;\nimport android.content.SharedPreferences;\n"}))
    with pytest.raises(ScanError, match=r"shell/android-studio/extra/src/ has no source set"):
        flycast.scan(edit(flycast.LAYOUT.settings, 'include(":flycast")', 'include(":flycast")\ninclude(":extra")'))
    with pytest.raises(ScanError, match=r"shell/android-studio/flycast/src/play is a source set this scanner names neither"):
        flycast.scan(tree(**{flycast.STUDIO + "flycast/src/play/java/A.java": ""}))
    flycast.scan(tree(**{"src/main/java/A.java": "SharedPreferences"}))  # outside the Gradle project: not the app's


def test_every_native_file_is_fetched_before_its_read():  # one by one, it's over 500 downloads
    made, fetched = tree(), set()
    made.fetch = fetched.update
    flycast.scan(made)
    assert {path for path in made.reads if path.endswith((".cpp", ".h"))} <= fetched


def test_a_missing_file_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"oslib\.cpp isn't in the source"):
        flycast.scan(tree(**{flycast.OSLIB: None}))


def test_where_covers_every_fact():
    scan = flycast.scan(tree())
    expected = {"build", "version", "input"} | {place_item(name) for name in scan.facts.places} | {key_item(key.file, key.key) for key in scan.facts.keys}
    assert set(scan.where) == expected
    assert len(scan.facts.places) == 8
    assert scan.where[key_item(CFG, ("config", "aica.Volume"))] == line_of(OPTION_H, '"aica.Volume"')
    assert scan.where["input"] == line_of(flycast.ANDROID_PAD, "DC_BTN_X")  # the Dreamcast's map, not the arcade one
    assert scan.where[place_item("data")] == line_of(flycast.ACTIVITY, "getExternalFilesDir")
    assert scan.where[place_item("bios")] == line_of(flycast.OSLIB, "std::string findNaomiBios(")
    for item, at in scan.where.items():
        path, _colon, line = at.rpartition(":")
        assert path in FILES and 1 <= int(line) <= len(FILES[path].splitlines()), item


@pytest.mark.parametrize(
    ("path", "token"),
    [
        (flycast.CFG_CPP, "cfgPath = get_writable_config_path(filename);"),
        (flycast.INI_H, "ss.precision(7);"),
        (flycast.INI_CPP, "set(curSection, entry, value);"),
        (flycast.STDCLASS, "return get_writable_data_path(settings.content.fileName);"),
        (flycast.GAMEPAD, 'api_name() + "_" + name()'),
        (flycast.ANDROID_PAD, "set_button(DC_BTN_X, AKEYCODE_BUTTON_X);"),
        (flycast.NULLDC, "if (!config::open())"),
        (flycast.ANDROID_CPP, 'std::string data_path = path + "data/";'),
        (flycast.ANDROID_CPP, "set_user_data_dir(data_path);"),
        (flycast.INI_CPP, "if (entry.empty())"),
        (flycast.ACTIVITY, "homeDir = getDefaultHomeDir();"),
        (flycast.SETTINGS_UI, "contentPath.push_back(path);"),
        (flycast.SETTINGS_UI, "g_currentPathList->push_back(selection);"),
        (flycast.SETTINGS_UI, "config::BiosPath.get(),"),
        (flycast.OSLIB, "\t\tfor (const auto& path : config::BiosPath.get())"),
        (flycast.OSLIB, 'config::SavePath.get() + "/"'),
        (flycast.OSLIB, "return get_game_save_prefix();"),
        (flycast.OSLIB, "return get_writable_data_path(state_file);"),
        (flycast.GRADLE, '"git", "describe"'),
    ],
)
def test_every_line_a_fact_rests_on_is_needed(path, token):
    with pytest.raises(ScanError, match=re.escape(path)):
        flycast.scan(edit(path, token, "gone"))
    with pytest.raises(ScanError, match=re.escape(path)):
        flycast.scan(edit(path, token, f"// {token}"))  # a comment isn't the line


class Tags:
    """A git cache that knows each tag's commit."""

    def __init__(self, names):
        self.names = names

    def tags(self, url):
        return {name: f"{name}-commit" for name in self.names}


def test_newest_is_the_packs_pick_not_the_highest_tag(tmp_path):
    def release(tag, date, *apks):
        return {"tag_name": tag, "name": tag, "published_at": date, "prerelease": False, "draft": False, "assets": [{"name": apk, "browser_download_url": f"https://example.invalid/{apk}"} for apk in apks]}

    pack = "https://example.invalid/obtainium-emulation-pack-v9.0.0.json"
    settings = json.dumps({"includePrereleases": False, "fallbackToOlderReleases": True})
    pages = {
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": "v9.0.0", "assets": [{"name": "obtainium-emulation-pack-v9.0.0.json", "browser_download_url": pack}]}),
        pack: json.dumps({"apps": [{"id": flycast.PACK_ID, "name": "Flycast", "url": "https://github.com/flyinghead/flycast", "overrideSource": "GitHub", "additionalSettings": settings}]}),
        "https://api.github.com/repos/flyinghead/flycast/releases?per_page=100": json.dumps([release("v2.3.2", "2024-05-13T20:26:52Z"), release("v2.3", "2024-03-16T15:33:50Z", "flycast-2.3.apk")]),
    }
    got = flycast.newest(Tags(["v2.3", "v2.3.2"]), Http(transport=FakeWeb(pages)), tmp_path)
    assert (got.name, got.ref, got.commit) == ("v2.3", "refs/tags/v2.3", "v2.3-commit")
````

- [ ] **Step 3: Run them and see them fail**

Run: `uv run pytest -q tests/test_scan_flycast.py`
Expected: an import error, `cannot import name 'flycast'`.

- [ ] **Step 4: Write `src/reap/scan/apps/flycast.py`:**

````python
"""Flycast's scanner: its keys and places, read from flyinghead/flycast's source as an Android arm64 build takes it.

The options, emu.cfg's keys, are read by reap.scan.apps.flycastoptions. emu.cfg sits in the home folder,
Android/data/<package>/files, which a private preference holds and nothing in the app moves: anything new that sets
the folder or the preference, in any native or Java file the build has, is a scanner problem. The game and BIOS folders are picked in Android's folder
picker, saves follow two keys that hold a path, and Dreamcast and NAOMI share every place. The BIOS files' names come
from the flash loader and the table of NAOMI BIOS sets. The version is the release's tag: the build names itself with
`git describe`, and no file of the source holds it. Its release is the one the pack installs, since a tag may have no
APK (v2.3.2 had none).
"""

from __future__ import annotations

import re
from pathlib import Path

from reap.appdata import Alternative, BiosFile, Build, Facts, Input, Key, Mover, Place, Scan, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.scan.apps import android
from reap.scan.apps.cpp import find, strip_comment
from reap.scan.apps.flycastoptions import FILES as OPTION_FILES
from reap.scan.apps.flycastoptions import DEFINED, KINDS, KNOWN, OPTION_CPP, OPTION_H, STRING, Option, compiled, read_options
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, pack_release
from reap.scan.tree import Tree

SOURCE = "https://github.com/flyinghead/flycast.git"
PACK_ID = "com.flycast.emulator"
CFG = "emu.cfg"

CFG_CPP = "core/cfg/cfg.cpp"
INI_H = "core/cfg/ini.h"
INI_CPP = "core/cfg/ini.cpp"
OSLIB = "core/oslib/oslib.cpp"
STDCLASS = "core/stdclass.cpp"
STDCLASS_H = "core/stdclass.h"
NVMEM = "core/hw/flashrom/nvmem.cpp"
EMULATOR_CPP = "core/emulator.cpp"
NAOMI_ROMS = "core/hw/naomi/naomi_roms.cpp"
NAOMI_CART = "core/hw/naomi/naomi_cart.cpp"
SETTINGS_UI = "core/ui/settings_general.cpp"
GUI = "core/ui/gui.cpp"
NULLDC = "core/nullDC.cpp"
GAMEPAD = "core/input/gamepad_device.cpp"
STUDIO = "shell/android-studio/"
JAVA = STUDIO + "flycast/src/main/java/com/flycast/emulator/"
NATIVE = STUDIO + "flycast/src/main/jni/src/"
CONFIG_JAVA = JAVA + "config/Config.java"
ACTIVITY = JAVA + "BaseGLActivity.java"
APPLICATION = JAVA + "Emulator.java"
STORAGE = JAVA + "AndroidStorage.java"
ANDROID_CPP = NATIVE + "Android.cpp"
ANDROID_PAD = NATIVE + "android_gamepad.h"
GRADLE = STUDIO + "flycast/build.gradle.kts"
FILES = (
    CFG_CPP, INI_H, INI_CPP, OSLIB, STDCLASS, NVMEM, EMULATOR_CPP, NAOMI_ROMS, NAOMI_CART, SETTINGS_UI, GUI, NULLDC, GAMEPAD,
    CONFIG_JAVA, ACTIVITY, APPLICATION, STORAGE, ANDROID_CPP, ANDROID_PAD, GRADLE,
)

# The names the settings screen's #ifs ask for, which hide some rows on Android.
UI_DEFINED = DEFINED | {"__linux__", "USE_RACHIEVEMENTS"}
UI_KNOWN = UI_DEFINED | KNOWN | {"TARGET_IPHONE", "TARGET_MAC", "USE_DISCORD", "__SWITCH__"}

# How often each native file sets the home folder or the data folder in it. Android.cpp: both on the start, home itself
# where data/ can't be made, and a restored backup's home. gui.cpp: onboarding, which needs an empty home folder. The last
# two define and declare the functions. Any other file: never.
SETTERS = {ANDROID_CPP: 4, GUI: 2, STDCLASS: 2, STDCLASS_H: 2}

SECRETS = frozenset({("achievements", "Token"), ("achievements", "UserName"), ("network", "ISPUsername")})
_SECRET_LIKE = re.compile(r"(?i:token|pass|secret|login|auth|credential|cookie|api_?key|stream_?key)|[Uu]ser")

BEYOND = (
    "emu.cfg's per-game sections, [<game id>] with keys <section>.<name>: a game's value beats the global one",
    "emu.cfg's keys outside the options: [cheats], [input] maple_<pad>, [log], [vgamepad], the audio backends' sections, [naomi], [window], [record], HideCdromDrives, DCNetServer, vkPipelineCache",
    "mappings/Android_<pad name>.cfg, the hotkeys and binds of each pad, with its per-game and _arcade variants",
)

UNASKED = frozenset({"naomidev", "naomigd"})  # in the BIOS table, and asked for by no game

SPEC = android.Spec(
    code_files=(),
    constants_from=(),
    secrets=frozenset(),
    built=("main",),
    unbuilt=("debug", "androidTest", "test"),
    markers=("sharedpreferences",),
    unread=(
        android.Unread(JAVA + "RetroAchievementsHostOverrideReceiver.java", "reads home_directory to find emu.cfg, and writes [achievements] HostUrl there, a key option.cpp declares"),
        android.Unread(JAVA + "emu/NativeGLView.java", "opens the default preferences and reads nothing from them"),
    ),
    beyond=BEYOND,
)
# Flycast has no preference screens, so only the Gradle settings file means anything here.
LAYOUT = android.Layout(java="", main_screen="", screen_dirs=(), arrays="", strings="", values=(), settings=STUDIO + "settings.gradle.kts")

_SINGLE_FOLDER = re.compile(r"\bmanageSinglePath\(.*\bconfig::(\w+),")
# A getter or a setter of any receiver, its name on the next line too; a resource (getString(R.string.x)) isn't one.
_PREFERENCE_CALL = re.compile(r"\.(get|put)(?:String|Boolean|Int|Long|Float|StringSet)\(\s*(?!(?:\w+\.)*R\.\w+\.)([^,)]+)")
_NATIVE_SOURCE = (".cpp", ".h")
_NOT_ANDROID = ("core/deps/", "core/windows/", "core/linux-dist/")
_SETS_A_FOLDER = re.compile(r"\bset_user_(?:config|data)_dir\(")
_DEFINES_AN_OPTION = re.compile(r"\bOption(?:String|<.+>)\s+\w+\s*[({]|: public (?:config::)?Option<")


def newest(cache: GitCache, http: Http | None = None, pack_dir: Path | None = None) -> Release:
    """The release the pack installs for com.flycast.emulator, at its tag's commit. The pack is cached under
    var/cache/packs beside the source caches, where `reap pack` keeps it."""
    return pack_release(cache, SOURCE, PACK_ID, http or Http(), pack_dir or cache.root.parent / "cache" / "packs")


def is_secret(section: str, name: str) -> bool:
    """The RetroAchievements token and user name, and the name a Dreamcast game dials in with. A key named like one
    that isn't listed is a scanner problem, so a release can't add an unmasked one."""
    if (section, name) in SECRETS:
        return True
    if _SECRET_LIKE.search(name):
        raise ScanError(f"{OPTION_CPP}: {section}.{name} is named like a secret, and the scanner doesn't say whether it is one")
    return False


def scan(tree: Tree) -> Scan:
    where: dict[str, str] = {}
    native = [path for path in (*tree.paths("core/"), *tree.paths(NATIVE)) if path.endswith(_NATIVE_SOURCE) and not path.startswith(_NOT_ANDROID)]
    tree.fetch({*FILES, *OPTION_FILES, *native})
    lines = {path: [strip_comment(line) for line in tree.read(path).splitlines()] for path in FILES}
    build, where["build"] = _build(lines[GRADLE])
    version, where["version"] = _version(lines[GRADLE], tree.release)
    options = read_options(tree.read)
    keys = _keys(options, lines[SETTINGS_UI], where)
    places: dict[str, Place] = {}
    keys.append(_home(lines, build.package, places, where))
    _config_file(lines, places, where)
    _picked(lines, places, where)
    _saves_and_states(lines, options, places, where)
    find(lines[GAMEPAD], 'std::string mapping_file = api_name() + "_" + name();', GAMEPAD, "a pad's file")
    pad = find(lines[ANDROID_PAD], "set_button(DC_BTN_X, AKEYCODE_BUTTON_X);", ANDROID_PAD, "the Dreamcast's default map")
    where["input"] = f"{ANDROID_PAD}:{pad}"
    _native(tree, native)
    android.sweep(tree, SPEC, {ACTIVITY, APPLICATION}, set(), layout=LAYOUT)
    return Scan(Facts(build, version, places, Input("by_keycode", None), tuple(keys)), where)


def _keys(options: dict[str, Option], ui: list[str], where: dict[str, str]) -> list[Key]:
    """emu.cfg's keys. A string the settings screen shows as one folder holds a path."""
    folders = {m.group(1) for line in ui if (m := _SINGLE_FOLDER.search(line))}
    keys: list[Key] = []
    for member, option in options.items():
        if not option.name:  # kept in memory only: the load drops an entry with no name
            continue
        path = (option.section, option.name)
        kind = "enum" if option.values else "path" if option.type == STRING and member in folders else KINDS[option.type]
        if key_item(CFG, path) in where:
            raise ScanError(f"{option.at}: {option.section}.{option.name} is declared twice")
        where[key_item(CFG, path)] = option.at
        keys.append(Key(CFG, path, kind, default=option.default, values=option.values, secret=kind in ("string", "path") and is_secret(*path)))
    missing = SECRETS - {key.key for key in keys}
    if missing:
        raise ScanError(f"{OPTION_CPP}: no longer has {', '.join('.'.join(key) for key in sorted(missing))}, which the scanner keeps secret")
    return keys


# --- the build and the version -------------------------------------------------------------------------


def _build(gradle: list[str]) -> tuple[Build, str]:
    """The one build there is: product flavors, or a suffix on the application id, would make more than one."""
    text = "\n".join(gradle)
    for shape in ("productFlavors", "applicationIdSuffix", "versionNameSuffix"):
        if shape in text:
            raise ScanError(f"{GRADLE}: has {shape}, so there is more than one build")
    package = re.search(r'^\s*applicationId = "([\w.]+)"', text, re.MULTILINE)
    target = re.search(r"^\s*targetSdk = (\d+)$", text, re.MULTILINE)
    if package is None or target is None:
        raise ScanError(f"{GRADLE}: no {'applicationId' if package is None else 'targetSdk'}")
    return Build(package.group(1), None, int(target.group(1))), f"{GRADLE}:{text.count(chr(10), 0, package.start(1)) + 1}"


def _version(gradle: list[str], release: str | None) -> tuple[str, str]:
    """The release's tag, which `git describe --tags` gives a build of that commit. The APK's own name starts with it and may
    say more: v2.7's was built from an empty commit after the tag, so it's v2.7-1-g44e4c7b50, from the same source."""
    find(gradle, 'commandLine("git", "describe", "--tags", "--always")', GRADLE, "the version's command")
    line = find(gradle, "versionName = gitVersionName()", GRADLE, "the version name")
    if not release:
        raise ScanError(f"{GRADLE}:{line}: the version is the release's tag, and the scan wasn't told it")
    return release, f"{GRADLE}:{line}"


# --- the places ----------------------------------------------------------------------------------------


def _function(lines: list[str], signature: str, file: str) -> list[str]:
    """A function's lines, from its signature to the next line that is a lone `}`."""
    start = find(lines, signature, file, "a function the places rest on") - 1
    end = next((i for i in range(start, len(lines)) if lines[i].rstrip() == "}"), None)
    if end is None:
        raise ScanError(f"{file}:{start + 1}: {signature} never ends")
    return lines[start : end + 1]


def _need(lines: list[str], tokens: tuple[str, ...], file: str, context: str) -> int:
    """Every token is there; the line of the first."""
    return [find(lines, token, file, context) for token in tokens][0]


def _home(lines: dict[str, list[str]], package: str, places: dict[str, Place], where: dict[str, str]) -> Key:
    """The home folder, fixed since nothing in the app changes the preference that holds it, and that preference."""
    declared = next(((m.group(1), n) for n, line in enumerate(lines[CONFIG_JAVA], 1) if (m := re.search(r'String pref_home = "(\w+)";', line))), None)
    if declared is None:
        raise ScanError(f"{CONFIG_JAVA}: no pref_home")
    for file in (ACTIVITY, APPLICATION):
        text = "\n".join(lines[file])
        calls = [(match.group(1), match.group(2).strip(), match.start(2)) for match in _PREFERENCE_CALL.finditer(text)]
        for _action, name, at in calls:
            if name != "Config.pref_home":
                raise ScanError(f"{file}:{text.count(chr(10), 0, at) + 1}: reads or writes a preference this scanner doesn't know: {name}")
        writes = sum(action == "put" for action, _name, _at in calls)
        if writes != 1:  # the default, set on the first start, and the same folder written back on a save
            raise ScanError(f"{file}: writes the home folder's preference {writes} times, not once, so it may no longer be fixed")
    opened = _need(lines[ACTIVITY], ("prefs = PreferenceManager.getDefaultSharedPreferences(this);", 'prefs.getString(Config.pref_home, "");', "homeDir = getDefaultHomeDir();"), ACTIVITY, "the home folder")
    default = _need(lines[ACTIVITY], ("File dir = getExternalFilesDir(null);", "dir = getFilesDir();"), ACTIVITY, "the default home folder")
    _need(lines[ANDROID_CPP], ("set_user_config_dir(path);", 'std::string data_path = path + "data/";', "set_user_data_dir(data_path);"), ANDROID_CPP, "the home folder")
    find(lines[NULLDC], "if (!config::open())", NULLDC, "onboarding's one case")
    opens = sum("gui_open_onboarding();" in line for line in lines[NULLDC])
    if opens != 1:
        raise ScanError(f"{NULLDC}: opens onboarding, which picks a home folder, {opens} times, not once, so it may no longer be fixed")
    places["data"] = Place("folder", purpose="data", at=(Alternative("app_external"), Alternative("private", when="fallback")))
    where[place_item("data")] = f"{ACTIVITY}:{default}"
    prefs = f"{package}_preferences.xml"
    places[prefs] = Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{prefs}"),))
    where[place_item(prefs)] = f"{ACTIVITY}:{opened}"
    where[key_item(prefs, (declared[0],))] = f"{CONFIG_JAVA}:{declared[1]}"
    return Key(prefs, (declared[0],), "path")


def _native(tree: Tree, native: list[str]) -> None:
    """Every native file sets the home and data folders as often as SETTERS says, and only the two option files define or
    declare an option."""
    for path in native:
        found: list[int] = []
        for number, line in enumerate(tree.read(path).splitlines(), 1):
            if "set_user_" not in line and "Option" not in line:
                continue
            text = strip_comment(line)
            found += [number] * len(_SETS_A_FOLDER.findall(text))
            if path not in (OPTION_CPP, OPTION_H) and _DEFINES_AN_OPTION.search(text):
                raise ScanError(f"{path}:{number}: defines an option, and this scanner reads them in {OPTION_CPP} alone")
        wanted = SETTERS.get(path, 0)
        if len(found) != wanted:
            at = ", ".join(map(str, found)) or "nowhere"
            raise ScanError(f"{path}: sets the home or data folder {len(found)} times ({at}), not {wanted}, so it may no longer be fixed")


def _config_file(lines: dict[str, list[str]], places: dict[str, Place], where: dict[str, str]) -> None:
    """emu.cfg in the home folder. A save writes every entry the load read, the ones Flycast doesn't know too."""
    name = find(lines[CFG_CPP], f'const char* filename = "{CFG}";', CFG_CPP, "the config file")
    find(lines[CFG_CPP], "cfgPath = get_writable_config_path(filename);", CFG_CPP, "the config file")
    find(lines[INI_H], 'value ? "yes" : "no"', INI_H, "how a bool is written")
    find(lines[INI_H], "ss.precision(7);", INI_H, "how a number is written")
    _need(_function(lines[INI_CPP], "void IniFile::load(const std::string& data, bool cEscape)", INI_CPP), ("if (entry.empty())", "set(curSection, entry, value);"), INI_CPP, "the load")
    find(_function(lines[INI_CPP], "void IniFile::save(std::string& data) const", INI_CPP), "for (const auto& [name, entry] : section.entries)", INI_CPP, "the save")
    places[CFG] = Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", CFG),))
    where[place_item(CFG)] = f"{CFG_CPP}:{name}"


def _picked(lines: dict[str, list[str]], places: dict[str, Place], where: dict[str, str]) -> None:
    """The game folders and the BIOS folders, each a list Android's folder picker adds to, its grant kept."""
    ui = compiled(lines[SETTINGS_UI], SETTINGS_UI, UI_DEFINED, UI_KNOWN)  # a row hidden on Android can't be picked there
    _need(lines[STORAGE], ("Intent.ACTION_OPEN_DOCUMENT_TREE", "takePersistableUriPermission(uri, storageIntentPerms)", "addStorageCallback(uri.toString());"), STORAGE, "the folder picker")
    picker = (Mover("picker", kept="grant"),)
    games = _need(ui, ("hostfs::addStorage(true, false, title,", "contentPath.push_back(path);"), SETTINGS_UI, "the game folders' pick")
    places["roms"] = Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=picker)
    where[place_item("roms")] = f"{SETTINGS_UI}:{games}"
    _need(ui, ("hostfs::addStorage(true, false, T(popupName),", "g_currentPathList->push_back(selection);", 'managePathList(T("BIOS Folders"), T("Select a BIOS folder"), config::BiosPath.get(),'), SETTINGS_UI, "the BIOS folders' pick")
    for signature in ("std::string findFlash(", "std::string findNaomiBios("):
        _need(_function(lines[OSLIB], signature, OSLIB), ("config::BiosPath.get()", "get_readonly_data_path(name)", "config::ContentPath.get()"), OSLIB, signature)
    line = find(lines[OSLIB], "std::string findNaomiBios(", OSLIB, "the BIOS folder")
    places["bios"] = Place("folder", purpose="bios", at=(Alternative("data", "data"),), moved_by=picker, holds=_bios_files(lines))
    where[place_item("bios")] = f"{OSLIB}:{line}"


def _bios_files(lines: dict[str, list[str]]) -> tuple[BiosFile, ...]:
    """The Dreamcast's boot ROM under either name, then each NAOMI set a game asks for. A set is also looked for as a
    .7z, which isn't listed: one name for each."""
    prefix = re.search(r'case DC_PLATFORM_DREAMCAST:\s*return "(\w+)";', "\n".join(lines[NVMEM]))
    names = next((m.group(1) for line in lines[NVMEM] if (m := re.search(r'sys_rom->Load\(getRomPrefix\(\), "([^"]+)"', line))), None)
    size = re.search(r"case DC_PLATFORM_DREAMCAST:(?:(?!break;).)*?platform\.bios_size = (\d+)_MB;", "\n".join(lines[EMULATOR_CPP]), re.DOTALL)
    if prefix is None or names is None or size is None:
        raise ScanError(f"{NVMEM} and {EMULATOR_CPP} no longer give the Dreamcast BIOS's names and size")
    boot = tuple(BiosFile(name.replace("%", prefix.group(1)), (int(size.group(1)) * 1024 * 1024,)) for name in names.split(";"))
    _need(lines[NAOMI_CART], ('findNaomiBios(arch_name + ".zip")', 'findNaomiBios(arch_name + ".7z")', 'const char *bios = "naomi";'), NAOMI_CART, "a NAOMI BIOS set")
    return boot + tuple(BiosFile(f"{name}.zip") for name in _naomi_sets(lines[NAOMI_ROMS]))


def _naomi_sets(roms: list[str]) -> list[str]:
    """The BIOS sets the game list asks for, by archive: the table's name, or the file name that follows its ROMs."""
    table = find(roms, "const BIOS_t BIOS[] =", NAOMI_ROMS, "the BIOS table")
    games = find(roms, "const Game Games[] =", NAOMI_ROMS, "the game list")
    archives: dict[str, str] = {}
    name, depth = None, 0
    for number in range(table, games - 1):
        text = roms[number].strip()
        if depth == 2 and (match := re.match(r'^"([\w-]+)",?$', text)):
            name = match.group(1) if name is None else name
            archives[name] = match.group(1)  # the second name of an entry is its file's
        depth += text.count("{") - text.count("}")
        if depth == 1:
            name = None
    if "naomi" not in archives:
        raise ScanError(f"{NAOMI_ROMS}: the BIOS table has no naomi")
    asked = {"naomi"} | {m.group(1) for line in roms[games:] if (m := re.match(r'^\s*"([\w-]+)",\s*$', line)) and m.group(1) in archives}
    unasked = set(archives) - asked - UNASKED
    if unasked:
        raise ScanError(f"{NAOMI_ROMS}: no game asks for {', '.join(sorted(unasked))}, or the game list reads differently now")
    return sorted({archives[name] for name in asked})


def _saves_and_states(lines: dict[str, list[str]], options: dict[str, Option], places: dict[str, Place], where: dict[str, str]) -> None:
    """The Dreamcast's memory cards, the NAOMI's saves and the save states, each in the data folder unless its option names
    another. A key reap can write moves one that names a single folder; the states' is a list."""
    find(lines[STDCLASS], "return get_writable_data_path(settings.content.fileName);", STDCLASS, "a game's save prefix")
    for place, purpose, signature, tokens, member in (
        ("vmus", "saves", "std::string getVmuPath(", ("config::VMUPath.get().empty()", "get_writable_data_path(vmuName)"), "VMUPath"),
        ("arcade_saves", "saves", "std::string getArcadeFlashPath()", ('config::SavePath.get() + "/"', "return get_game_save_prefix();"), "SavePath"),
        ("states", "states", "std::string getSavestatePath(", ("config::SavestatePath.get()", "return get_writable_data_path(state_file);"), "SavestatePath"),
    ):
        _need(_function(lines[OSLIB], signature, OSLIB), tokens, OSLIB, signature)
        if member not in options:
            raise ScanError(f"{OPTION_CPP}: no {member} option")
        option = options[member]
        movers = (Mover("key", file=CFG, key=(option.section, option.name)),) if option.type == STRING else ()
        places[place] = Place("folder", purpose=purpose, at=(Alternative("data", "data"),), moved_by=movers)
        where[place_item(place)] = f"{OSLIB}:{find(lines[OSLIB], signature, OSLIB, signature)}"
````

- [ ] **Step 5: Register it** in `src/reap/scan/apps/__init__.py`: add `flycast` to the import, in alphabetical order, and
  `"flycast": flycast` at the end of `SCANNERS`. Other threads add their own entry to the same two lines.

- [ ] **Step 6: Run the tests, then both suites**

Run: `uv run pytest -q tests/test_scan_flycast.py tests/test_scan_flycastoptions.py`
Expected: 108 passed.
Then both suites: `main`'s count plus 108 passed, 1 skipped.

- [ ] **Step 7: Commit**

```bash
git add src/reap/scan/apps/flycast.py src/reap/scan/apps/__init__.py tests/flycast_tree.py tests/test_scan_flycast.py
git commit -m "flycast scanner: keys, places, build, the release's tag as version, and the sweep"
```

---

### Task 3: The stored scan, the mapping and the docs

**Files:**
- Create: `src/reap/data/apps/flycast.scan.json` (generated), `src/reap/data/apps/flycast.yaml`
- Modify: `docs/topics/scanning.md` (the places case and Flycast's Starting-facts row), `docs/topics/settings.md`
  (Flycast's line in "An app's data folder"), `docs/topics/devices.md` (open checks 32, 36, 37),
  `tests/test_scan_flycast.py`, `tasks/2026-12-22-flycast-research.md`, `tasks/backlog.md`

**Interfaces:**
- Consumes: `SCANNERS["flycast"]`.
- Produces: `Apps().stored("flycast")` and `Apps().mapping("flycast")`.

- [ ] **Step 1: The docs first.** In `docs/topics/scanning.md`, under "The cases behind it", replace the line
  ``- Vita3K's moves by the key `pref-path`, Flycast's by a preference, ARMSX1–3's by a first-run pick;`` with:

```markdown
- Vita3K's moves by the key `pref-path`, ARMSX1–3's by a first-run pick;
- Flycast's is fixed: a private preference holds it, and nothing in the app changes it. Its game and BIOS folders are
  lists the folder picker adds to, kept in the grant table, and Dreamcast and NAOMI share every place. The saves of each
  follow a key that holds a path (`Dreamcast.VMUPath`, `Dreamcast.SavePath`), which only a device with path access can
  use; its save states' key is a list, so the place says nothing moves them;
```

  If the ARMSX2 thread has changed that line by then, take out only `Flycast's by a preference, ` and add the second
  bullet.

- [ ] **Step 2:** In "Starting facts", replace

```markdown
| Flycast | `emu.cfg`; `Android/data` or `/sdcard/flycast` | file | a private preference can move its home folder |
```

  with

```markdown
| Flycast | `emu.cfg` in `Android/data`; a file for each pad, `mappings/Android_<pad name>.cfg`, with its hotkeys and binds | file | fixed home folder; scoped storage, so the game and BIOS folders are picked in Android's folder picker; `naomi.zip` needed for NAOMI, no BIOS for most Dreamcast games; two-button chords, no modifier; hotkeys and the face buttons by hand, since reap doesn't write the pad's file yet. Its APK's version name is a `git describe` that starts with the tag: `v2.7-1-g44e4c7b50`, one empty commit after `v2.7`. Scanned 2026-12-22 |
```

- [ ] **Step 3:** In `docs/topics/settings.md`, "An app's data folder", delete the line
  `- Flycast's home folder, which is a preference;`. Leave "That's 8 of the 20 apps" as it is: the orchestrator writes the
  count.

- [ ] **Step 4:** In `docs/topics/devices.md`, add to the end of the "Open checks" table, in number order:

```markdown
| 32 | Flycast's first launch asks nothing | Launch it once after the install, with no taps: no dialog, and `Android/data/com.flycast.emulator/files/` holds an empty `emu.cfg` and a `data` folder. | `first_run.asks` in its mapping becomes `tap`. |
| 36 | Flycast's picked game folders show in the grant table | Pick each system's folder (`ROMs/dreamcast`, `ROMs/naomi`) with Add Game Folder. `dumpsys activity permissions` lists both under Flycast's uid, and its game list shows both systems' games. | The `roms` place's pick is read from `Dreamcast.ContentPath` in `emu.cfg`, which holds every picked folder's URI. |
| 37 | ES-DE starts Flycast's games | With each system's folder picked, start a Dreamcast and a NAOMI game from ES-DE. Then with only `ROMs` picked: ES-DE's guide says neither starts. | If `ROMs` alone works, one pick is enough for Flycast. If neither works, ES-DE's link needs another command. |
```

  Checks 33, 34, 35, 38 and 39 belong to stage 2 and are added with it. Check 31, the APK's version name, is answered (see
  "The version" below), so the number stays unused.

- [ ] **Step 5: Accept the scan** (needs the network; about 15 seconds)

```bash
uv run reap-scan apps scan flycast
uv run reap-scan apps accept flycast
```

Expected: `No stored scan yet: 146 keys in 8 places. Accept to store them.`, then
`flycast: accepted v2.7 (5aa091f): 146 keys in 8 places`. A newer release than v2.7 is fine if its report has no scanner
problem: then Steps 2, 4, 6 and 7 take its version, commit and counts instead (`accept` has written the `reviewed` line that
Step 6 must keep), and the task file says what changed.

- [ ] **Step 6: Write the mapping.** Replace `src/reap/data/apps/flycast.yaml`, which `accept` created with no routes:

````yaml
# flycast's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
# The hotkeys and binds are in a file for each pad, mappings/Android_<pad name>.cfg, which reap doesn't write yet.
reviewed: {"release": "v2.7", "commit": "5aa091fde632fb332c8d8c34e280d62dc951954c", "version": "v2.7"}
first_run: {asks: nothing, checked_on: "v2.7"}
chords: {takes: true, checked_on: "v2.7"}
settings:
  hotkeys.menu:         {route: by_hand, where: "Settings > Controls > your controller's Map (press a button on it if it isn't listed), Dreamcast Controls: Menu"}
  hotkeys.save_state:   {route: by_hand, where: "Settings > Controls > your controller's Map (press a button on it if it isn't listed), Dreamcast Controls: Save State"}
  hotkeys.load_state:   {route: by_hand, where: "Settings > Controls > your controller's Map (press a button on it if it isn't listed), Dreamcast Controls: Load State"}
  hotkeys.fast_forward: {route: by_hand, where: "Settings > Controls > your controller's Map (press a button on it if it isn't listed), Dreamcast Controls: Fast-forward"}
  hotkeys.exit:         {route: by_hand, where: "Settings > Controls > your controller's Map (press a button on it if it isn't listed), Dreamcast Controls: Exit"}
  controls.layout:      {route: by_hand, where: "Settings > Controls > your controller's Map (press a button on it if it isn't listed), Dreamcast Controls: A, B, X, Y",
                         values: {xbox: "A on the south button, B east, X west, Y north", nintendo: "A on the east button, B south, X north, Y west"}}
````

- [ ] **Step 7: Add the shipped-data tests** to the end of `tests/test_scan_flycast.py`. The `reap.appdata` import gains
  `Apps`, `data_dir`, `data_folder_moves` and `load_controller`, and
  these join the `tests` imports: `from tests.test_settings_step import bench, install, nova_device, planned` and
  `from tests.test_settings_wanted import eff, notes, wanted`:

````python
# --- the shipped stored scan and mapping ---------------------------------------------------------------


def test_the_shipped_facts():
    facts = Apps().stored("flycast").facts
    assert (facts.version, facts.build) == ("v2.7", Build("com.flycast.emulator", None, 35))
    assert [sum(key.file == file for key in facts.keys) for file in (CFG, PREFS)] == [145, 1]
    assert set(facts.places) == {"arcade_saves", "bios", "data", "roms", "states", "vmus", CFG, PREFS}
    assert [entry.name for entry in facts.places["bios"].holds] == ["dc_boot.bin", "dc_bios.bin", "airlbios.zip", "awbios.zip", "f355bios.zip", "f355dlx.zip", "hod2bios.zip", "naomi.zip", "naomi2.zip", "segasp.zip"]
    assert not data_folder_moves(facts)  # so apps.flycast.data_folder is refused


def test_the_shipped_mapping_lists_five_chords_and_the_layout_by_hand():
    rp5 = load_controller(data_dir() / "models", "rp5").arrangements["xbox"]
    got = wanted("flycast", eff(), rp5)
    assert notes(got) == ["flycast hotkeys.show_fps: no key for it"]
    menu = "Settings > Controls > your controller's Map (press a button on it if it isn't listed), Dreamcast Controls: "
    assert [item.text for item in got if item.text not in notes(got)] == [
        f"hotkeys.menu: {menu}Menu = select + west",
        f"hotkeys.save_state: {menu}Save State = select + r1",
        f"hotkeys.load_state: {menu}Load State = select + l1",
        f"hotkeys.fast_forward: {menu}Fast-forward = select + r2",
        f"hotkeys.exit: {menu}Exit = select + start",
        f"controls.layout: {menu}A, B, X, Y = A on the south button, B east, X west, Y north",
    ]


def test_the_release_s_own_version_name_isnt_newer_than_the_mapping(tmp_path):
    def newer(name):
        dev = nova_device()
        dev.switch = "1"
        install(dev, flycast.PACK_ID, 35, name)
        b = bench(tmp_path / name, dev, [planned(tmp_path / name, "flycast", flycast.PACK_ID, target_sdk=35, permissions=())])
        return [note for note in b.step.plan(b.run, b.earlier).notes if "newer than its mapping" in note]

    assert newer("v2.7-1-g44e4c7b50") == []  # the v2.7 APK's, built one empty commit after the tag
    assert newer("v2.8-1-g0123abc") == ["flycast: v2.8-1-g0123abc is newer than its mapping (v2.7); written anyway"]
````

- [ ] **Step 8: Check that the stored scan reproduces, then run both suites**

```bash
uv run reap-scan apps scan flycast --reviewed
uv run reap-scan apps scan flycast
```

Expected: `flycast v2.7: reproduces the stored scan`, then `No change.` Then both suites: `main`'s count plus 111 passed,
1 skipped.

- [ ] **Step 9: Update the task file and the backlog.** In `tasks/2026-12-22-flycast-research.md`: the stamps, a Progress
  entry, and any change to "Sentences for the orchestrator to write at merge". In `tasks/backlog.md`, new lines only, for
  anything left over. The line "2026-12-22 refactor-split → the first new Android scanner" is half done by
  Task 2 (a Gradle project in a subfolder, a `Spec` with no helpers in a sweep): say so in the report, and leave the line to
  the orchestrator.

- [ ] **Step 10: Commit**

```bash
git add src/reap/data/apps/flycast.scan.json src/reap/data/apps/flycast.yaml docs/topics/scanning.md docs/topics/settings.md docs/topics/devices.md tests/test_scan_flycast.py tasks/2026-12-22-flycast-research.md tasks/backlog.md
git commit -m "flycast: the stored scan at v2.7, the by-hand mapping, and its rows in the docs"
```

---

## After the tasks

- A whole-branch review by one fresh Opus subagent, then fixes.
- Report to the orchestrator: ready to merge, with the sentences in the task file. The merge is the user's word.
- On the RP5, checks 32, 36 and 37. Until the rule for one pick per system is in `main`, `plan` asks for `ROMs`.

## The version

`reap plan` against the wiped RP5 (2026-12-22) read `versionCode` 3302 and version name `v2.7-1-g44e4c7b50` from the APK the
pack resolves. That settles what the scanner reads and what's stored:

- **Which commit: the tag's,** `5aa091fd`. The APK was built one commit later, from `44e4c7b50`, and that commit is empty:
  "empty commit to trigger CI builds", pushed 9 minutes after the release was published. Its tree is the tag's
  (`6384baca…`), 3302 is its CI run's number, and the scanner gives the same facts at both.
- **What's stored: the tag,** `v2.7`. The release rule finds it, and the APK's name can't be had from source.
- **The "newer than its mapping" note: no change.** The comparison asks whether the installed name starts with the reviewed
  one, and `v2.7-1-g44e4c7b50` does. Task 3's last test runs the step's `plan` with that name.
- **What this leaves:**
  - a development build, such as `v2.7-124-g…`, also starts with `v2.7`, so it gets no note. The pack never installs one;
  - an APK built before its tag was pushed would be named after the release before, and every `plan` would call it newer.
    v2.7's wasn't. `reap plan` shows the name whenever a release is accepted.

## Changes from the design

| the design said | this plan | why |
|---|---|---|
| the version is read from source | it's `tree.release`, the release's tag | Flycast's build names itself with `git describe`, and no file of its source says 2.7. **This makes stage 1 wait for the ARMSX2 thread's Task 1** |
| every option is a key | an option with no name isn't one | `master` has one already (`VblankPacing`): it lives in memory only, and Flycast's load drops an entry with no name |
| the home folder's callers are checked "in the files read" | in every native file Android may build, about 540 more | the pre-flight showed a control added elsewhere would go unnoticed. It costs about 10 seconds a scan |
| a changed BIOS lookup order, or pad-file version, is a scanner problem | a changed lookup is; the order and the version aren't checked | neither is stored in stage 1. Stage 2 checks the version, which its handler depends on |
| one module, `reap.scan.apps.flycast` | two, with `flycastoptions` for the C++ options | each has its own tests, and one file would be about 650 lines |
| 4 defaults that aren't literals | 1 stays without a default, `LocalPort` | the other three are arithmetic or a constant the scanner can read |
| `holds` abridged to three files | 10: the boot ROM's two names, and the 8 sets a game asks for | `naomigd` is left out by the scanner, since no game names it. `.7z` twins aren't listed |
| an option key's `path` type was assumed | the four strings the settings screen shows as one folder | read from `manageSinglePath`, not from the key's name |
| all nine device checks | 32, 36 and 37 now | 31 is answered; the other five describe stage 2 |
| rows in `architecture.md`, a clause in the release-rule row | in the task file, for the orchestrator | those rows aren't Flycast's own, and four threads would edit them |
