"""Tests for turning the paragraphs in one chapter into stanzas."""

from lxml import etree

from line_by_line import STANZA_CLASS, transform_xhtml


def page(body, head=""):
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
        f"<head><title>T</title>{head}</head><body>{body}</body></html>"
    ).encode()


def text_of(data):
    return "".join(etree.fromstring(data).itertext())


def test_each_sentence_gets_a_line():
    out, n = transform_xhtml(page("<p>God made me. He loves me.</p>"), "s.css", colors=False)
    assert n == 1
    assert b"God made me. <br/>He loves me." in out
    assert STANZA_CLASS.encode() in out
    assert b'href="s.css"' in out


def test_break_inside_italics_keeps_the_italics():
    out, _ = transform_xhtml(page("<p><em>Amen. So be it.</em> Done now.</p>"), None, colors=False)
    assert b"<em>Amen. <br/>So be it.</em> <br/>Done now." in out


def test_noteref_is_transparent():
    body = '<p>The end came.<a epub:type="noteref" href="#n1">1</a> Then peace.</p>'
    out, _ = transform_xhtml(page(body), None, colors=False)
    assert b"</a> <br/>Then peace." in out


def test_paragraph_with_br_is_left_alone():
    body = "<p>Line one.<br/>Line two. Still two.</p>"
    out, n = transform_xhtml(page(body), "s.css")
    assert n == 0 and b"s.css" not in out


def test_headings_tables_lists_are_left_alone():
    body = (
        "<h1>One. Two.</h1><table><tr><td><p>A b. C d.</p></td></tr></table>"
        "<ul><li><p>E f. G h.</p></li></ul>"
    )
    _, n = transform_xhtml(page(body), None)
    assert n == 0


def test_every_character_survives():
    body = "<p>He came, and \u201cwhy?\u201d they asked; <b>bold</b> St. Paul wrote. Yes.</p>"
    src = page(body)
    out, _ = transform_xhtml(src, None)
    assert text_of(out) == text_of(src)


def test_named_entities_survive():
    src = (
        b'<?xml version="1.0" encoding="utf-8"?>\n'
        b'<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.1//EN" '
        b'"http://www.w3.org/TR/xhtml11/DTD/xhtml11.dtd">\n'
        b'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>T</title></head>'
        b"<body><p>One&nbsp;two. Three&mdash;four.</p></body></html>"
    )
    out, n = transform_xhtml(src, None)
    assert n == 1
    assert "One\u00a0two.".encode() in out and b"<!DOCTYPE html" in out


def test_verse_marked_paragraphs_are_left_alone():
    body = (
        '<blockquote epub:type="z3998:poem"><p><span>Ring out, wild bells. Ring in the new.</span></p></blockquote>'
        '<p epub:type="z3998:verse">Sing it once. Sing it twice.</p>'
    )
    _, n = transform_xhtml(page(body), None)
    assert n == 0


def test_unbreakable_space_does_not_start_a_line():
    out, _ = transform_xhtml(page("<p>One two.&#160; Three four.</p>"), None, colors=False)
    assert "One two.\u00a0 <br/>Three four.".encode() in out


def test_lines_take_turns_with_three_colors():
    out, _ = transform_xhtml(page("<p>One two three. Four five six. Seven eight nine. Ten and more.</p>"), None)
    assert (b'<span class="lbl-a">One two three. </span><br/>'
            b'<span class="lbl-b">Four five six. </span><br/>'
            b'<span class="lbl-c">Seven eight nine. </span><br/>'
            b'<span class="lbl-a">Ten and more.</span>') in out


def test_colors_follow_lines_through_italics():
    out, _ = transform_xhtml(page("<p><em>Amen. So be it.</em> Done now.</p>"), None)
    assert (b'<em><span class="lbl-a">Amen. </span><br/><span class="lbl-b">So be it.</span></em> '
            b'<br/><span class="lbl-c">Done now.</span>') in out


def test_colors_keep_every_character():
    src = page("<p>He came, and \u201cwhy?\u201d they asked; <b>bold</b> St. Paul wrote. Yes.</p>")
    out, _ = transform_xhtml(src, None)
    assert text_of(out) == text_of(src)


def test_apple_books_is_told_to_keep_the_colors_in_dark_themes():
    out, _ = transform_xhtml(page("<p>One two three. Four five six.</p>"), None)
    assert b'class="ibooks-dark-theme-use-custom-text-color"' in out


def test_poem_lines_in_their_own_paragraphs_are_left_alone():
    body = (
        '<p class="vtx">The road goes on. Ever on.</p>'
        '<p class="vtx">Down from the door where it began.</p>'
        '<p class="vtx">Now far ahead the road has gone.</p>'
    )
    _, n = transform_xhtml(page(body), None)
    assert n == 0
