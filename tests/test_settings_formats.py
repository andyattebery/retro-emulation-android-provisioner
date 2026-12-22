import pytest

from reap.appdata import _LINE_FORMATS, FORMATS
from reap.settings.formats import FORMATS_HANDLED, FormatError, parse

CFG = b'# comment\ninput_enable_hotkey_btn = "109"\nsavefile_directory = "default"\nvideo_driver = "gl"\n'


def test_retroarch_cfg_reads_quoted_values_and_rewrites_only_the_key():
    doc = parse("retroarch_cfg", CFG)
    assert doc.get(("savefile_directory",)) == "default" and doc.get(("missing",)) is None
    doc.set(("savefile_directory",), "/storage/emulated/0/Save Files")
    assert doc.render() == CFG.replace(b'savefile_directory = "default"', b'savefile_directory = "/storage/emulated/0/Save Files"')


def test_retroarch_cfg_appends_a_missing_key_quoted():
    doc = parse("retroarch_cfg", CFG); doc.set(("input_player1_a_btn",), "96")
    assert doc.render() == CFG + b'input_player1_a_btn = "96"\n'


def test_a_repeated_key_reads_last_and_writes_every_occurrence():  # Review Focus 2
    doc = parse("retroarch_cfg", b'a = "1"\nb = "x"\na = "2"\n')
    assert doc.get(("a",)) == "2"; doc.set(("a",), "3")
    assert doc.render() == b'a = "3"\nb = "x"\na = "3"\n' and doc.keys() == [("a",), ("b",)]


def test_crlf_and_a_missing_final_newline_and_a_bad_byte_round_trip():  # Review Focus 1
    data = b'a = "1"\r\nb = "\xff"\r\nc = "3"'
    doc = parse("retroarch_cfg", data)
    assert doc.render() == data
    doc.set(("d",), "4")
    assert doc.render() == data + b'\r\nd = "4"\r\n'


INI = b"[General]\nFirstRun = False\n\n[ControlMapping]\nCross = 10-96\nSave State = 10-109:10-103\n"


def test_ini_keys_are_section_and_name_and_a_new_key_joins_its_section():
    doc = parse("ini", INI)
    assert doc.get(("ControlMapping", "Save State")) == "10-109:10-103" and doc.get(("General", "FirstRun")) == "False"
    doc.set(("General", "Language"), "en_US")
    assert doc.render() == b"[General]\nFirstRun = False\nLanguage = en_US\n\n[ControlMapping]\nCross = 10-96\nSave State = 10-109:10-103\n"


def test_ini_adds_a_missing_section_at_the_end():
    doc = parse("ini", INI); doc.set(("Graphics", "iShowStatusFlags"), "3")
    assert doc.render().endswith(b"Save State = 10-109:10-103\n\n[Graphics]\niShowStatusFlags = 3\n")


def test_ini_keeps_a_byte_order_mark_and_still_reads_the_first_section():
    # PPSSPP writes a UTF-8 BOM at the top of its INI files (tasks/2026-10-15-ppsspp-research.md)
    data = b"\xef\xbb\xbf[ControlMapping]\r\nPause = 1-111\r\n"
    doc = parse("ini", data)
    assert doc.get(("ControlMapping", "Pause")) == "1-111" and doc.keys() == [("ControlMapping", "Pause")]
    doc.set(("ControlMapping", "Pause"), "10-109"); doc.set(("ControlMapping", "Rewind"), "10-110")
    assert doc.render() == b"\xef\xbb\xbf[ControlMapping]\r\nPause = 10-109\r\nRewind = 10-110\r\n"


def test_an_indented_ini_comment_is_never_a_key():
    # the key pattern alone reads `  ; FirstRun = True` as the key ` ; FirstRun`
    assert parse("ini", b"[General]\n  ; FirstRun = True\n").keys() == []


ES = b'<?xml version="1.0"?>\n<bool name="InputSwapButtons" value="false" />\n<string name="MediaDirectory" value="" />\n'


def test_es_settings_xml_rewrites_the_value_attribute_and_escapes():
    doc = parse("es_settings_xml", ES)
    assert doc.get(("InputSwapButtons",)) == "false"
    doc.set(("InputSwapButtons",), "true"); doc.set(("MediaDirectory",), 'a&b"c')
    assert doc.render() == ES.replace(b'value="false"', b'value="true"').replace(b'value=""', b'value="a&amp;b&quot;c"')


def test_es_settings_xml_reads_and_writes_the_five_entities():
    doc = parse("es_settings_xml", b'<!-- ES-DE -->\n<string name="A" value="&amp;&lt;&gt;&quot;&apos;&amp;lt;" />\n')
    assert doc.get(("A",)) == "&<>\"'&lt;"
    doc.set(("A",), "<'&>")
    assert doc.render() == b'<!-- ES-DE -->\n<string name="A" value="&lt;&apos;&amp;&gt;" />\n'


