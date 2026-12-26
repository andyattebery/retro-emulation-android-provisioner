import re

import pytest

from reap.appdata import Native
from reap.errors import ScanError
from reap.scan.apps.native import Frame, PerGame, Read, Reading, Stated, read_natives
from reap.scan.tree import DictTree

SOURCE = """// #define WIDTH 999
#define WIDTH 160 // pixels
#define HEIGHT 102
#define ASPECT (20.0 / 19.0)
   info->geometry.aspect_ratio = (float)WIDTH / (float)HEIGHT;
"""
WIDTH, HEIGHT = Read("l.c", r"^#define WIDTH (\d+)$"), Read("l.c", r"^#define HEIGHT (\d+)$")
SHAPE = Stated(160 / 102, (("l.c", r"aspect_ratio = \(float\)WIDTH / \(float\)HEIGHT;"), ("l.c", r"^#define WIDTH 160$")))


def read(frame, source=SOURCE):
    return read_natives(DictTree({"l.c": source}), {"lynx": frame})["lynx"]


def test_numbers_are_read_from_their_lines_and_a_stated_one_from_the_spec():
    assert read(Frame(WIDTH, HEIGHT, SHAPE)) == Reading(Native((160, 102), 1.569), "l.c:2, l.c:3, l.c:5")


def test_an_aspect_may_be_a_ratio():
    ratio = Read("l.c", r"^#define ASPECT \(([\d.]+) / ([\d.]+)\)$")
    assert read(Frame(WIDTH, HEIGHT, ratio)).native.aspect == 1.053
    with pytest.raises(ScanError, match=r"l\.c: lynx aspect divides by 0"):
        read(Frame(WIDTH, HEIGHT, ratio), SOURCE.replace("19.0", "0.0"))


def test_a_number_that_moved_reads_differently():
    assert read(Frame(WIDTH, HEIGHT, Stated(1.5, (("l.c", "ASPECT"),))), SOURCE.replace("160", "320")).native.size == (320, 102)


def test_a_pattern_that_matches_nothing_is_a_scanner_problem_naming_the_file_and_the_number():
    with pytest.raises(ScanError, match=re.escape(r"l.c: '^#define WIDTH (\d+)$', which gives lynx width, matches nothing")):  # the pattern as it is written
        read(Frame(WIDTH, HEIGHT, SHAPE), SOURCE.replace("#define WIDTH", "#define W"))
    with pytest.raises(ScanError, match=r"l\.c isn't in the source"):
        read_natives(DictTree({}), {"lynx": Frame(WIDTH, HEIGHT, SHAPE)})


def test_a_pattern_that_gives_two_numbers_is_a_scanner_problem():  # which one the build takes isn't the reader's to guess
    with pytest.raises(ScanError, match=re.escape(r"l.c: '^#define WIDTH (\d+)$', which gives lynx width, matches 2 different numbers")):
        read(Frame(WIDTH, HEIGHT, SHAPE), SOURCE + "#define WIDTH 320\n")
    assert read(Frame(WIDTH, HEIGHT, Stated(1.5, (("l.c", "ASPECT"),))), SOURCE + "#define WIDTH 160\n").native.size == (160, 102)


def test_a_pattern_that_gives_no_number_is_a_scanner_problem():
    named = Read("l.c", r"^#define WIDTH (\w+)$")
    with pytest.raises(ScanError, match=re.escape(r"l.c: '^#define WIDTH (\w+)$', which gives lynx width, matches '0xA0', not a number")):
        read(Frame(named, HEIGHT, SHAPE), SOURCE.replace("160", "0xA0"))


@pytest.mark.parametrize("gone", ["(float)WIDTH / (float)HEIGHT", "#define WIDTH 160"])
def test_a_stated_value_needs_every_line_it_rests_on(gone):
    fixed = Frame(Stated(160, (("l.c", "^#define HEIGHT"),)), HEIGHT, SHAPE)
    with pytest.raises(ScanError, match=r"l\.c: .*, which lynx aspect rests on, matches nothing: read how the source works it out now, and fix its Frame"):
        read(fixed, SOURCE.replace(gone, "gone"))


def test_a_number_that_is_read_may_rest_on_lines_too():  # the ones that carry it to the frame
    carried = Read("l.c", r"^#define WIDTH (\d+)$", (("m.c", r"^draw\(WIDTH\);$"),))
    tree = {"l.c": SOURCE, "m.c": "draw(WIDTH);\n"}
    assert read_natives(DictTree(tree), {"lynx": Frame(carried, HEIGHT, SHAPE)})["lynx"] == Reading(Native((160, 102), 1.569), "l.c:2, l.c:3, l.c:5")
    with pytest.raises(ScanError, match=r"m\.c: .*, which lynx width rests on, matches nothing"):
        read_natives(DictTree(tree | {"m.c": "draw(WIDTH * 2);\n"}), {"lynx": Frame(carried, HEIGHT, SHAPE)})


