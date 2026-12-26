import re

import pytest
import yaml

from reap.appdata import Apps, CoreFrame, CoreMapping, CoreOption, CoreSource, MappedOption, Native, StoredCore, data_dir, load_settings
from reap.errors import ScanError
from reap.scan.apps.native import Frame, PerGame, Read, Reading
from reap.scan.coreoptions import OptionsReading, Set, Unset
from reap.scan.cores import SPECS, BuiltIn, Spec, broken, compare, gone_from_frames, library_name, newest, off_default
from reap.scan.corespecs import _within
from reap.scan.release import Release
from reap.scan.tree import DictTree


def test_a_quoted_library_name_is_read_after_retro_get_system_info():
    tree = DictTree({"libretro/libretro.c": 'void retro_get_system_info(struct retro_system_info *info)\n{\n   memset(info, 0, sizeof(*info));\n   info->library_name     = "Snes9x";\n   info->library_version  = "1.62";\n}\n'})
    assert library_name(tree, Spec("u", "master", "libretro/libretro.c")) == ("Snes9x", "libretro/libretro.c:4")


def test_a_macro_in_another_file_is_read_with_the_specs_regex_across_lines():
    tree = DictTree({"src/platform/libretro/libretro.c": "void retro_get_system_info(struct retro_system_info* info) {\n\tinfo->library_name = projectName;\n}\n", "CMakeLists.txt": "cmake_minimum_required(VERSION 3.1)\nproject(mGBA C)\n"})
    assert library_name(tree, Spec("u", "master", "src/platform/libretro/libretro.c", macro=("CMakeLists.txt", r"^project\((\w+)")))[0] == "mGBA"


def test_the_specs_macro_beats_a_same_file_define():  # FBNeo's subset-build redefinition
    tree = DictTree({"l.cpp": '#ifdef SUBSET\n#undef APP_TITLE\n#define APP_TITLE "FinalBurn Neo (" SUBSET " subset)"\n#endif\nvoid retro_get_system_info(struct retro_system_info *info)\n{\n   info->library_name = APP_TITLE;\n}\n',
                     "title.h": '#ifdef FBNEO_DEBUG\n#define APP_TITLE "FinalBurn Neo [DEBUG]"\n#else\n#define APP_TITLE "FinalBurn Neo"\n#endif\n'})
    assert library_name(tree, Spec("u", "master", "l.cpp", macro=("title.h", r'#else\s*\n\s*#define APP_TITLE\s+"([^"]+)"')))[0] == "FinalBurn Neo"


def test_a_literal_and_a_build_define_concatenate_and_a_call_needs_a_macro():
    vice = DictTree({"f.c": 'void retro_get_system_info(struct retro_system_info *info)\n{\n info->library_name = "VICE " CORE_NAME;\n}\n'})
    assert library_name(vice, Spec("u", "master", "f.c", defines={"CORE_NAME": "x64sc"}))[0] == "VICE x64sc"
    with pytest.raises(ScanError, match="can't read"):
        library_name(vice, Spec("u", "master", "f.c"))
    stella = DictTree({"f.cxx": 'void retro_get_system_info(struct retro_system_info *info)\n{\n info->library_name = stella.getCoreName();\n}\n', "S.hxx": 'static constexpr const char* getCoreName() { return "Stella"; }\n'})
    assert library_name(stella, Spec("u", "master", "f.cxx", macro=("S.hxx", r'getCoreName\(\)\s*\{\s*return\s*"([^"]+)"')))[0] == "Stella"
    with pytest.raises(ScanError, match="can't read"):
        library_name(stella, Spec("u", "master", "f.cxx"))


def test_a_build_define_beats_a_same_file_fallback():
    vice = DictTree({"f.c": '#ifndef CORE_NAME\n#define CORE_NAME "x64"\n#endif\nvoid retro_get_system_info(struct retro_system_info *info)\n{\n info->library_name = "VICE " CORE_NAME;\n}\n'})
    assert library_name(vice, Spec("u", "master", "f.c", defines={"CORE_NAME": "x64sc"}))[0] == "VICE x64sc"
    assert library_name(vice, Spec("u", "master", "f.c"))[0] == "VICE x64"


