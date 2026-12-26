import re

import pytest

from reap.appdata import CoreOption
from reap.errors import ScanError
from reap.scan.assembled import read_assembled
from reap.scan.coreoptions import Calls, Family, Open, Options, Structs, Texts, Unset
from reap.scan.tree import DictTree

SEND = "environ_cb(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2, &options_us);"
OFF_ON = (("off", None), ("on", None))


def struct(name, key=None, default='"off"', label='"Label"', values='{ "off", NULL }, { "on", NULL }, { NULL, NULL }'):
    key = f'"core-{name}"' if key is None else key
    return f"static struct retro_core_option_v2_definition var_{name} = {{\n{key}, {label}, NULL, \"{{ help; }}\", NULL, NULL,\n{{ {values} }},\n{default}\n}};\n"


def scan(files, options):
    return read_assembled(DictTree(files), options)


# --- structs pushed onto a list, as FinalBurn Neo has them --------------------------------------------

PUSHED = Structs(
    "set_environment",
    r"list \. push_back \( & (?P<struct>\w+) \)",
    lists=("list", "defs"),
    known=(("core.cpp", r"^std::vector<const option\*> list;$"), ("core.cpp", r"^defs\[i\] = \*list\[i\];$")),
    texts=Texts("text.cpp", "all_texts", "pText", (("text.cpp", r"^pText\[i\] = all_texts\[language\]\[i\];$"),)),
)
DIPS = {"core-dip-*": Family("each switch", (("dips.cpp", r'^key = "core-dip-" << name;$'), ("core.cpp", r"^defs\[n\]\.key = dips\[d\]\.name;$")))}
TEXT_H = '#define T_ONE pText[  0]\n#define T_TWO pText[1]\n#define T_LIKE_TWO T_TWO\n#define T_PLAIN "Plain"\n#define T_LOOP T_POOL\n#define T_POOL T_LOOP\n#define T_EMPTY\n'
TEXT_CPP = 'static const char* all_texts[2][2] = {\n{\n"one", // the first\n"t" "wo",\n},\n{ "\\u4e00", "\\u4e8c" }\n};\npText[i] = all_texts[language][i];\n'
LOOP = "for (int d = 0; d < dips.size(); d++)\n{\ndefs[n].category = 0;\ndefs[n].key = dips[d].name;\nfor (int v = 0; v < 4; v++)\n{\ndefs[n].values[v].value = 0;\n}\nn++;\n}\n"


def pushing(*names):
    return "".join(f"list.push_back(&var_{name});\n" for name in names)


def pushed(body, structs=struct("a") + struct("b"), loop=LOOP, end=SEND, below="", **files):
    text = f"{structs}\nvoid set_environment()\n{{\nstd::vector<const option*> list;\n{body}defs[i] = *list[i];\n{loop}{end}\nif (version < 2) {{ free(defs); }}\n}}\n{below}"
    return {"core.cpp": text, "text.h": TEXT_H, "text.cpp": TEXT_CPP, "dips.cpp": 'key = "core-dip-" << name;\n', "Android.mk": "\n", **files}


def pushed_options(**how):
    return Options("core.cpp", **{"headers": ("text.h",), "flags": {"DEBUG": Unset(("Android.mk",))}, "assembled": PUSHED, "families": DIPS, **how})


def read_pushed(body, options=None, **given):
    return scan(pushed(body, **given), options or pushed_options())


def pushed_problem(message, body, options=None, **given):
    with pytest.raises(ScanError, match=message):
        read_pushed(body, options, **given)


def test_each_struct_put_in_the_list_is_an_option_under_a_condition_or_not():
    found = read_pushed(pushing("a") + "if (game.has_b)\n{\nif (more)\n{\n" + pushing("b") + "}\n}\nelse\n{\nlog();\n}\n")
    assert found.options == {"core-a": CoreOption("Label", "off", OFF_ON), "core-b": CoreOption("Label", "off", OFF_ON)}
    assert found.where == {"core-a": "core.cpp:1", "core-b": "core.cpp:6"} and found.left_out == {} and found.unread == ()
    assert found.made_keys == {"core-dip-*": "each switch"}


