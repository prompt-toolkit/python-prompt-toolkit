from __future__ import annotations

import re

import pytest

from prompt_toolkit.completion import CompleteEvent, Completer, Completion
from prompt_toolkit.contrib.regular_languages import compile
from prompt_toolkit.contrib.regular_languages.compiler import (
    Match,
    Variables,
    _compile_from_parse_tree,
    _CompiledGrammar,
)
from prompt_toolkit.contrib.regular_languages.completion import GrammarCompleter
from prompt_toolkit.contrib.regular_languages.regex_parser import (
    Lookahead,
    NodeSequence,
    Regex,
    Repeat,
    Variable,
    parse_regex,
    tokenize_regex,
)
from prompt_toolkit.document import Document


def test_simple_match():
    g = compile("hello|world")

    m = g.match("hello")
    assert isinstance(m, Match)

    m = g.match("world")
    assert isinstance(m, Match)

    m = g.match("somethingelse")
    assert m is None


def test_variable_varname():
    """
    Test `Variable` with varname.
    """
    g = compile("((?P<varname>hello|world)|test)")

    m = g.match("hello")
    variables = m.variables()
    assert isinstance(variables, Variables)
    assert variables.get("varname") == "hello"
    assert variables["varname"] == "hello"

    m = g.match("world")
    variables = m.variables()
    assert isinstance(variables, Variables)
    assert variables.get("varname") == "world"
    assert variables["varname"] == "world"

    m = g.match("test")
    variables = m.variables()
    assert isinstance(variables, Variables)
    assert variables.get("varname") is None
    assert variables["varname"] is None


def test_prefix():
    """
    Test `match_prefix`.
    """
    g = compile(r"(hello\ world|something\ else)")

    m = g.match_prefix("hello world")
    assert isinstance(m, Match)

    m = g.match_prefix("he")
    assert isinstance(m, Match)

    m = g.match_prefix("")
    assert isinstance(m, Match)

    m = g.match_prefix("som")
    assert isinstance(m, Match)

    m = g.match_prefix("hello wor")
    assert isinstance(m, Match)

    m = g.match_prefix("no-match")
    assert m.trailing_input().start == 0
    assert m.trailing_input().stop == len("no-match")

    m = g.match_prefix("hellotest")
    assert m.trailing_input().start == len("hello")
    assert m.trailing_input().stop == len("hellotest")


def test_completer():
    class completer1(Completer):
        def get_completions(self, document, complete_event):
            yield Completion(f"before-{document.text}-after", -len(document.text))
            yield Completion(f"before-{document.text}-after-B", -len(document.text))

    class completer2(Completer):
        def get_completions(self, document, complete_event):
            yield Completion(f"before2-{document.text}-after2", -len(document.text))
            yield Completion(f"before2-{document.text}-after2-B", -len(document.text))

    # Create grammar.  "var1" + "whitespace" + "var2"
    g = compile(r"(?P<var1>[a-z]*) \s+ (?P<var2>[a-z]*)")

    # Test 'get_completions()'
    completer = GrammarCompleter(g, {"var1": completer1(), "var2": completer2()})
    completions = list(
        completer.get_completions(Document("abc def", len("abc def")), CompleteEvent())
    )

    assert len(completions) == 2
    assert completions[0].text == "before2-def-after2"
    assert completions[0].start_position == -3
    assert completions[1].text == "before2-def-after2-B"
    assert completions[1].start_position == -3


def test_non_capturing_group_and_leading_colon():
    g = compile("(?:foo|bar)")
    assert g.match("foo") is not None
    assert g.match("bar") is not None
    assert g.match("baz") is None
    prefix = g.match_prefix("fo")
    assert prefix is not None
    assert prefix.trailing_input() is None

    g_var = compile("(?:(?P<a>foo)|(?P<b>bar))")
    m = g_var.match("bar")
    assert m is not None
    assert m.variables().get("b") == "bar"
    assert m.variables().get("a") is None

    g_colon = compile("(:foo)")
    assert g_colon.match(":foo") is not None
    assert g_colon.match("foo") is None

    g_bare_colon = compile(":foo")
    assert g_bare_colon.match(":foo") is not None


def test_literal_p_equals_and_unsupported_extensions():
    g = compile("(HTTP=ok)")
    assert g.match("HTTP=ok") is not None
    assert g.match("HTTP=bad") is None

    g_alt = compile("(P=foo|P=bar)")
    assert g_alt.match("P=foo") is not None
    assert g_alt.match("P=bar") is not None
    assert g_alt.match("P=baz") is None

    assert tokenize_regex("(?i)foo")[0] == "(?i)"
    with pytest.raises(Exception, match="not supported"):
        compile("(?i)foo")

    assert tokenize_regex("(?im)foo")[0] == "(?im)"
    with pytest.raises(Exception, match="not supported"):
        compile("(?im)foo")

    assert tokenize_regex("(?P=ref)") == ["(?P=ref)"]
    with pytest.raises(Exception, match="not supported"):
        compile("(?P=ref)")

    assert tokenize_regex("(?#comment)a") == ["(?#comment)", "a"]
    with pytest.raises(Exception, match="not supported"):
        compile("(?#comment)a")

    assert tokenize_regex("(?<!a)b") == ["(?<!", "a", ")", "b"]
    with pytest.raises(Exception, match="not supported"):
        compile("(?<!a)b")

    assert tokenize_regex("(?(?=x)") == ["(", "?", "(?=", "x", ")"]