def test_es_settings_xml_appends_an_element_named_by_the_key_type_and_needs_it():
    doc = parse("es_settings_xml", ES); doc.set(("ScreensaverTimer",), "300000", key_type="int")
    assert doc.render().endswith(b'<int name="ScreensaverTimer" value="300000" />\n')
    with pytest.raises(FormatError, match="needs the key's type"):
        parse("es_settings_xml", ES).set(("Other",), "x")


GAMELIST = b'<?xml version="1.0"?>\n<alternativeEmulator>\n\t<label>Snes9x 2010</label>\n</alternativeEmulator>\n<gameList>\n\t<launchOnOtherScreen>false</launchOnOtherScreen>\n\t<game>\n\t\t<path>./a.sfc</path>\n\t\t<name>A &amp; B</name>\n\t</game>\n</gameList>\n'
LABEL = ("alternativeEmulator", "label")


def test_gamelist_reads_the_label_and_rewrites_it_in_place():
    doc = parse("es_gamelist_xml", GAMELIST)
    assert doc.get(LABEL) == "Snes9x 2010" and doc.keys() == [LABEL] and doc.render() == GAMELIST
    doc.set(LABEL, "bsnes")
    assert doc.render() == GAMELIST.replace(b"<label>Snes9x 2010</label>", b"<label>bsnes</label>")


def test_gamelist_reads_the_element_inside_gamelist_and_on_one_line():
    inside = b'<?xml version="1.0"?>\n<gameList>\n\t<alternativeEmulator><label>Beetle PSX &amp; HW</label></alternativeEmulator>\n</gameList>\n'
    doc = parse("es_gamelist_xml", inside)
    assert doc.get(LABEL) == "Beetle PSX & HW"
    doc.set(LABEL, "DuckStation (Standalone)")
    assert doc.render() == inside.replace(b"Beetle PSX &amp; HW", b"DuckStation (Standalone)")


def test_gamelist_adds_the_element_before_gamelist_with_the_files_ending():
    data = b'<?xml version="1.0"?>\r\n<gameList>\r\n</gameList>\r\n'
    doc = parse("es_gamelist_xml", data)
    assert doc.get(LABEL) is None and doc.keys() == []
    doc.set(LABEL, "Mesen-S")
    assert doc.render() == b'<?xml version="1.0"?>\r\n<alternativeEmulator>\r\n\t<label>Mesen-S</label>\r\n</alternativeEmulator>\r\n<gameList>\r\n</gameList>\r\n'


def test_gamelist_from_nothing_is_what_esde_writes():
    doc = parse("es_gamelist_xml", b"")
    assert doc.render() == b""
    doc.set(LABEL, "a <b>")
    assert doc.render() == b'<?xml version="1.0"?>\n<alternativeEmulator>\n\t<label>a &lt;b&gt;</label>\n</alternativeEmulator>\n<gameList />\n'


def test_gamelist_refuses_another_key_and_a_file_without_gamelist():
    with pytest.raises(FormatError, match="one key"):
        parse("es_gamelist_xml", GAMELIST).set(("name",), "x")
    with pytest.raises(FormatError, match="no <gameList>"):
        parse("es_gamelist_xml", b"<?xml version=\"1.0\"?>\n<other />\n").set(LABEL, "x")


def test_gamelist_reads_only_its_one_key():
    doc = parse("es_gamelist_xml", GAMELIST)
    assert doc.get(("name",)) is None and doc.get(("alternativeEmulator",)) is None


PAD_MAP = b"""\
[analog]
bind0 = 0-:btn_analog_left
bind1 = 18+:btn_trigger_right

[combo]
bind0 = 109,102:btn_jump_state:0

[digital]
bind0 = 96:btn_a
bind1 = 97:btn_b
bind2 = 109:btn_menu
bind3 = 99:btn_x
bind4 = 96:btn_a1

[emulator]
dead_zone = 10
mapping_name = Default
triggers = 17,18
version = 4

"""


def pad_map(**changes):
    """The pad's file after each action in `changes` is set, read back as Flycast would: {action: its inputs}."""
    doc = parse("flycast_mapping", PAD_MAP)
    for action, value in changes.items():
        doc.set((action,), value)
    back = parse("flycast_mapping", doc.render())
    assert back.render() == doc.render()
    return doc.render().decode(), {key[0]: back.get(key) for key in back.keys()}


def test_a_pads_file_is_read_by_action_and_kept_byte_for_byte():
    text, binds = pad_map()
    assert text.encode() == PAD_MAP and pad_map(btn_menu="109", btn_jump_state="109,102")[0] == text
    assert binds == {
        "btn_a": "96", "btn_b": "97", "btn_menu": "109", "btn_x": "99", "btn_a1": "96",  # btn_a1: the second player's A
        "btn_analog_left": "0-", "btn_trigger_right": "18+", "btn_jump_state": "109,102",
    }
    assert parse("flycast_mapping", PAD_MAP).get(("btn_escape",)) is None