def test_a_text_the_core_replaces_is_the_tables_english_one_and_its_option_is_open():
    found = read_pushed(
        "var_a.desc = T_ONE;\nvar_a.info = T_NOWHERE;\nvar_a.values[1].value = T_LIKE_TWO;\nvar_a.default_value = T_TWO;\n" + pushing("a")
        + 'if (x)\n{\nvar_b.desc = T_PLAIN;\nvar_b.values[ 0].label = T_ONE;\nvar_b.values[1].label = NULL "";\nvar_b.default_value = "on";\n'.replace(' NULL "";', ' "On" "!";') + pushing("b") + "}\n"
    ).options
    assert found["core-a"] == CoreOption("one", "two", (("off", None), ("two", None)), open=True)
    assert found["core-b"] == CoreOption("Plain", "on", (("off", "one"), ("on", "On!")))  # a menu's word alone leaves the choices known


@pytest.mark.parametrize("change, default", [("values[1].value", "off"), ("default_value", "off")])
def test_a_choice_or_a_default_from_the_table_is_enough_to_open_an_option(change, default):
    option = read_pushed(f"var_a.{change} = T_ONE;\n" + pushing("a"), structs=struct("a", values='{ "off", NULL }, { "one", NULL }')).options["core-a"]
    assert option.open and option.default == ("one" if change == "default_value" else default)


def test_a_struct_the_build_leaves_out_or_never_sends_is_left_out_with_its_line():
    structs = struct("a") + "#ifdef DEBUG\n" + struct("b") + "#endif\n" + struct("c")
    found = read_pushed(pushing("a") + "#ifdef DEBUG\n" + pushing("b") + "#endif\n", structs=structs)
    assert list(found.options) == ["core-a"] and found.left_out == {"core-b": "core.cpp:8", "core-c": "core.cpp:14"}
    pushed_problem("core.cpp:.*: puts var_b in the list, and no struct of that name is compiled", pushing("a", "b"), structs=structs)
    both = "#ifdef DEBUG\n" + struct("a", '"core-debug"') + "#else\n" + struct("a") + "#endif\n"
    found = read_pushed(pushing("a"), structs=both)
    assert list(found.options) == ["core-a"] and found.left_out == {"core-debug": "core.cpp:3"}


@pytest.mark.parametrize("body, message", [
    ("list.emplace_back(&var_a);\n", r"core.cpp:15: `list \. emplace_back \( & var_a \)` in set_environment, which this reader doesn't follow"),
    ("var_a.info = var_a.desc = T_ONE;\n", "`var_a . info = var_a . desc = T_ONE` in set_environment, which"),
    ("if (x) list.push_back(&var_a);\n", r"`if \( x \) list \. push_back \( & var_a \)` in set_environment, which"),
    ("push_more(list);\n", "`push_more \\( list \\)` in set_environment, which"),
    ("tweak(&var_a);\n", "`tweak \\( & var_a \\)` in set_environment, which"),
    ("if (list.size())\n{\nx();\n}\n", "`if \\( list . size \\( \\) \\)` in set_environment, which"),
    ('var_a.key = "x";\n', "which this reader doesn't follow"),
    ('var_a.values[i].value = "x";\n', "which this reader doesn't follow"),
    ('var_a.values = "x";\n', "which this reader doesn't follow"),
    ('var_a.desc[0] = "x";\n', "which this reader doesn't follow"),
    ('defs[0].default_value = "x";\n', "which this reader doesn't follow"),
    (pushing("a", "a"), "puts var_a in the list twice, first on line 15"),
    ("for (;;)\n{\n" + pushing("a") + "}\n", "puts var_a in the list in a loop"),
    (pushing("a") + 'var_a.desc = "x";\n', "core.cpp:16: changes var_a once it's in the list"),
    ('if (x)\n{\nvar_a.desc = "x";\n}\n' + pushing("a"), "core.cpp:17: changes core-a under a condition of its own"),
    ('if (x)\n{\nif (y)\n{\nvar_a.desc = "x";\n}\n' + pushing("a") + "}\n", "changes core-a under a condition of its own"),
    ('while (x)\n{\nvar_a.desc = "x";\n}\n' + pushing("a"), "changes core-a under a condition of its own"),
    ('var_a.values[2].value = "x";\n' + pushing("a"), "changes choice 2 of core-a, which has 2"),
    ("var_a.desc = NULL;\n" + pushing("a"), "sets core-a's desc to no text"),
    ("var_a.desc = f();\n" + pushing("a"), "core.cpp:15: f has no text this reader finds"),
    ('var_a.desc = NULL "x";\n' + pushing("a"), "can't read the text here"),
    ("var_a.desc = T_EMPTY;\n" + pushing("a"), "can't read the text here"),
    ("var_a.desc = pText[0][1];\n" + pushing("a"), "pText has no text this reader finds"),
    ("var_a.desc = 3;\n" + pushing("a"), "core.cpp:15: can't read the text here"),
    ("var_a.desc = T_LOOP;\n" + pushing("a"), "stands for itself"),
    ("var_a.desc = pText[9];\n" + pushing("a"), "core.cpp:15: the first row of all_texts has no text 9"),
    (pushing("a") + "return;\n", "core.cpp:16: set_environment ends here for every game"),
    ("x = '}';\n" + pushing("a"), "core.cpp:15: a character in set_environment"),
    ("if (x)\n{\ny()\n}\n" + pushing("a"), "a statement of set_environment with no end"),
])
def test_a_statement_about_an_option_the_reader_doesnt_know_is_a_scanner_problem(body, message):
    pushed_problem(message, body)


