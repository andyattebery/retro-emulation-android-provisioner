import pytest

from reap.errors import ScanError
from reap.scan.apps.cpp import code_only, compiled as walk, compiled_lines, enum, if_holds

HEADER = """\
enum class Slot : int;  // declared here, defined below

enum class Slot : int
{
  A,  // the first
  B, C,
  // a comment of its own
  Folder = 8,
  Next,
  None = 0xFF
};

enum SlotKind : int { KIND_ONE, KIND_LOW = -1, KIND_ZERO };

enum class Flags
{
  First = 1 << 0,
};
"""


def test_an_enum_counts_on_from_the_last_number():
    lines = HEADER.splitlines()
    assert enum(lines, "Slot", "Slot.h") == [("A", 0), ("B", 1), ("C", 2), ("Folder", 8), ("Next", 9), ("None", 255)]
    assert enum(lines, "SlotKind", "Slot.h") == [("KIND_ONE", 0), ("KIND_LOW", -1), ("KIND_ZERO", 0)]


def test_an_enum_the_reader_cant_follow_is_a_scanner_problem():
    lines = HEADER.splitlines()
    with pytest.raises(ScanError, match=r"^Slot\.h: no enum Missing$"):
        enum(lines, "Missing", "Slot.h")
    with pytest.raises(ScanError, match=r"^Slot\.h:17: can't read this enumerator of Flags$"):
        enum(lines, "Flags", "Slot.h")
    with pytest.raises(ScanError, match=r"^Slot\.h: the enum Slot never ends$"):
        enum(lines[:7], "Slot", "Slot.h")


BUILD = {"ANDROID": "1", "HAVE_VULKAN": "1", "__ARM_ARCH": "8", "INLINE": "inline"}


def holds(expression):
    return if_holds(expression, BUILD.get, "config.def.h:7")


@pytest.mark.parametrize(
    "expression, expected",
    [
        ("defined(ANDROID)", True),
        ("defined ANDROID", True),
        ("!defined(ANDROID)", False),
        ("defined(_3DS) || defined(GEKKO)", False),
        ("defined(GEKKO) || defined(ANDROID) && defined(HAVE_VULKAN)", True),
        ("(defined(GEKKO) || defined(ANDROID)) && defined(PSP)", False),
        ("defined(WINAPI_FAMILY) && WINAPI_FAMILY == WINAPI_FAMILY_PHONE_APP", False),
        ("WINAPI_FAMILY == WINAPI_FAMILY_PHONE_APP", True),  # C's rule: neither is defined, and 0 == 0
        ("_MSC_VER >= 1910", False),
        ("0", False),
        ("TARGET_OS_TV", False),
        ("ANDROID", True),
        ("__ARM_ARCH == 7", False),
        ("__ARM_ARCH != 7 && __ARM_ARCH <= 0x8", True),
        ("defined(HAVE_OPENGLES2) || (defined(__MACH__)  && (MAC_OS_X_VERSION_MAX_ALLOWED < 101200))", False),
        ("defined(ANDROID) /* phones */", True),
        ("defined(ANDROID) // phones", True),
        ("1UL", True),
        ("!!defined(ANDROID)", True),
        ("!0 == 1", True),  # ! binds before ==, as in C
        ("__ARM_ARCH < 8", False),
        ("__ARM_ARCH <= 8", True),
        ("__ARM_ARCH > 8", False),
        ("__ARM_ARCH >= 8", True),
    ],
)
def test_a_condition_holds_by_cs_rules(expression, expected):
    assert holds(expression) is expected


@pytest.mark.parametrize(
    "expression",
    ["ANDROID + 1", "__has_include(<x.h>)", "defined(ANDROID) &&", "(defined(ANDROID)", "defined", "defined(ANDROID) || \\", "INLINE", "", "defined(ANDROID) defined(PSP)", "defined(1)", "010"],
)
def test_a_condition_the_reader_cant_follow_is_a_scanner_problem(expression):
    with pytest.raises(ScanError, match=r"^config\.def\.h:7: can't read #if "):
        holds(expression)


def test_a_name_the_caller_refuses_stops_the_read():
    def value(name):
        raise ScanError(f"no {name}")

    with pytest.raises(ScanError, match="^no __NEW__$"):
        if_holds("defined(__NEW__)", value, "a.h:1")


