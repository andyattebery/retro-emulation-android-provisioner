import re

import pytest

from reap.appdata import CoreOption
from reap.errors import ScanError
from reap.scan.coreoptions import Open, Options, Set, Table, Unset, read_options
from reap.scan.tree import DictTree

V2, V1, V0 = "retro_core_option_v2_definition", "retro_core_option_definition", "retro_variable"
CALLS = {V2: "SET_CORE_OPTIONS_V2_INTL", V1: "SET_CORE_OPTIONS_INTL", V0: "SET_VARIABLES"}
END = {V2: "{ NULL, NULL, NULL, NULL, NULL, NULL, {{0}}, NULL },", V1: "{ NULL, NULL, NULL, {{0}}, NULL },", V0: "{ NULL, NULL },"}
ON_OFF = '{ { "off", NULL }, { "on", "On" }, { NULL, NULL } }'


def row(key="core_a", values=ON_OFF, default='"off"', label='"A"'):
    return f'{{ "{key}", {label}, NULL, "Help, {{ with }} marks; // and all", NULL, "video", {values}, {default} }},\n'


def file(rows, kind=V2, above="", name="option_defs_us", calls=None):
    """An options file as the cores have it: in its own guard, the list, then the function that sends it."""
    sends = "\n".join(f"   environ_cb(RETRO_ENVIRONMENT_{call}, &x);" for call in calls or (CALLS[kind],))
    return (
        f"#ifndef CORE_OPTIONS_H__\n#define CORE_OPTIONS_H__\n{above}\nstruct {kind} {name}[] = {{\n{rows}{END[kind]}\n}};\n"
        f"#ifndef HAVE_NO_LANGEXTRA\nstruct {kind} *option_defs_intl[2] = {{ option_defs_us }};\n#endif\nvoid set(void)\n{{\n{sends}\n}}\n#endif\n"
    )


def read(text, files=(), **options):
    return read_options(DictTree({"options.h": text, **dict(files)}), Options("options.h", **options))


def problem(message, text, files=(), **options):
    with pytest.raises(ScanError, match=message):
        read(text, files, **options)


# --- rows --------------------------------------------------------------------------------------------


def test_each_list_type_gives_its_key_label_choices_and_default():
    option = CoreOption("A", "off", (("off", None), ("on", "On")))
    found = read(file(row()))
    assert found.options == {"core_a": option} and found.where == {"core_a": "options.h:5"} and found.first_choice == ()
    assert read(file(f'{{ "core_a", "A", "Help", {ON_OFF}, "off", }},\n', V1)).options == {"core_a": option}
    # the oldest type's first choice is its default, and it gives no labels
    found = read(file('{ KeyA, "A: b; off|4:3|on" },\n', V0, above='static constexpr const char* KeyA = "core-a";'))
    assert found.options == {"core-a": CoreOption("A: b", "off", (("off", None), ("4:3", None), ("on", None)))}
    # split as RetroArch splits it: at the first "; ", with no empty choice
    assert read(file('{ "core_a", "A;b; off||on|" },\n', V0)).options == {"core_a": CoreOption("A;b", "off", (("off", None), ("on", None)))}
    problem("options.h:5: core_a has no choice", file('{ "core_a", "A;off|on" },\n', V0))


def test_the_list_is_chosen_by_its_type_not_its_name():
    older = f'struct {V1} option_defs_us[] = {{\n{{ "core_old", "Old", NULL, {ON_OFF}, "off" }},\n{END[V1]}\n}};'
    assert list(read(file(row(), above=older, name="option_defs_us_v2", calls=(CALLS[V2], CALLS[V1]))).options) == ["core_a"]
    problem("options.h: sends options by a call for retro_core_option_v2_definition, and has no such list", file(
        f'{{ "core_a", "A", NULL, {ON_OFF}, "off" }},\n', V1, calls=(CALLS[V2], CALLS[V1])))  # the newer list has moved elsewhere
    problem("options.h: 2 lists of the type RetroArch takes, on lines 3 and 7", file(row(), above=f"struct {V2} other[] = {{\n{row()}{END[V2]}\n}};"))