def test_the_functions_own_blocks_lists_and_returns_are_followed():
    body = 'static struct category cats[] =\n{\n{ "a", "A" },\n{ 0 },\n};\nfor (;;) x();\n{\n' + pushing("a") + "}\nif (x)\n{\nreturn;\n}\n" + pushing("b")
    assert list(read_pushed(body).options) == ["core-a", "core-b"]
    sends_first = f"void s()\n{{\n{SEND}\n}}\n" + struct("a")
    pushed_problem("core.cpp: set_environment never ends", pushing("a") + "if (x)\n{\n#ifdef DEBUG\n}\n#endif\n", structs=sends_first, end="")


def test_a_macro_that_could_change_an_option_unseen_is_a_scanner_problem():
    paste = "#define SET(name, text) var_##name.default_value = text\n"
    later = 'void later()\n{\nSET(a, "on");\n}\n'
    pushed_problem("core.cpp:1: var_ starts a struct's name, for a macro to paste the rest onto", pushing("a"), structs=paste + struct("a"), below=later)
    pushed_problem("text.h:8: var_ starts a struct's name", pushing("a"), below=later, **{"text.h": TEXT_H + paste})
    pushed_problem("core.cpp:\\d+: var_ starts a struct's name", pushing("a"), structs="#define JOIN(a, b) a##b\n" + struct("a"), below='void later()\n{\nJOIN(var_, a).desc = 0;\n}\n')
    pushed_problem("text.h:8: var_a names an option's struct", "FIX;\n" + pushing("a"), **{"text.h": TEXT_H + '#define FIX var_a.desc = "x"\n'})
    harmless = "#define TEXT(x) std::string(x) // var_##x\nstatic int var_size_, vars_;\n"
    assert read_pushed('log(TEXT("SET"));\n' + pushing("a"), structs=harmless + struct("a")).options


def test_a_family_may_be_added_by_a_call_and_a_loop_that_gives_no_key_isnt_followed():
    cards = {"core-card-*": Family("each card", (("core.cpp", r"^add_cards\(list\);$"),)), **DIPS}
    assert set(read_pushed(pushing("a") + "add_cards(list);\n", pushed_options(families=cards)).made_keys) == {"core-card-*", "core-dip-*"}
    pushed_problem("`for \\( ; ; \\)` in set_environment|`add_cards \\( list \\)` in set_environment", pushing("a") + "for (;;)\n{\nadd_cards(list);\n}\n", pushed_options(families=cards))


def test_a_line_listed_for_another_file_accounts_for_none_of_this_ones():
    how = Structs(PUSHED.function, PUSHED.adds, PUSHED.lists, (*PUSHED.known, ("dips.cpp", r"^push_more\(list\);$")))
    dips = {"dips.cpp": 'key = "core-dip-" << name;\npush_more(list);\n'}
    assert read_pushed(pushing("a"), pushed_options(assembled=how), **dips).options
    pushed_problem("`push_more \\( list \\)` in set_environment", pushing("a") + "push_more(list);\n", pushed_options(assembled=how), **dips)
    pushed_problem("pText has no text this reader finds", "var_a.desc = T_ONE;\n" + pushing("a"), pushed_options(assembled=how), **dips)  # no table is named