def test_a_value_goes_to_the_section_of_its_form_and_no_number_is_missing():
    text, binds = pad_map(btn_menu="109,99", btn_fforward="22+", btn_x="100")
    assert "[digital]\nbind0 = 96:btn_a\nbind1 = 97:btn_b\nbind2 = 96:btn_a1\nbind3 = 100:btn_x\n\n[emulator]\n" in text
    assert "[combo]\nbind0 = 109,102:btn_jump_state:0\nbind1 = 109,99:btn_menu:1\n" in text  # 1: pressed in that order
    assert "bind1 = 18+:btn_trigger_right\nbind2 = 22+:btn_fforward\n" in text
    assert (binds["btn_menu"], binds["btn_fforward"], binds["btn_x"]) == ("109,99", "22+", "100")
    assert text.endswith("dead_zone = 10\nmapping_name = Default\ntriggers = 17,18\nversion = 4\n\n")


def test_a_written_bind_comes_last_in_its_section():  # of two binds on one input, Flycast keeps the later
    assert pad_map(btn_menu="99")[0].index("99:btn_x") < pad_map(btn_menu="99")[0].index("99:btn_menu")
    assert "bind3 = 97:btn_a\nbind4 = 96:btn_b\n" in pad_map(btn_a="97", btn_b="96")[0]


def test_a_combo_keeps_whether_its_order_counts():
    assert "bind0 = 109,103:btn_jump_state:0\n" in pad_map(btn_jump_state="109,103")[0]


def test_a_combo_of_more_than_two_is_unordered():  # a trigger's key and its axis come in no fixed order
    assert "bind1 = 109,105,22+:btn_fforward:0\n" in pad_map(btn_fforward="109,105,22+")[0]
    doc = parse("flycast_mapping", PAD_MAP)
    doc.set(("btn_menu",), "104,23+,99")
    doc.set(("btn_menu",), "109,99")  # and one of two is ordered again
    assert b"bind1 = 109,99:btn_menu:1\n" in doc.render()


def test_a_section_with_no_change_keeps_its_lines_as_they_are():  # Flycast sorts them as text: bind10 before bind2
    swapped = PAD_MAP.replace(b"bind0 = 0-:btn_analog_left\nbind1 = 18+:btn_trigger_right", b"bind1 = 18+:btn_trigger_right\nbind0 = 0-:btn_analog_left")
    doc = parse("flycast_mapping", swapped)
    doc.set(("btn_a",), "97")
    assert doc.render().startswith(swapped[: swapped.index(b"[digital]")])


def test_an_action_is_unbound_by_taking_its_binds_out():
    text, binds = pad_map(btn_menu="", btn_jump_state="", btn_escape="")
    assert "btn_menu" not in binds and "btn_jump_state" not in binds and "btn_escape" not in text
    assert "bind2 = 99:btn_x\nbind3 = 96:btn_a1\n" in text and "[combo]\n\n" in text


def test_a_section_the_pads_file_lacks_is_added():
    doc = parse("flycast_mapping", b"[emulator]\nversion = 4\n")
    doc.set(("btn_menu",), "109,99")
    assert doc.render() == b"[emulator]\nversion = 4\n\n[combo]\nbind0 = 109,99:btn_menu:1\n"


def test_an_action_bound_twice_reads_as_both_and_is_written_once():
    twice = PAD_MAP.replace(b"bind1 = 18+:btn_trigger_right", b"bind1 = 18+:btn_menu")
    doc = parse("flycast_mapping", twice)
    assert doc.get(("btn_menu",)) == "109 and 18+"
    doc.set(("btn_menu",), "109")
    assert doc.get(("btn_menu",)) == "109" and b"18+" not in doc.render()