def test_a_default_left_out_or_that_is_no_choice_is_the_first_choice_and_is_noted():
    rows = row("core_b", default='"100%"') + row("core_c", default="NULL") + f'{{ "core_d", "D", NULL, NULL, NULL, NULL, {ON_OFF} }},\n' + row(default='"on"')
    found = read(file(rows))
    assert {key: option.default for key, option in found.options.items()} == {"core_a": "on", "core_b": "off", "core_c": "off", "core_d": "off"}
    assert found.first_choice == ("core_b", "core_c", "core_d")


def test_texts_are_joined_and_unescaped_as_c_does_and_a_list_may_leave_out_its_null_pair():
    found = read(file(row(values=r'{ { "a\"b" /* x */ "\\", "50°\n" }, { "c", "" }, }', default='"c"', label='"Up"\n   " to"')))
    assert found.options["core_a"] == CoreOption("Up to", "c", (('a"b\\', "50°\n"), ("c", "")))


@pytest.mark.parametrize("rows, message", [
    ('{ "core_a", "A", NULL, "off" },\n', "options.h:5: a row of 4 fields, not 8"),
    (f'{{ "core_a", "A", NULL, NULL, NULL, {ON_OFF}, "off" }},\n', "options.h:5: a list where the row has a text"),  # one NULL short
    (row() + row(), "options.h:6: core_a is declared twice, first at options.h:5"),
    (END[V2] + "\n" + row(), "options.h:6: a row after the one that ends the list, on line 5"),
    (row(values='{ { "off", NULL }, { NULL, NULL } }'), "options.h:5: core_a has one choice"),
    (row(values="{ { NULL, NULL } }"), "options.h:5: core_a has no choice"),
    (row(values='{ { "off", NULL }, { "off", NULL } }'), "options.h:5: core_a: a choice is listed twice"),
    (row(values='{ { "off", NULL }, { NULL, NULL }, { "on", NULL } }'), "options.h:5: core_a has a choice after the one that ends its list"),
    (row(values='{ { "off", NULL }, { "", NULL }, { "on", NULL } }'), "options.h:5: core_a has a choice after the one that ends its list"),
    (row("") + row(), "options.h:6: a row after the one that ends the list, on line 5"),  # RetroArch stops at an empty key too
    (row(label="NULL"), "options.h:5: core_a has no label"),
    (row(values="CHOICES"), "options.h:5: CHOICES has no text this reader finds"),  # never an empty list
    (row(default="DEFAULT(1)"), "options.h:5: DEFAULT is a macro that takes arguments"),
    (row(default='x ? "off" : "on"'), "options.h:5: x has no text"),
    (row(default='"off" ? "a" : "b"'), r"options.h:5: can't read '\?' here"),
    (row(default="SELF"), "options.h:5: SELF stands for itself"),
    (row(label='"50\\xC2\\xB0"'), r"options.h:5: can't read \\x in a text"),  # an escape no core uses
    (row(label='"\ufffd"'), "options.h:5: '\ufffd' isn't UTF-8"),  # what the git cache makes of a byte it can't decode
    ("// c:\\dir\\\n" + row(), "options.h:5: a // comment or a text that goes on past a backslash"),  # which hides the row from C
    ("#ifdef A\n#elifdef B\n#endif\n" + row(), "options.h:6: #elifdef, which this reader doesn't follow"),
    ("#endif\n" + row(), "options.h:5: #endif without #if"),
], ids=lambda value: None if len(value) > 60 else value)
def test_a_row_the_reader_cant_read_is_a_scanner_problem(rows, message):
    # two defines in place of the guard, so that the first row stays on line 5
    guard, defines = "#ifndef CORE_OPTIONS_H__\n#define CORE_OPTIONS_H__\n", "#define DEFAULT(x) #x\n#define SELF SELF\n"
    problem(message, file(rows).replace(guard, defines).removesuffix("#endif\n"))