def test_what_happens_to_the_options_elsewhere_in_the_file_is_a_scanner_problem():
    ask = "void check()\n{\nvar.key = var_a.key;\nask(var_b.key);\n/* var_a.desc */\n}\n"
    assert read_pushed(pushing("a", "b"), below=ask).options
    for line, name in {'var_a.default_value = "on";': "var_a", "var_b.key = 0;": "var_b", "x = &var_a;": "var_a", "list.clear();": "list"}.items():
        pushed_problem(f"core.cpp:.*: names {name} outside set_environment", pushing("a", "b"), below=f"void later()\n{{\n{line}\n}}\n")
    pushed_problem("names var_a outside set_environment", pushing("a"), end=f'{SEND}\nvar_a.desc = "x";')
    pushed_problem("'.*', which the core's list of options rests on, matches nothing", pushing("a").replace("list.", "x.") + "list = 0;\n", options=pushed_options(assembled=Structs("set_environment", "x", ("list",), (("core.cpp", "^nowhere$"),))))


def test_a_familys_loop_is_passed_over_and_touches_nothing_else():
    for line in ('defs[0].default_value = "x";', 'var_a.default_value = "x";', "defs[n] = var_z;", "swap(defs);"):
        pushed_problem("in set_environment, which this reader doesn't follow", pushing("a"), loop=LOOP.replace("n++;", f"{line}\nn++;"))
    for line in ('defs[n].key = "core-fixed";', 'if (x) defs[n].key = "core-fixed";'):  # a key that is none of the family's
        pushed_problem("in set_environment, which this reader doesn't follow", pushing("a"), loop=LOOP.replace("n++;", f"{line}\nn++;"))
    assert read_pushed(pushing("a"), loop=LOOP.replace("n++;", "if (defs[n].key == 0) x();\nn++;")).options
    another = LOOP.replace("dips", "cards")
    pushed_problem(r"`defs \[ n \] . category = 0` in set_environment, which", pushing("a"), loop=LOOP + another)
    pushed_problem("'.*', which the keys core-dip-\\* rests on, matches nothing: read how the core makes those keys now", pushing("a"), **{"dips.cpp": ""})
    pushed_problem("core.cpp:1: core-dip-a is one of the keys core-dip-\\*", pushing("a"), structs=struct("a", '"core-dip-a"'))


def test_the_function_is_the_one_the_build_compiles_and_ends_at_the_call_that_sends_the_list():
    body = pushing("a")
    text = pushed(body)["core.cpp"]
    for change, message in {
        text.replace("void set_environment()", "void set_environments()"): "core.cpp: defines 0 functions set_environment, not one",
        text + "void set_environment()\n{\n}\n": "core.cpp: defines 2 functions set_environment, not one",
        text.replace("}\n}\n", "}\n"): "a brace that is never closed",
        text.replace("SET_CORE_OPTIONS_V2,", "SET_VARIABLES,"): "core.cpp: sends no list of retro_core_option_v2_definition now",
    }.items():
        pushed_problem(message, body, **{"core.cpp": change})
    noted = text.replace("void set_environment()", "void set_environment() // for each game").replace("var_a = {", "var_a = // the first\n{")
    assert set(read_pushed(body, **{"core.cpp": noted}).options) == {"core-a"}
    twice = text + "#ifdef DEBUG\nvoid set_environment()\n{\n}\n#endif\nbool f()\n{\nif (set_environment()) {\n}\n}\n"
    assert read_pushed(body, **{"core.cpp": twice}).options
    pushed_problem("asks for WHATEVER, which nothing settles", "#ifdef WHATEVER\n" + body + "#endif\n")
    assert read_pushed(body + "#if 0\nlist.sort();\n#endif\n").options
    own = "#define HAS_B\n" + struct("a") + "#ifdef HAS_B\n" + struct("b") + "#endif\n"  # a name the file itself defines
    assert set(read_pushed(pushing("a") + "#ifdef HAS_B\n" + pushing("b") + "#endif\n", structs=own).options) == {"core-a", "core-b"}


def test_a_second_list_sent_from_the_file_is_a_scanner_problem():
    pushed_problem("core.cpp:.*: sends options a second time, and the reader reads one list", pushing("a"), below=f"void early()\n{{\n{SEND}\n}}\n")
    assert read_pushed(pushing("a"), below="env(RETRO_ENVIRONMENT_SET_VARIABLES, v); // RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2\n").options  # for an older RetroArch