SYSTEM_INFO = 'void retro_get_system_info(struct retro_system_info *info)\n{\n   info->library_name = MEDNAFEN_CORE_NAME;\n}\n'


def test_a_same_file_define_is_read_only_from_a_whole_line_of_one_literal():
    commented = DictTree({"l.c": '// #define MEDNAFEN_CORE_NAME "Old"\n#define MEDNAFEN_CORE_NAME "Beetle VB" // the name\n' + SYSTEM_INFO})
    assert library_name(commented, Spec("u", "master", "l.c"))[0] == "Beetle VB"
    for defines in (
        '#define MEDNAFEN_CORE_NAME_MODULE "vb"\n#define MEDNAFEN_CORE_NAME "Beetle " MEDNAFEN_CORE_NAME_MODULE\n',  # not one literal
        '#ifdef FAST\n#define MEDNAFEN_CORE_NAME "Beetle PCE Fast"\n#else\n#define MEDNAFEN_CORE_NAME "Beetle PCE"\n#endif\n',  # two values
        '// #define MEDNAFEN_CORE_NAME "Old"\n',  # only a commented-out one
    ):
        with pytest.raises(ScanError, match=re.escape("library_name is 'MEDNAFEN_CORE_NAME', which this scanner can't read")):
            library_name(DictTree({"l.c": defines + SYSTEM_INFO}), Spec("u", "master", "l.c"))


def test_a_macro_reads_only_a_lone_identifier_or_a_call():
    tree = DictTree({"l.cpp": 'void retro_get_system_info(struct retro_system_info *info)\n{\n   info->library_name = APP_TITLE " " SUFFIX;\n}\n',
                     "title.h": '#define APP_TITLE "FinalBurn Neo"\n'})
    with pytest.raises(ScanError, match=re.escape("""l.cpp:3: library_name is 'APP_TITLE " " SUFFIX', which this scanner can't read: the Spec's macro gives a lone identifier's or a call's value""")):
        library_name(tree, Spec("u", "master", "l.cpp", macro=("title.h", r'#define APP_TITLE\s+"([^"]+)"'), defines={"SUFFIX": "x"}))
    prefixed = DictTree({"l.cpp": 'void retro_get_system_info(struct retro_system_info *info)\n{\n   info->library_name = "FB " APP_TITLE;\n}\n'})
    with pytest.raises(ScanError, match="the Spec's macro gives a lone identifier's or a call's value"):
        library_name(prefixed, Spec("u", "master", "l.cpp", macro=("title.h", r"(x)")))
    literal =DictTree({"l.cpp": 'void retro_get_system_info(struct retro_system_info *info)\n{\n   info->library_name = "FinalBurn Neo";\n}\n'})
    assert library_name(literal, Spec("u", "master", "l.cpp", macro=("title.h", r"(x)")))[0] == "FinalBurn Neo"  # literals need no macro


def test_a_commented_out_assignment_is_skipped():
    tree = DictTree({"f.c": 'void retro_get_system_info(struct retro_system_info *info)\n{\n // info->library_name = "Old";\n info->library_name = "New"; // renamed\n}\n'})
    assert library_name(tree, Spec("u", "master", "f.c")) == ("New", "f.c:4")


def test_no_assignment_or_a_macro_that_matches_nothing_is_a_scanner_problem():
    no_name = DictTree({"f.c": 'void retro_get_system_info(struct retro_system_info *info)\n{\n info->library_version = "1";\n}\n'})
    with pytest.raises(ScanError, match=r"f\.c: no library_name assignment after retro_get_system_info \(line 1\)"):
        library_name(no_name, Spec("u", "master", "f.c"))
    mgba = DictTree({"f.c": "void retro_get_system_info(struct retro_system_info* info) {\n\tinfo->library_name = projectName;\n}\n", "CMakeLists.txt": "project(mGBA C)\n"})
    with pytest.raises(ScanError, match=re.escape(r"CMakeLists.txt: the Spec's macro '^PROJECT\((\w+)' matches nothing; it reads f.c:2's library_name")):
        library_name(mgba, Spec("u", "master", "f.c", macro=("CMakeLists.txt", r"^PROJECT\((\w+)")))
    with pytest.raises(ScanError, match=r"title\.h isn't in the source"):
        library_name(mgba, Spec("u", "master", "f.c", macro=("title.h", r"(x)")))