def test_non_greedy_optional_quantifier():
    assert tokenize_regex("a??b") == ["a", "??", "b"]
    assert tokenize_regex("a?? b") == ["a", "??", "b"]

    g_spaced = compile("a?? b")
    assert g_spaced.match("ab") is not None
    assert g_spaced.match("b") is not None
    assert g_spaced.match("aab") is None

    g_lazy = compile("(?P<a>a??)(?P<b>a*)")
    m = g_lazy.match("a")
    assert m is not None
    assert m.variables().get("a") == ""
    assert m.variables().get("b") == "a"

    g_greedy = compile("(?P<a>a?)(?P<b>a*)")
    m_greedy = g_greedy.match("a")
    assert m_greedy is not None
    assert m_greedy.variables().get("a") == "a"
    assert m_greedy.variables().get("b") == ""


def test_comment_at_eof():
    g = compile("hello # comment at eof")
    assert g.match("hello") is not None
    assert g.match("hellocommentateof") is None

    g_multi = compile("hello # line 1\nworld # line 2")
    assert g_multi.match("helloworld") is not None

    g_only = compile("# only comment")
    assert g_only.match("") is not None
    assert g_only.match("x") is None

    g_escaped = compile(r"a \# b")
    assert g_escaped.match("a#b") is not None

    g_charclass = compile(r"a [#] b")
    assert g_charclass.match("a#b") is not None


@pytest.mark.parametrize("expr", ["*a", "*?a", "+a", "+?a", "?a", "??a"])
def test_nothing_to_repeat_error(expr):
    with pytest.raises(Exception, match="Nothing to repeat"):
        compile(expr)


def test_repeat_min_two_and_zero_max():
    g_min2 = _compile_from_parse_tree(Repeat(Regex("a"), min_repeat=2))
    assert g_min2.match("") is None
    assert g_min2.match("a") is None
    assert g_min2.match("aa") is not None
    assert g_min2.match("aaaa") is not None
    assert g_min2.match_prefix("a").trailing_input() is None
    assert g_min2.match_prefix("aaa").trailing_input() is None
    trailing = g_min2.match_prefix("ab").trailing_input()
    assert trailing is not None and trailing.value == "b"

    g_min2_lazy = _compile_from_parse_tree(
        NodeSequence(
            [
                Variable(Repeat(Regex("a"), min_repeat=2, greedy=False), "a"),
                Variable(Repeat(Regex("a"), min_repeat=0), "b"),
            ]
        )
    )
    m_lazy = g_min2_lazy.match("aaaa")
    assert m_lazy is not None
    assert m_lazy.variables().get("a") == "aa"
    assert m_lazy.variables().get("b") == "aa"

    g_range = _compile_from_parse_tree(Repeat(Regex("a"), min_repeat=2, max_repeat=3))
    assert g_range.match("a") is None
    assert g_range.match("aa") is not None
    assert g_range.match("aaa") is not None
    assert g_range.match("aaaa") is None
    assert g_range.match_prefix("aaa").trailing_input() is None
    trailing_range = g_range.match_prefix("aaaa").trailing_input()
    assert trailing_range is not None and trailing_range.value == "a"

    g_zero = _compile_from_parse_tree(Repeat(Regex("a"), min_repeat=0, max_repeat=0))
    assert g_zero.match("") is not None
    assert g_zero.match("a") is None
    assert g_zero.match_prefix("").trailing_input() is None
    trailing_zero = g_zero.match_prefix("aaa").trailing_input()
    assert trailing_zero is not None and trailing_zero.value == "aaa"

    g_zero_seq = _compile_from_parse_tree(
        NodeSequence(
            [Regex("x"), Repeat(Regex("a"), min_repeat=0, max_repeat=0), Regex("y")]
        )
    )
    assert g_zero_seq.match("xy") is not None
    assert g_zero_seq.match("xay") is None
    trailing_seq = g_zero_seq.match_prefix("xay").trailing_input()
    assert trailing_seq is not None and trailing_seq.value == "ay"


def test_lookahead_transform():
    assert tokenize_regex("(?=abc)") == ["(?=", "a", "b", "c", ")"]
    parsed_pos = parse_regex(tokenize_regex("(?=abc)"))
    assert isinstance(parsed_pos, Lookahead)
    assert not parsed_pos.negative

    pos = _CompiledGrammar._transform(parsed_pos, lambda _n: "n0")
    assert pos == "(?=abc)"
    assert re.compile(pos).match("abc") is not None

    neg = _CompiledGrammar._transform(
        Lookahead(Regex("abc"), negative=True), lambda _n: "n0"
    )
    assert neg == "(?!abc)"
    assert re.compile(neg).match("def") is not None

    g_neg = compile("(?!foo)[a-z]+")
    assert g_neg.match("bar") is not None
    assert g_neg.match("foo") is None
    assert g_neg.match("foobar") is None
    assert g_neg.match_prefix("fo").trailing_input() is None
    assert g_neg.match_prefix("foo") is None