def test_a_list_or_a_struct_every_file_can_change_is_looked_for_in_the_others():
    shared = "struct retro_core_options_v2 sent = {\ncats,\nrows\n};\n"
    how = Structs(PUSHED.function, PUSHED.adds, (*PUSHED.lists, "sent"), (*PUSHED.known, ("core.cpp", r"struct retro_core_options_v2 sent = \{$")))
    other = {"other.c": "// sent, var_a\nlog(\"sent\"); /* sent\nsent */ absent();\nsent.definitions[0].desc = 0;\n", "docs.md": "sent"}
    pushed_problem("other.c:4: names sent, which core.cpp declares for every file", pushing("a"), pushed_options(assembled=how), structs=shared + struct("a"), **other)
    assert read_pushed(pushing("a"), pushed_options(assembled=how), structs="static " + shared + struct("a"), **other).options
    for passed in ("other.c", "other"):
        files = {"other/x.c" if passed == "other" else "other.c": other["other.c"]}
        assert read_pushed(pushing("a"), pushed_options(assembled=how, passed={passed if passed == "other.c" else "other/": "why"}), structs=shared + struct("a"), **files).options
    open_struct = struct("a").removeprefix("static ")
    pushed_problem("other.c:1: names var_a, which core.cpp declares for every file", pushing("a"), structs=open_struct, **{"other.c": "extern struct x var_a;\n"})
    assert read_pushed(pushing("a"), structs=open_struct, **{"other.c": "var_ab = 0;\n"}).options


def test_a_struct_that_isnt_an_option_in_the_v2_form_is_a_scanner_problem():
    pushed_problem("core.cpp:12: the list holds no option", "")
    pushed_problem("var_a has no key, and is put in the list", pushing("a", "b"), structs=struct("a", "NULL") + struct("b"))
    pushed_problem("core.cpp:1: a row of 6 fields, not 8", pushing("a"), structs=struct("a").replace("NULL, NULL,\n", "\n"))
    pushed_problem("core.cpp:6: var_a is defined twice, first on line 1", pushing("a"), structs=struct("a") * 2)
    pushed_problem("core.cpp:1: core-a has one choice", pushing("a"), structs=struct("a", values='{ "off", NULL }'))
    pushed_problem("core-a is declared twice, first at core.cpp:1", pushing("a", "b"), structs=struct("a") + struct("b", '"core-a"'))
    pushed_problem("core.cpp: defines no retro_core_option_v2_definition the build compiles", "", structs="#ifdef DEBUG\n" + struct("a") + "#endif\n")
    assert read_pushed(pushing("a"), structs=struct("a", default='"none"')).first_choice == ("core-a",)


def test_the_table_of_texts_starts_with_a_row_and_is_copied_by_the_lines_given():
    change = "var_a.desc = T_ONE;\n" + pushing("a")
    pushed_problem("text.cpp:1: all_texts doesn't start with a row of texts", change, **{"text.cpp": TEXT_CPP.replace("{\n{", "{\n0, {")})
    pushed_problem("which the language of the menu's texts rests on, matches nothing", change, **{"text.cpp": TEXT_CPP.replace("[language]", "[0]")})
    pushed_problem("text.cpp: declares 0 tables all_texts, not one", change, **{"text.cpp": "pText[i] = all_texts[language][i];\n"})


# --- structs put in the slots of an enum, as MAME 2003-Plus has them -----------------------------------

SLOTS = Structs(
    "init_options",
    r"defaults \[ (?P<slot>\w+) \] = (?P<struct>\w+)",
    lists=("defaults",),
    slots=("core.h", "SLOTS"),
    known=(("core.c", r"^sent\[n\] = defaults\[i\];$"),),
)
CORE_H = '#ifdef __cplusplus\nextern "C" {\n#endif\n#define NAME "core"\n#define CPUS 2 /* most */\nenum SLOTS /* the order */\n{\n  OPT_A = 0,\n  OPT_CLOCK, /* CPU 1 */\n  OPT_CLOCK_2,\n#if (HAS_X || HAS_Y)\n  OPT_X,\n#endif\n  OPT_B,\n  OPT_end /* last */\n};\n'
CLOCK_LOOP = "for(cpu = 0; cpu < CPUS; cpu++)\n{\ndefaults[OPT_CLOCK + cpu] = var_clock;\ndefaults[OPT_CLOCK + cpu].key = keys[cpu];\n}\n"
FILLS = "defaults[OPT_A] = var_a;\n" + CLOCK_LOOP + "#if (HAS_X || HAS_Y)\ndefaults[OPT_X] = var_x;\n#endif\ndefaults[OPT_B] = var_b;\ndefaults[OPT_end] = var_null;\n"
STRUCTS = struct("a", 'NAME"_a"') + struct("b", 'NAME "_b"') + struct("clock", 'NAME"_clock"') + struct("x", 'NAME"_x"') + struct("null", "NULL")