def test_an_empty_library_name_is_a_scanner_problem():
    tree = DictTree({"f.c": 'void retro_get_system_info(struct retro_system_info *info)\n{\n info->library_name = "";\n}\n'})
    with pytest.raises(ScanError, match=r"f\.c:3: library_name is empty"):
        library_name(tree, Spec("u", "master", "f.c"))


def test_newest_is_the_head_of_the_specs_branch():
    class Heads:
        def branch(self, url, name):
            return f"{url}@{name}"

    assert newest(Heads(), Spec("u", "develop", "f.c")) == Release("develop", "refs/heads/develop", "u@develop")


def test_compare_reports_no_stored_facts_a_change_and_no_change():
    release = Release("master", "refs/heads/master", "1234567890")
    first = compare("snes9x", release, None, "Snes9x", "libretro/libretro.cpp:4", {}).render()
    assert first == 'snes9x master (1234567) against no stored facts\n  No stored facts yet: library_name "Snes9x". Accept to store it.'
    stored = StoredCore("snes9x", CoreSource("u", "master", "abcdef0123"), "Snes9x")
    assert compare("snes9x", release, stored, "Snes9x", "libretro/libretro.cpp:4", {}).render() == "snes9x master (1234567) against the stored facts (abcdef0)\n  No change."
    changed = compare("snes9x", release, stored, "Snes9x Next", "libretro/libretro.cpp:5", {})
    assert not changed.failed
    assert changed.render().endswith('  Changed (1):\n    library_name: "Snes9x" -> "Snes9x Next" (libretro/libretro.cpp:5)')


def test_compare_reports_a_frame_that_reads_differently_and_never_as_broken():
    release = Release("master", "refs/heads/master", "1234567890")
    now = {
        "arcade": Reading(None, "video.c:66"),
        "sega_genesis": Reading(Native((320, 240), 1.219), "system.c:1090, libretro.c:1269"),
        "sega_saturn": Reading(Native((320, 240), 1.333), "libretro.c:46"),
    }
    assert compare("gx", release, None, "GX", "l.c:4", now).render().endswith(
        '  No stored facts yet: library_name "GX", with 3 systems. Accept to store them.'
    )
    stored = StoredCore("gx", CoreSource("u", "master", "abcdef0123"), "GX", {"sega_cd": CoreFrame(), "sega_genesis": CoreFrame(Native((320, 224), 1.306)), "sega_saturn": CoreFrame()})
    report = compare("gx", release, stored, "GX", "l.c:4", now)
    assert report.new == ["native arcade: null (video.c:66)"]
    assert report.gone == ["native sega_cd (was null)"]
    assert report.changed == [
        "native sega_genesis: size [320, 224] -> [320, 240], aspect 1.306 -> 1.219 (system.c:1090, libretro.c:1269)",
        "native sega_saturn: null -> size [320, 240], aspect 1.333 (libretro.c:46)",
    ]
    assert not report.failed
    same = StoredCore("gx", CoreSource("u", "master", "abcdef0123"), "GX", {system: CoreFrame(reading.native) for system, reading in now.items()})
    assert compare("gx", release, same, "GX", "l.c:4", now).render().endswith("  No change.")
    assert compare("gx", release, same, "GX", "l.c:4", now | {"sega_saturn": Reading(None, "libretro.c:50")}).changed == [
        "native sega_saturn: size [320, 240], aspect 1.333 -> null (libretro.c:50)"
    ]


