import pytest

from reap.errors import ScanError
from reap.scan.apps.cpp import enum, if_holds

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