# --- what the build compiles --------------------------------------------------------------------------

JNI = {"Android.mk": "FLAGS := -DHAVE_NET -DSHIFT=20\n"}
NET = {"HAVE_NET": Set((("Android.mk", "-DHAVE_NET"),)), "PSP": Unset(("Android.mk",))}


def test_conditions_decide_rows_choices_defaults_and_parts_of_a_text():
    text = file(
        '{ "core_a",\n#ifdef HAVE_NET\n"With"\n#endif\n" net", NULL, NULL, NULL, NULL,\n{ { "off", NULL },\n#if defined(PSP)\n{ "low", NULL },\n#elif defined(ANDROID)\n'
        '{ "on", NULL },\n#endif\n},\n#ifndef PSP\n"on"\n#else\n"off"\n#endif\n},\n#ifdef PSP\n' + row("core_psp") + "#endif\n"
    )
    assert read(text, JNI, flags=NET).options == {"core_a": CoreOption("With net", "on", (("off", None), ("on", None)))}


def test_the_options_the_build_leaves_out_are_named_with_their_lines():
    rows = (
        "#ifdef PSP\n" + row("core_psp") + "#else\n" + row("core_else") + "#endif\n"  # lines 5 to 9
        '{\n#if defined(PSP)\n"core_low",\n#elif defined(HAVE_NET)\nPREFIX "net",\n#else\n"core_" "none",\n#endif\n'  # a key in each branch, lines 10 to 17
        f'"A", NULL, NULL, NULL, NULL, {ON_OFF}, "off" }},\n'
        "#ifndef HAVE_NET\n" + row("core_else") + "#if SHIFT\n" + row("core_deep") + "#endif\n#endif\n"  # one the build has elsewhere, and a condition in a branch not taken
        + "#ifdef PSP\n{ NULL },\n#endif\n" + row()
    )
    found = read(file(rows, above='#define PREFIX "core_"'), JNI, flags={**NET, "SHIFT": Set((("Android.mk", "-DSHIFT=20"),), "20")})
    assert list(found.options) == ["core_else", "core_net", "core_a"]
    assert found.left_out == {"core_psp": "options.h:6", "core_low": "options.h:12", "core_none": "options.h:16", "core_deep": "options.h:22"}


@pytest.mark.parametrize("left_out, found", [
    ('#ifdef PSP\nROW\n#endif\n', ["core_whole"]),  # one name for a whole row
    ('#ifdef PSP\n' + row().replace('"core_a"', 'PREFIX "x"') + '#endif\n', ["core_x"]),
    ('#ifdef PSP\n' + row("core_x", label="NOT_FOR_THIS_BUILD") + row("core_y", label='"\\xC2 \ufffd"') + '#endif\n', ["core_x", "core_y"]),  # only the key has to be read
    ('#ifdef PSP\n' + row().replace('"core_a", "A"', "KEY_AND_LABEL") + '#endif\n', ["core_x"]),  # only the key, in one name with the rest too
    ('#ifdef HAVE_NET\n#ifdef PSP\n' + row("core_x") + '#endif\n#else\n' + row("core_y") + '#endif\n', ["core_x", "core_y"]),  # an #else after another #if has closed
    (row("core_x").replace('"core_x"', '"core_x"\n#ifdef PSP\n"_psp"\n#endif\n'), ["core_x_psp"]),  # a key that goes on past a condition
    (row("core_x").replace('"core_x"', '\n#ifdef PSP\n"core_p"\n#elif defined(HAVE_NET)\n"core_n"\n#else\n"core_o"\n#endif\n"_x"\n'), ["core_p_x", "core_o_x"]),
    (row("core_x").replace('"core_x",', '\n#if defined(PSP)\n"core_p",\n#elif defined(HAVE_NET)\n"core_n",\n#endif\n'), ["core_p"]),  # with no #else, the text after it is no key
    ('#ifdef PSP\n{ "core_p", "A",\n#else\n{ "core_o", "A",\n#endif\n' + row("core_x").split('"A", ')[1], ["core_p"]),  # a row each branch opens
    ('#ifdef PSP\n{ NULL, "A" },\n{ "", "A" },\n#endif\n', []),
], ids=["macro-row", "macro-key", "label", "macro-both", "nested", "tail", "branches", "no-else", "opened", "no-key"])
def test_a_left_out_key_is_read_in_the_forms_a_row_takes(left_out, found):
    above = f'#define PREFIX "core_" // {{\n#define KEY_AND_LABEL "core_x", "\\xC2"\n#define ROW {row("core_whole").strip()}'
    reading = read(file(left_out + row(), above=above), JNI, flags=NET)
    assert sorted(reading.left_out) == sorted(found) and reading.unread == ()