def test_compare_reports_the_options_a_frame_was_read_at():
    release, source = Release("master", "refs/heads/master", "1234567890"), CoreSource("u", "master", "abcdef0123")
    size, options = Native((320, 224), 1.306), {name: CoreOption("L", "off", (("off", None), ("on", None))) for name in ("a_border", "a_turn")}
    now = {"gb": Reading(size, "l.c:9", {"a_turn": "off", "a_border": "off"}), "saturn": Reading(None, "l.c:4", {"a_turn": "off"})}
    stored = StoredCore("a", source, "A", {"gb": CoreFrame(size, {"a_turn": "off"}), "nes": CoreFrame(size, {"a_turn": "off"})}, options)
    report = compare("a", release, stored, "A", "l.c:1", now)
    assert report.changed == ['native gb: at {"a_turn": "off"} -> {"a_border": "off", "a_turn": "off"} (l.c:9)']
    assert report.new == ['native saturn: null, at {"a_turn": "off"} (l.c:4)']
    assert report.gone == ['native nes (was size [320, 224], aspect 1.306, at {"a_turn": "off"})']


def test_a_frame_whose_option_isnt_at_the_value_it_was_read_at_is_a_problem_once_for_each_option():
    crop, turn = CoreOption("Crop", "on", (("off", None), ("on", None))), CoreOption("Turn", "off", (("off", None), ("on", None)))
    read = OptionsReading({"a_crop": crop, "a_turn": turn}, {"a_crop": "o.h:4", "a_turn": "o.h:9"})
    size = Native((320, 224), 1.306)
    natives = {"nes": Reading(size, "l.c:9", {"a_crop": "off", "a_turn": "off"}), "gb": Reading(size, "l.c:9", {"a_crop": "off", "a_gone": "x", "a_turn": "half"})}
    assert off_default("a", natives, read) == [
        'the size a draws gb, nes at is the one with a_crop at "off", and its default is "on" now (o.h:4): read the size again, and fix its Frame and the Frame\'s `at`',
    ]
    assert gone_from_frames("a", natives, read) == [  # Broken: there is no such size any more
        'the size a draws gb at is the one with a_gone at "x", and the core has no such option now: read the size again, and fix its Frame and the Frame\'s `at`',
        'the size a draws gb at is the one with a_turn at "half", and it has no such choice now: read the size again, and fix its Frame and the Frame\'s `at`',
    ]
    assert off_default("a", {"nes": Reading(size, "l.c:9", {"a_turn": "off"})}, read) == []


def test_what_reaps_data_uses_of_a_cores_options_and_has_gone_is_broken():
    size = CoreOption("Size", "1x", (("1x", None), ("2x", None)))
    stored = StoredCore("a", CoreSource("u", "master", "abcdef0123"), "A", {}, {"a_size": size, "a_old": size, "a_turn": size})
    mapping = CoreMapping("a", {"display.resolution_scale": MappedOption("a_size", {1: "1x", 2: "2x"})})
    natives = {"gb": Reading(Native((160, 144), 1.111), "l.c:9", {"a_size": "1x"})}
    uses = [
        BuiltIn("cores.a.options", "a_turn", "2x"), BuiltIn("profile nova: cores.a.options", "a_old", "1x"),
        BuiltIn("systems.gb.options", "a_old", "1x", True), BuiltIn("systems.gb.options", "a_turn", "3x", True),
        BuiltIn("systems.gb.options", "b_other", "1x", True),  # another core's, which the system may run on too
    ]

    def found(**options):
        return broken(stored, natives, OptionsReading(options, dict.fromkeys(options, "o.h:4")), mapping, load_settings(), uses)

    here = "a.yaml: settings.display.resolution_scale: "
    gone = ["profile nova: cores.a.options: a_old is gone", "systems.gb.options: a_old is gone"]
    assert found(a_size=size, a_turn=size) == [*gone, 'systems.gb.options: a_turn has no choice "3x"']
    more = CoreOption("Size", "1x", (*size.values, ("3x", None)))
    assert found(a_size=more, a_turn=more, a_old=size) == [f"{here}a_size has 3x too: say which of the setting's values each is, or put it in others"]
    assert found(a_turn=more, a_old=size) == [f"{here}the core has no option a_size"]
    natives["gb"] = Reading(Native((160, 144), 1.111), "l.c:9")
    assert found(a_size=size, a_turn=more, a_old=size) == [f"{here}the size of gb doesn't say it was read at a_size"]