def slotted(fills=FILLS, structs=STRUCTS, header=CORE_H, below="", clocks=r"OPT_CLOCK \+ cpu"):
    families = {"core_*clock*": Family("each CPU", (("core.c", rf"^defaults\[{clocks}\]\.key = keys\[cpu\];$"),))}
    return scan(
        {"core.c": f"{structs}void init_options(void)\n{{\nint cpu;\n{fills}send();\n}}\nvoid send(void)\n{{\nsent[n] = defaults[i];\n{SEND}\n}}\n{below}", "core.h": header, "Android.mk": "\n"},
        Options("core.c", headers=("core.h",), flags={name: Unset(("Android.mk",)) for name in ("HAS_X", "HAS_Y")}, assembled=SLOTS, families=families),
    )


def slotted_problem(message, **given):
    with pytest.raises(ScanError, match=message):
        slotted(**given)


def test_each_struct_in_a_slot_with_a_key_of_its_own_is_an_option():
    found = slotted()
    assert found.options == {"core_a": CoreOption("Label", "off", OFF_ON), "core_b": CoreOption("Label", "off", OFF_ON)}
    assert found.left_out == {"core_x": "core.c:17"}  # and nothing of the clock's, whose own key is never sent
    assert found.made_keys == {"core_*clock*": "each CPU"}
    assert slotted(fills=FILLS.replace("CPUS", "2"), structs=STRUCTS.replace(struct("null", "NULL"), "static struct retro_core_option_v2_definition var_null = {};\n")).options == found.options
    assert slotted(fills='var_a.default_value = "on";\n' + FILLS).options["core_a"].default == "on"


def test_a_slot_with_no_option_ends_the_list_so_it_is_a_scanner_problem():
    slotted_problem("core.c: nothing fills the slot OPT_B of SLOTS, and the list RetroArch gets ends at an empty one", fills=FILLS.replace("defaults[OPT_B] = var_b;\n", ""))
    slotted_problem("nothing fills the slot OPT_X of SLOTS", header=CORE_H.replace("#if (HAS_X || HAS_Y)\n  OPT_X,\n#endif\n", "OPT_X,\n"))
    slotted_problem("nothing fills the slot OPT_CLOCK_3 of SLOTS", header=CORE_H.replace("OPT_CLOCK_2,", "OPT_CLOCK_2,\nOPT_CLOCK_3,"))
    slotted_problem("core.c:.*: fills the slot OPT_B, which has var_b", header=CORE_H.replace("CPUS 2", "CPUS 3"))
    slotted_problem("fills the slot OPT_B only under a condition", fills=FILLS.replace("defaults[OPT_B] = var_b;", "if (x)\n{\ndefaults[OPT_B] = var_b;\n}"))
    slotted_problem("fills the slot OPT_A again, which had var_a", fills=FILLS.replace("[OPT_B]", "[OPT_A]"))
    slotted_problem("fills OPT_NEW, which SLOTS in core.h doesn't list", fills=FILLS + "defaults[OPT_NEW] = var_x;\n")
    slotted_problem("the slots of SLOTS with no option are filled by none, and the last alone, OPT_end, should be", fills=FILLS.replace("var_null", "var_x"))
    slotted_problem("filled by var_none, var_null, and the last alone", structs=STRUCTS + struct("none", "NULL"), fills=FILLS.replace("= var_b", "= var_none"))


