"""The Kotlin readers a Compose settings screen is read with (reap.scan.apps.kotlin)."""

import pytest

from reap.errors import ScanError
from reap.scan.apps import kotlin

FILE = "Screen.kt"


def test_comments_are_blanked_and_everything_else_stays_where_it_was():
    text = 'val a = "// kept" // gone, "this too"\n/* gone /* and nested */\n   gone */ val b = \'"\' // gone\nval c = "${if (x) "/*" else "b"}"\n'
    code = kotlin.code(text, FILE)
    assert [line.rstrip() for line in code.split("\n")] == ['val a = "// kept"', "", "           val b = '\"'", 'val c = "${if (x) "/*" else "b"}"', ""]
    assert len(code) == len(text)


def test_a_bracket_or_a_comma_inside_a_text_never_counts():
    text = 'f("a)", \')\', "${g(")", 1)}, b", h { it[0], 1 }, """raw " ) """) + 1'
    assert text[kotlin.close(text, 1, FILE) :] == " + 1"
    assert kotlin.around(text, text.index("it["), FILE, 0) == [1, text.index("{ it")]
    assert kotlin.split(text[2:-5], FILE) == ['"a)"', "')'", '"${g(")", 1)}, b"', "h { it[0], 1 }", '"""raw " ) """']


def test_a_call_gives_its_arguments_by_name_or_place_and_the_braces_after_it():
    text = """fun ToggleRow(label: String) {
}
com.app.ui.ToggleRow(
    str("a.label"), on,
    field = "a",
    onChange = { b = it == 1; ToggleRow("inner") },
) {
    apply(it)
}
MyToggleRow(1)
"""
    outer, inner = kotlin.calls(text, "ToggleRow", FILE)
    assert (outer.name, outer.positional, set(outer.named)) == ("ToggleRow", ('str("a.label")', "on", "", ""), {"field", "onChange"})
    assert (outer.argument("label", 0), outer.argument("field", 2), outer.argument("options", 2)) == ('str("a.label")', '"a"', "")
    assert text[slice(*outer.block)] == "{\n    apply(it)\n}" and outer.end == outer.block[1]
    assert inner.positional == ('"inner"',) and inner.block is None and outer.start < inner.start < outer.end
    (alone,) = kotlin.calls("class Tab {\n  fun tab(): Tab { Tab { row(1) } }\n}", "Tab", FILE)  # braces alone, and not a type's
    assert (alone.positional, alone.named, alone.block) == ((), {}, (35, 45))
    assert [call.name for call in kotlin.calls("a ?: Card { }\nCard<Map<Mode, List<(Int) -> Unit>>>(1)\nCardRow<Mode> { }", "Card(Row)?", FILE)] == ["Card", "Card", "CardRow"]
    assert len(kotlin.calls('f("Low<High")\nCard(1)\nf("a->(b)")', "Low|Card", FILE)) == 1  # a < that opens no types hides nothing
    (mixed,) = kotlin.calls("Row(label = a, options, 2)", "Row", FILE)
    assert mixed.argument("options", 1) == "options"


def test_a_function_and_a_value_are_found_by_name():
    text = kotlin.code('private fun <T> Box.Tab(a: () -> Unit) {\n    val ids = listOf("a", // the first\n        "b")\n}\nfun short(x: Int) = x\nval SCALES = (1..4).toList()\nval two = 1\nval two = 2\nval last = 3', FILE)
    ((name, (start, end)),) = kotlin.functions(text, FILE).items()
    assert name == "Tab" and text[start] + text[end - 1] == "{}" and "val ids" in text[start:end] and "short" not in text[start:end]
    assert kotlin.items(kotlin.declared(text, "ids", FILE), FILE) == ['"a"', '"b"']
    assert kotlin.declared(text, "SCALES", FILE) == "(1..4).toList()"
    assert [kotlin.declared(text, name, FILE) for name in ("last", "two", "three")] == ["3", "", ""]  # one of each, or none
    assert kotlin.declared("val ids =\n    '(' + a(1)\n    .plus(2)\n    ?.plus(3)\n    ?: b\nval last = 3", "ids", FILE) == "'(' + a(1)\n    .plus(2)\n    ?.plus(3)\n    ?: b"
    assert kotlin.declared("val ids = listOf(1)\nvar ids by remember { a }", "ids", FILE) == ""
    twice = "@Composable fun a(x: Int): Int = x\nfun <\n    T,\n> c(x: T) {}\nobject O {\n    fun d() {}\n}\n"
    assert kotlin.functions(f"fun a() {{}}\nfun b() {{}}\nfun c() {{}}\nfun d() {{}}\n{twice}", FILE).keys() == {"b"}


def test_a_list_and_a_text_are_read_only_where_they_are_spelled_out():
    assert [kotlin.items(expression, FILE) for expression in ("listOf(1, 2,)", 'listOf("a") + more', "listOf(1).plus(2)", "names", "")] == [["1", "2"], None, None, None, None]
    assert [kotlin.string(expression) for expression in ('"4:3"', '"${x}x"', '"a\\n"', '"a" + b', "a", "")] == ["4:3", None, None, None, None, None]


@pytest.mark.parametrize("text, what", [("\nf(b", r"a \( that never closes"), ('\n"b\n"', "a text that never closes"), ('\n"""b"', "a text that never closes"), ("\n/* /* b */", "a comment that never closes")])
def test_what_never_closes_is_a_scanner_problem(text, what):
    with pytest.raises(ScanError, match=rf"^Screen\.kt:2: {what}$"):
        kotlin.close(kotlin.code(text, FILE), 2, FILE)