@pytest.mark.parametrize("left_out, lines", [
    (row().replace('"core_a"', "PSP_KEY"), (6,)),  # a name only the other platform defines
    (row().replace('"core_a"', 'KEY("core_x")'), (6,)),
    ('ROW("core_x"),\n' + row().replace('"core_a"', '("core_x")'), (6, 7)),
    (row().replace('"core_a"', '.key = "core_x"'), (6,)),
    (row("core_\\xC2"), (6,)),
    ("this isn't C at all\n", (6,)),
], ids=["name", "macro", "row-macro", "designated", "escape", "prose"])
def test_a_left_out_key_that_cant_be_read_is_given_by_its_line_and_stops_nothing(left_out, lines):
    found = read(file("#ifdef PSP\n" + left_out + row("core_low") + "#endif\n" + row()), JNI, flags=NET)
    assert list(found.options) == ["core_a"] and list(found.left_out) == ["core_low"]
    assert found.unread == tuple(f"options.h:{line}" for line in lines)


def test_a_whole_row_in_one_name_is_found_again_with_an_escape_in_its_key():
    whole = row('core\\"x').strip()
    assert list(read(file("ROW\n", above=f"#define ROW {whole}")).options) == ['core"x']


def test_a_row_lost_among_the_branches_is_a_scanner_problem():
    problem("options.h:4: core_a not found again among the list's rows", file('#ifdef PSP\n{ "core_p",\n#endif\n' + row()), JNI, flags=NET)  # braces no build could close


def test_a_name_the_core_only_asks_for_is_listed_with_its_line():
    rows, files = "#ifdef PSP\n" + row("core_psp") + row("core_low") + "#endif\n" + row(), {**JNI, "core.c": '   var.key = "core_psp";\n'}
    asks = (("core.c", r'^\s*var\.key = "core_psp";'),)
    assert read(file(rows), files, flags=NET, by_name={"core_psp": asks}).left_out == {"core_low": "options.h:7"}
    problem("core.c: .*, which core_psp being asked for by name rests on, matches nothing: find whether the core still asks", file(rows), {**files, "core.c": ""}, flags=NET, by_name={"core_psp": asks})
    problem("options.h: core_a, which the core's Options says the build doesn't declare, is declared at options.h:9", file(rows), files, flags=NET, by_name={"core_a": asks})
    problem("options.h: core_b, which the core's Options says the build doesn't declare, is in no row of the list: the row has gone, or the start of every key is read wrong", file(rows), files, flags=NET, by_name={"core_b": asks})