def test_an_enum_or_a_loop_the_reader_cant_follow_is_a_scanner_problem():
    slotted_problem("core.h:6: the slots of SLOTS aren't numbered one after another", header=CORE_H.replace("OPT_B,", "OPT_B = 9,"))
    slotted_problem("core.h: has 0 enums SLOTS, not one", header=CORE_H.replace("enum SLOTS", "enum SLOT"))
    assert slotted(header=CORE_H.replace("enum SLOTS /* the order */", "enum SLOTS // the order")).options
    for define in ("CPUS MAX_CPU", "CPU 2", "CPUS 2\n#undef CPUS"):
        slotted_problem("can't read CPUS, how many slots this fills", header=CORE_H.replace("CPUS 2", define))
    for place in ("cpu", "OPT_NOPE + cpu"):
        slotted_problem("in init_options, which this reader doesn't follow", fills=FILLS.replace("OPT_CLOCK + cpu", place), clocks=re.escape(place))
    for old, new in {"cpu = 0;": "cpu = 1;", "[OPT_CLOCK + cpu] = var_clock": "[OPT_CLOCK + cpu] = var_unknown"}.items():
        slotted_problem("in init_options, which this reader doesn't follow", fills=FILLS.replace(old, new))
    slotted_problem("in init_options, which this reader doesn't follow", fills=FILLS.replace("keys[cpu];\n", "keys[cpu];\ndefaults[OPT_A].desc = 0;\n"))
    slotted_problem("in init_options, which this reader doesn't follow", fills="if (x)\n{\n" + CLOCK_LOOP + "}\n" + FILLS.replace(CLOCK_LOOP, ""))
    slotted_problem("names defaults outside init_options", below='void per_game(void)\n{\ndefaults[OPT_A].default_value = "on";\n}\n')
    assert slotted(below="void ask(void)\n{\nvar.key = defaults[index].key;\n}\n").options


# --- one struct filled again for each option, as NeoCD has it -----------------------------------------

FILLED = Calls(
    "build", "fill", "option", r"list \. push \( option \)", lists=("list",),
    known=(("core.cpp", r"^list\.clear\(\);\ndefinition option;$"), ("core.cpp", r"^list\.push\(definition\{\}\);$"), ("core.cpp", r"^void fill\(definition& option, .*\)$")),
)
CONSTANTS = 'static constexpr const char* KEY_A = "core_a";\nstatic constexpr const char* ON = "On";\nstatic const char* const ON_OFF[] = { ON, "Off", NULL };\n'
BIOS = 'void fillBios(definition& option)\n{\noption = definition{};\noption.key = "core_bios";\noption.desc = "BIOS";\noption.values[0].value = files[0];\n}\n'
CALLS = 'fill(option, KEY_A, "A", "video", ON, ON_OFF);\nlist.push(option);\nif (!files.empty())\n{\nfillBios(option);\nlist.push(option);\n}\n'


def called(calls=CALLS, constants=CONSTANTS, bios=BIOS, below="", **options):
    text = f"{constants}void fill(definition& option, const char* key)\n{{\noption.key = key;\n}}\n{bios}void build()\n{{\nlist.clear();\ndefinition option;\n{calls}list.push(definition{{}});\n}}\n{below}void init()\n{{\n{SEND}\n}}\n"
    filled = {"core_bios": Open((("core.cpp", r"^option\.values\[0\]\.value = files\[0\];$"),), makes_default=True)}
    return scan({"core.cpp": text, "Android.mk": "\n"}, Options("core.cpp", **{"flags": {"X": Unset(("Android.mk",))}, "filled": filled, "assembled": FILLED, **options}))


def called_problem(message, *calls, **given):
    with pytest.raises(ScanError, match=message):
        called(*calls, **given)


def test_each_call_that_fills_the_struct_is_an_option_with_the_constants_it_names():
    found = called()
    assert found.options == {
        "core_a": CoreOption("A", "On", (("On", "On"), ("Off", "Off"))),
        "core_bios": CoreOption("BIOS", None, (), open=True),  # its choices and its default are the files on the device
    }
    assert found.where == {"core_a": "core.cpp:19", "core_bios": "core.cpp:23"} and found.left_out == {} and found.unread == ()


def test_a_list_of_choices_declared_once_for_each_build_is_the_one_compiled():
    lists = 'static const char* const ON_OFF[] = { ON, "Off", NULL };\n'
    both = CONSTANTS.replace(lists, f'#ifdef X\n{lists.replace("ON,", chr(34) + "Auto" + chr(34) + ",")}#else\n{lists}#endif\n')
    assert called(constants=both).options["core_a"].values == (("On", "On"), ("Off", "Off"))
    called_problem("core.cpp: declares 2 tables ON_OFF, not one", constants=CONSTANTS + lists)


def test_a_call_the_build_leaves_out_is_named_by_its_line():
    found = called(CALLS + '#ifdef X\nfill(option, "core_x", "X", "video", ON, ON_OFF);\nlist.push(option);\n#endif\n')
    assert "core_x" not in found.options and found.unread == ("core.cpp:27",)
    assert called(below="void again(definition& option)\n{\nfillBios(option);\n}\n").unread == ()  # none of the list's