def test_a_line_that_matches_twice_is_a_scanner_problem():  # the one that counts could change and the other still match
    with pytest.raises(ScanError, match=re.escape(
        r"l.c: 'aspect_ratio = \(float\)WIDTH / \(float\)HEIGHT;', which lynx aspect rests on, matches 2 places: start it at the function or the branch that runs"
    )):
        read(Frame(WIDTH, HEIGHT, SHAPE), SOURCE + "aspect_ratio = (float)WIDTH / (float)HEIGHT;\n")


def test_a_line_in_a_comment_doesnt_count():
    with pytest.raises(ScanError, match=re.escape(r"l.c: 'aspect_ratio = \(float\)WIDTH / \(float\)HEIGHT;', which lynx aspect rests on, matches nothing")):
        read(Frame(WIDTH, HEIGHT, SHAPE), SOURCE.replace("   info->", "// info->"))


def test_a_per_game_system_has_none_while_its_line_holds():
    per_game = PerGame((("l.c", r"^#define WIDTH 160$"),))
    assert read(per_game) == Reading(None, "l.c:2")
    with pytest.raises(ScanError, match="which lynx rests on, matches nothing"):
        read(per_game, SOURCE.replace("160", "320"))


def test_a_frames_options_go_with_what_was_read():
    assert read(Frame(WIDTH, HEIGHT, SHAPE, at={"a_turn": "off"})).at == {"a_turn": "off"} and read(Frame(WIDTH, HEIGHT, SHAPE)).at == {}
    assert read(PerGame((("l.c", r"^#define WIDTH 160$"),), at={"a_size": "own"})) == Reading(None, "l.c:2", {"a_size": "own"})


def test_a_stated_value_or_a_per_game_system_with_no_line_is_a_scanner_problem():  # nothing would check it
    with pytest.raises(ScanError, match="lynx width names no line it rests on"):
        read(Frame(Stated(160, ()), HEIGHT, SHAPE))
    with pytest.raises(ScanError, match="lynx names no line it rests on"):
        read(PerGame(()))


def test_a_size_that_isnt_whole_is_a_scanner_problem():
    with pytest.raises(ScanError, match="lynx: size is a width and a height, two whole numbers above 0"):
        read(Frame(Stated(160.5, (("l.c", "^#define WIDTH"),)), HEIGHT, SHAPE))


def test_the_files_are_fetched_in_one_go_and_nothing_for_no_frames():
    asked = []
    tree = DictTree({"l.c": SOURCE, "m.c": "ASPECT\n", "n.c": "draw(WIDTH);\n", "o.c": "draw(game->width);\n"})
    tree.fetch = asked.append
    drawn = Read("l.c", WIDTH.pattern, (("n.c", r"^draw\(WIDTH\);$"),))
    read_natives(tree, {"a": Frame(drawn, HEIGHT, Stated(1.5, (("m.c", "ASPECT"),))), "b": PerGame((("o.c", "^draw"),))})
    assert asked == [["l.c", "m.c", "n.c", "o.c"]]
    assert read_natives(tree, {}) == {} and len(asked) == 1


def test_a_space_or_a_carriage_return_at_a_lines_end_doesnt_hide_it():  # Beetle NeoPop's #define has one
    assert read(Frame(WIDTH, HEIGHT, SHAPE), SOURCE.replace("102\n", "102 \n").replace("\n", "\r\n")).native == Native((160, 102), 1.569)


def test_the_line_named_is_the_texts_own_not_a_blank_one_above():  # where a pattern's ^\s* can start
    pinned = PerGame((("l.c", r"^\s*info->geometry"),))
    assert read(pinned, SOURCE.replace("   info->", "\n// why\n   info->")).where == "l.c:7"


def test_two_numbers_on_one_line_name_it_once():
    both = Frame(Read("l.c", r"^draw\((\d+), \d+\);$"), Read("l.c", r"^draw\(\d+, (\d+)\);$"), SHAPE)
    assert read(both, SOURCE + "draw(160, 102);\n").where == "l.c:6, l.c:5"


def test_a_number_below_its_patterns_first_line_is_named_at_its_own():  # an option's default is far under the option's key
    below = Read("l.c", r"^#define HEIGHT 102\s*#define ASPECT \(([\d.]+) / ([\d.]+)\)$")
    assert read(Frame(WIDTH, HEIGHT, below)).where == "l.c:2, l.c:3, l.c:4"
