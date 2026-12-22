import pytest

from reap.errors import ScanError
from reap.scan.apps.cpp import enum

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