@pytest.mark.parametrize("old, new, message", [
    ("list.push(option);\nif", "if", "core.cpp:22: fills option again before core_a is in the list"),
    ("list.push(option);\n}", "}", "core.cpp:23: fills option with core_bios, and never puts it in the list"),
    ("list.push(option);\nif", "list.push(option);\nlist.push(option);\nif", "core.cpp:21: puts option in the list, and nothing fills it just before"),
    ("list.push(option);\nif", "if (x)\n{\nlist.push(option);\n}\nif", "puts option in the list, and nothing fills it just before"),
    ("list.push(option);\nif", 'option.default_value = "Off";\nlist.push(option);\nif', "`option . default_value = \"Off\"` in build, which this reader doesn't follow"),
    ("list.push(option);\nif", "list.push(option);\nlist.pop();\nif", "`list . pop \\( \\)` in build, which this reader doesn't follow"),
    ("if (!files.empty())", "for (auto& f : files)", "core.cpp:23: names the options in a loop"),
    ("KEY_A", "KEY_B", "KEY_B has no text this reader finds"),
    ("KEY_A", "NULL", "core.cpp:19: an option with no key"),
    ('"A"', "NULL", "core.cpp:19: an option with no label"),
    (", ON_OFF", "", "in build, which this reader doesn't follow"),
    ("ON_OFF", "make(ON, OFF)", "in build, which this reader doesn't follow"),
    ("ON_OFF", "LISTS[0]", "in build, which this reader doesn't follow"),
    ("ON_OFF", "OFF_ON", "core.cpp: declares 0 tables OFF_ON, not one"),
    ("fillBios", "fillFont", "core.cpp: defines 0 functions fillFont, not one"),
])
def test_a_call_the_reader_doesnt_know_is_a_scanner_problem(old, new, message):
    assert old in CALLS
    called_problem(message, CALLS.replace(old, new))


def test_a_list_or_a_function_of_an_options_own_the_reader_cant_follow_is_a_scanner_problem():
    called_problem("core.cpp:3: ON_OFF isn't a list of texts that ends in NULL", constants=CONSTANTS.replace(", NULL", ""))
    for old, new in {"{ ON,": "{ NULL,", '"Off"': '""', "ON, ": "{ ON }, ", 'ON, "Off", NULL ': ""}.items():
        called_problem("core.cpp:3: ON_OFF isn't a list of texts that ends in NULL", constants=CONSTANTS.replace(old, new))
    called_problem("fillBios sets the option's key twice", bios=BIOS.replace("option.desc", "option.key"))
    called_problem("fillBios sets the option's desc under a condition", bios=BIOS.replace('option.desc = "BIOS";', 'if (x)\n{\noption.desc = "BIOS";\n}'))
    for line in ('option.key = "core_bios";\n', 'option.desc = "BIOS";\n'):
        called_problem("fillBios gives an option no key or no label this reader finds", bios=BIOS.replace(line, ""))
    called_problem("core_bios's choices are made by fillBios: find how, and add it to `filled`", filled={})
    called_problem("core_bios's choices rests on, matches nothing", bios=BIOS.replace("files[0]", "names[0]"))
    called_problem("core.cpp: ON_OFF is set again on line 19 of core.cpp", 'ON_OFF[0] = "Auto";\n' + CALLS)
    called_problem("names list outside build", below="void later()\n{\nlist.clear();\n}\n")


def test_an_option_whose_default_the_core_makes_may_not_declare_one():
    filled = {"core_a": Open((("core.cpp", "^list.push\\(definition"),), makes_default=True), "core_bios": Open((("core.cpp", "^list.push\\(definition"),))}
    called_problem("core_a is declared with the default 'On', and the core's Options says the core makes it as it runs", filled=filled)
    called_problem("core_bios has no default and no choice to start at", filled={"core_bios": filled["core_bios"]})


def test_the_patterns_of_the_specs_compile():
    from reap.scan.corespecs import SPECS

    held = {core: spec.options for core, spec in SPECS.items() if spec.options.assembled}
    assert held
    for core, options in held.items():
        re.compile(options.assembled.adds)
        for _file, pattern in (*options.assembled.known, *(pin for family in options.families.values() for pin in family.rests_on)):
            re.compile(pattern)