def test_compare_reports_the_options_that_differ_and_never_as_broken():
    release = Release("master", "refs/heads/master", "1234567890")
    source = CoreSource("u", "master", "abcdef0123")
    crop = CoreOption("Crop", "off", (("off", None), ("on", None)))
    read = OptionsReading(
        {"a_crop": crop, "a_new": crop, "a_size": CoreOption("Size", "2x", (("1x", None), ("2x", None)), open=True)},
        {"a_crop": "o.h:4", "a_new": "o.h:9", "a_size": "o.h:14"}, ("a_new",),
    )
    first = compare("app", release, None, "App", "l.c:4", {"arcade": Reading(None, "video.c:66")}, read).render()
    assert '  No stored facts yet: library_name "App", with 1 system and 3 options. Accept to store them.\n' in first
    note = "  1 option declared with a default that is none of the choices, or none, so RetroArch starts at the first: a_new"
    assert first.endswith(note)
    # a core stored before its options were read
    assert compare("app", release, StoredCore("app", source, "App"), "App", "l.c:4", {}, read).changed == ["options: none stored -> 3 options (o.h:4)"]
    stored = StoredCore("app", source, "App", {}, {"a_crop": crop, "a_old": crop, "a_size": CoreOption("Scale", "1x", (("1x", None), ("2x", None)))})
    report = compare("app", release, stored, "App", "l.c:4", {}, read)
    assert report.new == ['option a_new: {"label": "Crop", "default": "off", "values": [["off", null], ["on", null]]} (o.h:9)']
    assert report.gone == ['option a_old (was "Crop")']
    assert report.changed == ['option a_size: label "Scale" -> "Size", default "1x" -> "2x", open null -> true (o.h:14)']
    assert not report.failed

    def choices(*values):
        after = OptionsReading({"a": CoreOption("A", "x", values)}, {"a": "o.h:4"})
        return compare("app", release, StoredCore("app", source, "App", {}, {"a": CoreOption("A", "x", (("x", None), ("y", "Y")))}), "App", "l.c:4", {}, after).changed

    assert choices(("x", "X"), ("z", None)) == ['option a: values new "z"; gone "y"; "x" labelled null -> "X" (o.h:4)']
    assert choices(("y", "Y"), ("x", None)) == ["option a: values in another order (o.h:4)"]
    assert compare("app", release, StoredCore("app", source, "App", {}, read.options), "App", "l.c:4", {}, read).render().endswith(f"  No change.\n{note}")
    assert compare("app", release, stored, "App", "l.c:4", {}, None).render().endswith("  No change.")  # not read: nothing is said of them


def test_a_family_of_keys_that_comes_goes_or_changes_is_reported():
    release, option = Release("master", "refs/heads/master", "1234567890"), {"a": CoreOption("A", "x", (("x", None), ("y", None)))}
    stored = StoredCore("app", CoreSource("u", "master", "abcdef0123"), "App", {}, option, {"a-cheat-*": "each cheat", "a-dip-*": "each switch"})
    read = OptionsReading(option, {"a": "o.h:4"}, made_keys={"a-cheat-*": "each cheat of the game", "a-ips-*": "each patch"})
    report = compare("app", release, stored, "App", "l.c:4", {}, read)
    assert report.new == ["keys a-ips-*, one for each patch"] and report.gone == ["keys a-dip-* (was one for each switch)"]
    assert report.changed == ["keys a-cheat-*: one for each cheat -> one for each cheat of the game"]


