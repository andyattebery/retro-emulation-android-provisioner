import pytest

from reap.errors import ScanError
from reap.scan.apps.dart import Source

FILE = "lib/a.dart"


def source(text):
    return Source(text, FILE)


def test_layout_comments_and_the_formatters_commas_dont_count():
    spread = source("f(\n  'a', // one\n  /* two /* nested */ */ b: [1, 2,],\n);")
    assert spread.tokens == source("f('a', b: [1, 2]);").tokens
    assert spread.find("f('a', b:") == [0]
    assert spread.at(2) == f"{FILE}:2" and spread.at(4) == f"{FILE}:3"


def test_a_text_is_one_token_with_the_code_in_it():
    text = "'a ${b('}', \"${c}\")} \\' d'"
    assert source(f"x = {text};").tokens == ["x", "=", text, ";"]
    assert source(r"r'^\w+$' + '''one 'two'" "\nthree''' + \"don't // stop\"").tokens == [r"r'^\w+$'", "+", "'''one 'two'\nthree'''", "+", "\"don't // stop\""]
    assert source("é = 1;").tokens == ["é", "=", "1", ";"]
    assert source("for (var x in xs) {}").tokens[:4] == ["for", "(", "var", "x"]  # an r that starts no raw text


def test_a_getters_body_is_found_wherever_it_is():
    made = source("class A { int get a => 1; int get b { return 2; } } class B { int get a => 3; } var get = x.get;")
    assert [(name, made.text(start, end)) for name, start, end in made.getters()] == [("a", "1"), ("b", "return 2 ;"), ("a", "3")]


def test_what_is_around_an_element_is_named_from_the_inside_out():
    made = source("class A { Widget f() { a(); return B(c: [D(e: (_) { return G(h: 1, i: W()); })]); } Widget g() => J(k: V()); }")
    assert made.around(made.one("W(", "how")) == ["G", "D", "B"] and made.around(made.one("V(", "how")) == ["J"]


def test_an_element_of_an_arrow_function_is_always_shown():
    made = source("class A { int get b => 1; Widget f(x) => Column(children: [W()]); Widget get g => V(); }")
    assert made.condition(made.one("W(", "how")) is None and made.condition(made.one("V(", "how")) is None
    top = source("Widget a = B(), b = W();")
    assert top.condition(top.one("W(", "how")) is not None


def test_what_never_closes_or_closes_nothing_is_a_scanner_problem():
    for text, problem in (("\n'a", "a text that never closes"), ("\n/* a", "a comment that never closes"), ("\n'${a'", "never closes"),
                          ("\nf(a", r"a \( that never closes"), ("\nf(a]", "a ] that closes nothing")):
        with pytest.raises(ScanError, match=f"{FILE}:2: .*{problem}"):
            source(text)


def test_a_body_is_found_by_its_name_however_it_is_declared():
    made = source(
        "class A {\n  int get a => 1 + f(2);\n  set a(int v) { b(v); }\n  T? b<T>(T v) async { return v; }\n"
        "  static C c() => C(x: () { return 1; });\n  void d() { a; b(1); c(); }\n}"
    )
    bodies = {name: made.text(*made.body(name, "x")) for name in "abcd"}
    assert bodies == {"a": "1 + f ( 2 )", "b": "return v ;", "c": "C ( x : ( ) { return 1 ; } )", "d": "a ; b ( 1 ) ; c ( ) ;"}
    for name in ("e", "v"):
        with pytest.raises(ScanError, match=f"{FILE}: how: {name} is declared 0 times, not once"):
            made.body(name, "how")
    with pytest.raises(ScanError, match="f is declared 2 times"):
        source("int f() => 1; int f(int a) => 2;").body("f", "how")


def test_a_body_compared_whole_says_where_it_differs():
    made = source("void f() {\n  a();\n  b(1);\n}")
    assert made.same("f", "a(); b(1,);", "how") == made.body("f", "how")
    for code, problem in (("a(); c(1);", r":3: how: f has changed: `b \( 1 \) ;` where it had `c \( 1 \) ;`"),
                          ("a();", r":3: how: f has changed: it goes on with `b"), ("a(); b(1); c();", r":4: how: f has changed: `its end` where it had `c")):
        with pytest.raises(ScanError, match=problem):
            made.same("f", code, "how")


def test_arguments_are_read_by_name_and_place():
    made = source("f('a', b: g(1, 2), c: () { h(3, 4); }, [5, 6]);")
    assert [(each.name, made.text(each.start, each.end)) for each in made.arguments(1)] == [
        (None, "'a'"), ("b", "g ( 1 , 2 )"), ("c", "( ) { h ( 3 , 4 ) ; }"), (None, "[ 5 , 6 ]")]
    assert made.argument(1, "b", "how").name == "b"
    with pytest.raises(ScanError, match=f"{FILE}:1: how: no d"):
        made.argument(1, "d", "how")


def test_a_plain_text_and_a_constant_are_read_and_nothing_else():
    made = source("const String a = 'x'; static const b = \"y\"; final c = 'z'; const d = 'p' 'q'; const e = '$a';")
    assert [made.constant(name) for name in "abcdef"] == ["x", "y", None, None, None, None]


@pytest.mark.parametrize("shown, always", [
    ("return Column(children: [A(), W()]);", True),
    ("if (a) { b(); } return Column(children: [W()]);", True),
    ("return Column(children: [if (a) B(), C(child: D(W()))]);", True),
    ("return Column(children: [A(), if (a) W()]);", False),
    ("return Column(children: [if (a) B() else C(child: W())]);", False),
    ("return Column(children: [for (final a in b) W()]);", False),
    ("return Column(child: a ? W() : B());", False),
    ("return Column(child: a ? B() : W());", False),
    ("if (a) return W(); return B();", False),
    ("if (a) { return Column(children: [W()]); } return B();", False),
    ("if (a) { return B(); } return Column(children: [W()]);", False),
    ("return switch (a) { 1 => W(), _ => B() };", False),
    ("return Column(children: [switch (a) { Ready() => W(), _ => B() }]);", False),
    ("return b ?? W();", False),
    ("return Column(children: [W()].where((w) => a).toList());", False),
    ("return Column(children: [W()..hide()]);", False),
    ("Widget w() => W(); return Column(children: [if (a) w()]);", False),
    ("final w = W(); return Column(children: [if (a) w]);", False),
    ("return Builder(builder: (c) => Column(children: [W()]));", True),
    ("return Builder(builder: (c) { if (a) { return B(); } return W(); });", False),
    ("return Builder(builder: (c) async { final b = 1; return W(); });", True),
])
def test_whether_an_element_is_always_shown(shown, always):
    made = source(f"Widget f() {{ {shown} }}")
    found = made.condition(made.one("W(", "how"))
    assert (found is None) == always