@pytest.mark.parametrize(
    ("old", "new", "why"),
    [
        (b"version = 4", b"version = 3", "the file is version 3; reap follows version 4"),
        (b"version = 4", b"", "the file is version unknown; reap follows version 4"),
        (b"bind1 = 97:btn_b\n", b"", r"the numbers in \[digital\] have a gap, and Flycast reads no further"),
        (b"bind1 = 97:btn_b", b"bind0 = 97:btn_b", "can't follow line 10: bind0 = 97:btn_b"),
        (b"bind1 = 97:btn_b", b"bind1 = A:btn_b", "can't follow line 10: bind1 = A:btn_b"),
        (b"bind1 = 97:btn_b", b"other = 97:btn_b", "can't follow line 10: other = 97:btn_b"),
        (b"bind1 = 97:btn_b", b"bind1 =", "can't follow line 10: bind1 ="),
        # what Flycast itself reads another way, or not at all
        (b"bind1 = 97:btn_b", b"bind01 = 97:btn_b", "can't follow line 10: bind01 = 97:btn_b"),
        (b"bind1 = 97:btn_b", b"\x0bbind1 = 97:btn_b", "can't follow line 10: \x0bbind1 = 97:btn_b"),
        (b"bind1 = 97:btn_b", b"bind1 = 97:btn_b:1", "can't follow line 10: bind1 = 97:btn_b:1"),
        (b"bind1 = 97:btn_b", b"bind1 = 109,99:btn_menu", "can't follow line 10: bind1 = 109,99:btn_menu"),
        (b"bind1 = 97:btn_b", b"bind1 = 18+:btn_b", r"can't follow line 10: bind1 = 18\+:btn_b"),
        (b"bind1 = 18+:btn_trigger_right", b"bind1 = 109:btn_menu", "can't follow line 3: bind1 = 109:btn_menu"),
        (b"bind0 = 109,102:btn_jump_state:0", b"bind0 = 109:btn_jump_state:0", "can't follow line 6: bind0 = 109:btn_jump_state:0"),
        (b"bind0 = 109,102:btn_jump_state:0", b"bind0 = 109,109:btn_jump_state:0", "can't follow line 6: bind0 = 109,109:btn_jump_state:0"),
        (b"[combo]", b"[combo] ; mine", r"can't follow line 5: \[combo\] ; mine"),
        (b"\n", b"\r\n", "the file has carriage returns, and Flycast takes them for part of a name"),
        (b"[analog]", b"\xef\xbb\xbf[analog]", "the file starts with a byte order mark, and Flycast loses the section after it"),
    ],
)
def test_a_pads_file_reap_cant_follow_is_refused(old, new, why):
    with pytest.raises(FormatError, match=f"^flycast_mapping: {why}$"):
        parse("flycast_mapping", PAD_MAP.replace(old, new))


def test_only_inputs_are_written_to_a_pads_file():
    for value in ("Button A", "109,", "109:btn_menu", "+"):
        with pytest.raises(FormatError, match="isn't an input, or inputs joined by commas$"):
            parse("flycast_mapping", PAD_MAP).set(("btn_a",), value)


def test_only_cr_and_lf_end_a_line():
    # str.splitlines would also end one at \v, \f, \x1c-\x1e, \x85 and the Unicode line and paragraph separators
    value = "a\x0b\x0c\x1c\x1d\x1e\x85\N{LINE SEPARATOR}\N{PARAGRAPH SEPARATOR}b"
    doc = parse("retroarch_cfg", CFG); doc.set(("x",), value)
    assert doc.render() == CFG + f'x = "{value}"\n'.encode() and parse("retroarch_cfg", doc.render()).get(("x",)) == value
    doc = parse("es_settings_xml", ES); doc.set(("MediaDirectory",), value)
    assert parse("es_settings_xml", doc.render()).get(("MediaDirectory",)) == value


def test_set_refuses_a_value_with_a_line_break():
    for format, data, key in (("retroarch_cfg", CFG, ("video_driver",)), ("ini", INI, ("General", "FirstRun")), ("es_settings_xml", ES, ("MediaDirectory",)), ("es_gamelist_xml", GAMELIST, LABEL), ("flycast_mapping", PAD_MAP, ("btn_a",))):
        for value in ("a\nb", "a\rb"):
            with pytest.raises(FormatError, match=f"^{format}: .* can't hold a line break"):
                parse(format, data).set(key, value)


def test_every_handled_format_refuses_a_raw_line_break():
    # reap.appdata (layer 1) can't import this module (layer 5), so its _LINE_FORMATS repeats FORMATS_HANDLED
    assert set(FORMATS_HANDLED) <= set(_LINE_FORMATS)


def test_a_line_a_handler_cannot_follow_names_the_line():
    with pytest.raises(FormatError, match=r"es_settings_xml.* line 2: <root>"):
        parse("es_settings_xml", b'<?xml version="1.0"?>\n<root>\n')
    with pytest.raises(FormatError, match="xml: no handler"):
        parse("xml", b"")


def test_a_line_that_is_not_utf8_is_named_with_its_bytes_escaped():
    with pytest.raises(FormatError) as info:
        parse("es_settings_xml", b"<root \xff>\n")
    assert str(info.value).endswith(r"line 1: <root \xff>")
    str(info.value).encode("utf-8")  # printable: no lone surrogate from the bad byte


@pytest.mark.parametrize("format", sorted(set(FORMATS) - set(FORMATS_HANDLED)))
def test_every_other_format_has_no_handler(format):
    assert set(FORMATS_HANDLED) <= set(FORMATS)
    with pytest.raises(FormatError, match=f"^{format}: no handler"):
        parse(format, b"")