def test_every_spec_says_where_its_options_are():
    for core, spec in SPECS.items():
        assert spec.options is not None, core
        for name, flag in spec.options.flags.items():
            assert flag.rests_on or (isinstance(flag, Unset) and flag.absent_from), (core, name)  # held to a build file
            for file, pattern in flag.rests_on:
                assert file and re.compile(pattern), (core, name)
            assert not isinstance(flag, Set) or flag.value, (core, name)
        for name, why in spec.options.passed.items():
            assert name and why, (core, name)


def test_every_spec_names_a_github_or_gitlab_repository_and_a_branch():
    cores = yaml.safe_load((data_dir() / "defaults.yaml").read_text(encoding="utf-8"))["cores"]
    assert len(SPECS) == 24 and set(SPECS) == set(cores)
    for core, spec in SPECS.items():
        assert re.fullmatch(r"https://(github|gitlab)\.com/[\w.-]+/[\w.-]+\.git", spec.repository), core
        assert spec.branch and spec.file, core
        if spec.macro is not None:
            assert spec.macro[0] and re.compile(spec.macro[1]).groups == 1, core


def test_every_core_has_a_frame_for_each_system_it_may_run_and_its_patterns_have_the_groups_a_number_needs():
    defaults, apps = yaml.safe_load((data_dir() / "defaults.yaml").read_text(encoding="utf-8")), Apps()
    builds = {build["id"]: core for core, entry in defaults["cores"].items() for build in entry["builds"]}
    listed, folders = apps.stored("esde").facts.systems, apps.folders()
    runs = {core: set() for core in SPECS}
    for system, entry in defaults["systems"].items():
        for core in {entry.get("core"), *(builds.get(command.core) for command in listed[folders[system]].commands)} - {None}:
            runs[core].add(system)
    assert "nintendo_game_boy" in runs["gambatte"] & runs["mgba"]  # by default, and by one of ES-DE's commands
    for core, spec in SPECS.items():
        assert runs[core] <= set(spec.native) <= set(defaults["systems"]), core
        for system, frame in spec.native.items():
            pins = list(frame.rests_on) if isinstance(frame, PerGame) else []
            for name in ("width", "height", "aspect") if isinstance(frame, Frame) else ():
                number = getattr(frame, name)
                pins += number.rests_on
                if isinstance(number, Read):
                    assert re.compile(number.pattern).groups in ((1, 2) if name == "aspect" else (1,)), (core, system, name)
                assert number.rests_on or (isinstance(number, Read) and name == "aspect"), (core, system, name)  # a size, on the line that hands it over
            for file, pattern in pins:
                assert file and re.compile(pattern).groups == 0, (core, system, pattern)
    assert {system for spec in SPECS.values() for system, frame in spec.native.items() if isinstance(frame, PerGame)} == {
        "arcade_finalburnneo", "arcade_mame2003plus", "sega_saturn", "snk_neo_geo",
    }


def test_every_aspect_names_the_line_that_reports_it():  # else a core that comes to report another reads as no change
    def names_it(number):
        patterns = [pattern for _file, pattern in number.rests_on] + ([number.pattern] if isinstance(number, Read) else [])
        return any(r"geometry\.aspect_ratio" in pattern for pattern in patterns)

    frames = {(core, system): frame for core, spec in SPECS.items() for system, frame in spec.native.items() if isinstance(frame, Frame)}
    assert [at for at, frame in frames.items() if not names_it(frame.aspect)] == []


def test_a_functions_line_is_its_own_and_none_where_it_has_the_line_twice():  # of two, the one that counts could change unseen
    source = "void draw(void)\n{\n   if (wide)\n   {\n      w = 320;\n   }\n   h = 224;\n}\n\nvoid turn(void)\n{\n   w = 256;\n   h = 224;\n   h = 224;\n}\n"

    def places(function, line):
        file, pattern = _within("o.c", rf"void {function}\(void\)", line)
        assert file == "o.c"
        return len(re.findall(pattern, source, re.MULTILINE))

    assert places("draw", "w = 320;") == places("draw", "h = 224;") == places("turn", "w = 256;") == 1
    assert places("draw", "w = 256;") == places("turn", "w = 320;") == 0  # the other function's
    assert places("turn", "h = 224;") == 0
