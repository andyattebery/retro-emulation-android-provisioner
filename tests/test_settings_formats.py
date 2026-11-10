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


def test_only_cr_and_lf_end_a_line():
    # str.splitlines would also end one at \v, \f, \x1c-\x1e, \x85 and the Unicode line and paragraph separators
    value = "a\x0b\x0c\x1c\x1d\x1e\x85\N{LINE SEPARATOR}\N{PARAGRAPH SEPARATOR}b"
    doc = parse("retroarch_cfg", CFG); doc.set(("x",), value)
    assert doc.render() == CFG + f'x = "{value}"\n'.encode() and parse("retroarch_cfg", doc.render()).get(("x",)) == value
    doc = parse("es_settings_xml", ES); doc.set(("MediaDirectory",), value)
    assert parse("es_settings_xml", doc.render()).get(("MediaDirectory",)) == value


def test_set_refuses_a_value_with_a_line_break():
    for format, data, key in (("retroarch_cfg", CFG, ("video_driver",)), ("ini", INI, ("General", "FirstRun")), ("es_settings_xml", ES, ("MediaDirectory",)), ("es_gamelist_xml", GAMELIST, LABEL)):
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