def test_a_name_the_file_or_a_header_works_out_is_followed():
    gated = "#ifdef HAVE_CLOCK\n" + row("core_clock") + "#endif\n#if VR_ON\n" + row("core_vr") + "#endif\n" + row()
    clock = "#if defined(SHIFT) || defined(PSP)\n#define HAVE_CLOCK\n#endif"
    header = "#ifndef VR_H\n#define VR_H\n#if defined(HAVE_NET) && SHIFT > 10\n#define VR_ON 1\n#else\n#define VR_ON 0\n#endif\n#endif\n"
    flags = {**NET, "SHIFT": Set((("Android.mk", "-DSHIFT=20"),), "20")}
    assert list(read(file(gated, above=clock), {**JNI, "vr.h": header}, headers=("vr.h",), flags=flags).options) == ["core_clock", "core_vr", "core_a"]
    # the name is what it is where it's asked: a later line of the file doesn't count
    problem(r"options.h:5: asks for HAVE_CLOCK, which nothing settles", file(gated).replace("\n#endif\nvoid", f"\n#endif\n{clock}\nvoid"), {**JNI, "vr.h": header}, headers=("vr.h",), flags=flags)


def test_the_last_define_or_undef_above_a_line_is_the_one_that_counts():
    gated = "#ifdef HAVE_NET\n" + row("core_net") + "#endif\n" + row("core_a", default="FIRST")
    twice = '#undef HAVE_NET\n#define FIRST "off"\n#undef FIRST\n#define FIRST "on"'
    found = read(file(gated, above=twice), JNI, flags=NET).options
    assert list(found) == ["core_a"] and found["core_a"].default == "on"
    flags = {**NET, "FIRST": Set((("Android.mk", "-DHAVE_NET"),), '"on"')}
    problem("options.h:5: FIRST has no text this reader finds", file(row(default="FIRST"), above="#undef FIRST"), JNI, flags=flags)


def test_only_the_lists_own_conditions_are_asked():
    problem("options.h:4: #endif without #if", file(row(), above="#endif\n#endif"))  # the first closes the guard
    assert list(read(file(row())).options) == ["core_a"]  # HAVE_NO_LANGEXTRA, below the list, is settled by nothing
    problem("options.h:5: asks for HAVE_NET, which nothing settles", file("#ifdef HAVE_NET\n#endif\n" + row()))
    # a list the build doesn't compile isn't the one it sends
    other = f"#ifdef PSP\nstruct {V2} option_defs_us[] = {{\n{row('core_psp')}{END[V2]}\n}};\n#endif"
    assert list(read(file(row(), above=other), JNI, flags=NET).options) == ["core_a"]


def test_a_name_stands_for_the_text_the_file_a_header_or_the_build_gives_it():
    header = "#ifndef PREFIX_H\n#define PREFIX_H\n#ifndef CORE_NAME\n#define CORE_NAME \"core\"\n#endif\n#define CHOICES \\\n   { \\\n      { \"1\", NULL }, { \"2\", NULL }, \\\n      { NULL, NULL }, \\\n   }\n#endif\n"
    text = file(row().replace('"core_a"', 'CORE_NAME "-a"').replace(ON_OFF, "CHOICES").replace('"off"', "FIRST"), above='#define FIRST "2"  // the "usual" one')
    made = {"flags": {"CORE_NAME": Unset(("Android.mk",))}, "headers": ("prefix.h",)}
    assert read(text, {**JNI, "prefix.h": header}, **made).options == {"core-a": CoreOption("A", "2", (("1", None), ("2", None)))}
    made["flags"] = {"CORE_NAME": Set((("Android.mk", "-DHAVE_NET"),), '"built"')}
    assert list(read(text, {**JNI, "prefix.h": header}, **made).options) == ["built-a"]


def test_a_constant_counts_where_the_build_compiles_it_and_two_are_a_scanner_problem():
    rows = "{ Key, \"A; off|on\" },\n"
    pointer, array = 'static const char* const Key = "core_x";\n', 'const char Key[] = "core_a";\n'
    assert list(read(file(rows, V0, above=f"#ifdef PSP\n{pointer}#endif\n{array}"), JNI, flags=NET).options) == ["core_a"]
    problem("Key has 2 texts this reader finds", file(rows, V0, above=pointer + array))