def compiled(source, start=0):
    lines = source.splitlines()
    return [text for _number, text in compiled_lines(lines, start, len(lines) - 1, lambda expression, number: holds(expression), "a.h")]


@pytest.mark.parametrize("set_there", ["#define PSP 1", "  #  undef ANDROID", "#ifdef GEKKO\n#define PSP\n#endif"])
@pytest.mark.parametrize("asked", ["#if defined(ANDROID) && !defined(PSP)", "#ifdef GEKKO\n#elif defined(PSP) || defined(ANDROID)"])
def test_a_condition_on_a_name_its_own_file_sets_is_a_scanner_problem(set_there, asked):
    source = f"{set_there}\n{asked}\nint a;\n#endif"
    start = set_there.count("\n") + 1
    for first in (0, start):  # the read may start after the line that sets the name, as one function's does
        with pytest.raises(ScanError, match=rf"^a\.h:\d+: #\w+ asks for (PSP|ANDROID), which line \d of the file itself (define|undef)s"):
            compiled(source, first)


def test_a_walk_that_follows_the_file_asks_what_a_name_is_at_that_line_and_nothing_past_the_last_line_taken():
    asked = []

    def condition(expression, number):
        asked.append((expression, number))
        return True

    lines = "#define EQ\n#ifdef EQ\nint a;\n#endif\nint b;\n#if NEVER_ASKED\n#endif".splitlines()
    found = walk(lines, 0, len(lines) - 1, condition, "a.h", follows_file=True)
    assert [next(found) for _ in range(3)] == [(1, "#define EQ"), (3, "int a;"), (5, "int b;")]
    assert asked == [("defined(EQ)", 2)]


def test_code_only_blanks_comments_texts_and_characters_and_moves_nothing():
    source = "a(\"b // c\"); // d\n/* e\n f */ g('\"'); h"
    blanked = code_only(source)
    assert blanked.split() == ["a(", ");", "g(", ");", "h"] and len(blanked) == len(source) and blanked.index("h") == source.index("h")
    assert blanked.count("\n") == source.count("\n")


def test_a_name_set_after_the_condition_that_asks_for_it_is_no_problem():
    assert compiled("#ifndef GUARD\n#define GUARD\n#endif\n#ifdef PSP\nint a;\n#endif\nint b;\n#define PSP")[-2] == "int b;"
    # nor is one in a comment above the lines that are read
    assert compiled("/*\n#define PSP\n*/\n#ifdef PSP\nint a;\n#endif\nint b;", 3) == ["int b;"]


@pytest.mark.parametrize("source, line, word", [
    ("/*\n#if 0\n*/\nint a;\n/*\n#endif\n*/", 2, "if"),  # what is between them is compiled
    ("#ifdef PSP\n/* was:\n#else\n*/\nint a;\n#endif", 3, "else"),
    ("#ifdef PSP\nint a;\n/* the end */ #endif\nint b;\n#endif", 3, "endif"),  # a directive, to C
    ("/*\n#define SIZE 2\n*/\n#define SIZE 1", 2, "define"),
    ("#ifdef PSP\nint a;\n/* the\nend */ #endif\nint b;\n#endif", 4, "endif"),
])
def test_a_directive_a_block_comment_hides_or_holds_is_a_scanner_problem(source, line, word):
    with pytest.raises(ScanError, match=rf"^a\.h:{line}: #{word} in a block comment, or after one"):
        compiled(source)


@pytest.mark.parametrize("word", ["elifdef PSP", "elifndef PSP"])
def test_a_directive_of_c23_is_a_scanner_problem(word):  # else its branch would pass as part of the one before
    with pytest.raises(ScanError, match=rf"^a\.h:3: #{word.split()[0]}, which this reader doesn't follow$"):
        compiled(f"#ifdef GEKKO\nint a;\n#{word}\nint b;\n#endif")


def test_a_comment_that_never_closes_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"^a\.h:2: a block comment that never closes$"):
        compiled("int a;\n/* b\nint c;")


@pytest.mark.parametrize("line", ['char *all = "/*";', "// every /* of them", "char c = '\"'; char *all = \"/*\";", "int a; /* one line */", 'auto r = R"(" /*)";'])
def test_what_only_looks_like_an_open_comment_hides_nothing(line):
    assert compiled(f"{line}\n#ifdef PSP\nint a;  /* the\nhandheld */\n#endif") == [line]