def test_a_constant_set_again_as_the_core_runs_is_a_scanner_problem():
    uses = file(row(default="START"), above='static const char *START = "off";\n')
    assert read(uses + 'if (START == x) y.START = "on"; z->START = "on"; // START = "on"\n').options["core_a"].default == "off"
    for line in ('START = "on";', 'if (x) START = "on";', 'else START = "on";', 'case 1: START = "on";', 'default: START = "on";', 'x = START = "on";', '*START = x;', "START[0] = x;"):
        problem(r"options.h:6: START is set again on line \d+ of options.h, so what it stands for as the core runs has to be read", uses + f"void f(void)\n{{\n   {line}\n}}\n")
    problem("START has no text this reader finds", uses.replace("static const char *START", "static const std::string START"))  # not that it's set again
    other = uses.replace('"off";\n', '"off";\n#else\nstatic const char *START = "on";\n#endif\n', 1).replace("static const", "#ifndef PSP\nstatic const", 1)
    assert read(other, {"Android.mk": "\n"}, flags={"PSP": Unset(("Android.mk",))}).options["core_a"].default == "off"  # declared again, in another branch


def test_a_source_file_that_sets_a_name_the_build_files_settle_is_a_scanner_problem():
    text, files = file(row()), {**JNI, "core.cpp": "int a;\r\n#  define PSP\r\n#include \"options.h\"\r\n", "other.h": "#undef HAVE_NET\n"}
    problem(r"^core.cpp:2 \(PSP\), other.h:1 \(HAVE_NET\): sets a name the core's Options settles", text, files, flags=NET)
    assert read(text, files, flags=NET, passed={"core.cpp": "a tool", "other.h": "a tool's"}).options
    quiet = {**JNI, "core.cpp": "// #define PSP\n/*\n#define PSP\n*/\n#define PSP2 1\n#ifdef PSP\n#endif\n"}
    assert read(text, quiet, flags=NET).options
    assert read(text, {**JNI, "net.h": "#define HAVE_NET\n"}, headers=("net.h",), flags=NET).options  # a header it names is followed


def test_a_flag_whose_build_line_has_gone_or_come_is_a_scanner_problem():
    problem("Android.mk: '-DHAVE_NET', which HAVE_NET being set rests on, matches nothing: read what the build does now", file(row()), {"Android.mk": "FLAGS :=\n"}, flags=NET)
    problem("Android.mk:2: holds PSP, which the core's Options says the build doesn't define", file(row()), {"Android.mk": "-DHAVE_NET\nFLAGS += -DPSP\n"}, flags=NET)
    assert read(file(row()), {"Android.mk": "-DHAVE_NET -DPSP2 -DNO_PSP\n"}, flags=NET).options  # other names
    problem("settles PSP by no line of a build file", file(row()), flags={"PSP": Unset(())})


# --- choices the core makes when it runs --------------------------------------------------------------

FILL = (("core.c", r"^\s*values\[i\] = names\[i\];"),)


def test_choices_come_from_the_table_that_fills_them():
    alone = row(values='{ { "Grey", NULL }, { NULL, NULL } }', default='"Grey"')
    table = 'static const struct Preset _presets[] = {\n   { "Grey", PAL(0x7FFF, { 1 }), },\n#ifdef PSP\n   { "Low", 0 },\n#endif\n   { "Green \\"2\\"", {{1, 2}, 3} },\n};\nint x[] = { 1 };\n'
    files = {**JNI, "core.c": "   values[i] = names[i];\n", "presets.c": table}
    filled = {"core_a": Table("presets.c", "_presets", FILL)}
    assert read(file(alone), files, flags=NET, filled=filled).options == {"core_a": CoreOption("A", "Grey", (("Grey", None), ('Green "2"', None)))}
    problem("core.c: .*, which core_a's choices rests on, matches nothing", file(alone), {**files, "core.c": ""}, flags=NET, filled=filled)
    for rows, message in {  # a row left out unseen would leave a choice out
        '{ "Grey", 1 }, ROW("Mine"), { "Red", 2 }': "presets.c:1: can't read 'ROW' between the rows of _presets",
        '{ "Grey", 1 },\n#include "more.inc"\n{ "Red", 2 }': "presets.c:2: can't read '#' between the rows of _presets",
        '{ "Grey" MORE, 1 }': "presets.c:1: a row of _presets that doesn't start with a text alone",
        "{ 1 }": "presets.c:1: a row of _presets that doesn't start with a text alone",
    }.items():
        problem(message, file(alone), {**files, "presets.c": f"struct P _presets[] = {{ {rows} }};\n"}, flags=NET, filled=filled)
    joined = {**files, "presets.c": 'struct P _presets[] = { { "Gr" "ey", 1 }, { "Red" } };\n'}
    assert [value for value, _label in read(file(alone), joined, flags=NET, filled=filled).options["core_a"].values] == ["Grey", "Red"]
    problem("presets.c:2: the build doesn't compile the table _presets", file(alone), {**files, "presets.c": f"#ifdef PSP\n{joined['presets.c']}#endif\n"}, flags=NET, filled=filled)
    problem("presets.c: declares 0 tables _presets, not one", file(alone), {**files, "presets.c": ""}, flags=NET, filled=filled)


def test_an_open_option_keeps_what_the_source_declares_and_what_the_core_always_adds():
    rows = row("core_map_x", "{{ NULL, NULL }}", '"---"') + row("core_cart", "{ { NULL, NULL } }", "NULL") + row("core_host")
    files = {"core.c": "values[i] = names[i];\n"}
    filled = {"core_map_*": Open(FILL), "core_cart": Open(FILL, always=(("none", "disabled"),)), "core_host": Open(FILL)}
    found = read(file(rows), files, filled=filled)
    assert found.options == {
        "core_map_x": CoreOption("A", "---", (), open=True),
        "core_cart": CoreOption("A", "none", (("none", "disabled"),), open=True),
        "core_host": CoreOption("A", "off", (("off", None), ("on", "On")), open=True),
    }
    assert found.first_choice == ()  # core_cart's list is the core's to start
    problem("declares no core_cart, which the core's Options says how the core fills", file(row("core_map_x") + row("core_host")), files, filled=filled)


# --- the other files that send options ----------------------------------------------------------------


def test_another_file_that_sends_options_is_a_scanner_problem_unless_it_is_passed_over():
    sends = {"src/other.CPP": "// one\nvoid f() { env(RETRO_ENVIRONMENT_SET_VARIABLES, v); }\n", "test/run.c": "case RETRO_ENVIRONMENT_SET_CORE_OPTIONS:\n"}
    problem(r"^src/other.CPP:2, test/run.c:1: sends options to RetroArch", file(row()), sends)
    problem(r"^src/other.CPP:2: sends", file(row()), sends, passed={"test/": "tests"})
    assert read(file(row()), sends, passed={"test/": "tests", "src/other.CPP": "a frontend"}).options
    quiet = {
        "libretro.h": "#define RETRO_ENVIRONMENT_SET_VARIABLES 16\n/* pass RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2 */\n",
        "core.c": 'env(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_DISPLAY, &d);\nlog("RETRO_ENVIRONMENT_SET_VARIABLES");  // RETRO_ENVIRONMENT_SET_VARIABLES\n',
        "README.md": "RETRO_ENVIRONMENT_SET_VARIABLES",
    }
    assert read(file(row()), quiet).options
    problem("^core.c:1: sends", file(row()), {"core.c": "#define SEND(v) env(RETRO_ENVIRONMENT_SET_VARIABLES, v)\n"})


def test_an_options_file_that_sends_nothing_is_a_scanner_problem():
    problem("options.h: sends no options to RetroArch now", re.sub(r"environ_cb\(.*\);", "", file(row())))
