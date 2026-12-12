#!/usr/bin/env python3
"""Line by Line: books laid out for autistic and neurodivergent readers.

You hand it an EPUB, and it hands you back the same book, laid out so it's
genuinely easier to follow:

    every sentence gets its own line,
    every paragraph becomes a "stanza,"
    long sentences break at their natural pauses,
    and the lines take turns in color, so your eyes never lose their place.

The part I care about most: not one of the author's words changes.

How this file is laid out (top to bottom):

    Part 1  The settings (the only part most people will ever touch)
    Part 2  Finding where lines break (plain text in, positions out)
    Part 3  Turning paragraphs into stanzas (one chapter at a time)
    Part 4  Reading and writing the book (the EPUB itself)
    Part 5  Talking with the person at the keyboard
"""

from __future__ import annotations

import hashlib
import html.entities
import io
import os
import posixpath
import re
import shlex
import sys
import uuid
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote

from lxml import etree


# ===========================================================================
# Part 1: The settings
#
# These are the knobs. Change a number or a color, save the file,
# and run your book again. The new copy simply replaces the old one.
# ===========================================================================

# The range for every line, counted in words.
# MAX is the ceiling: a line longer than this breaks at its natural pauses.
# MIN is the floor: no piece cut out of a sentence can be shorter than this.
# (A whole short sentence, like "They do.", still gets its own line.)
MIN_LINE_WORDS = 4
MAX_LINE_WORDS = 10

# Colored lines. The lines take turns wearing colors, so you always know
# which line you're on, even when a long one wraps on a small screen.
# Set this to False if you'd rather have plain one-color text.
LINE_COLORS = True

# The turns go in this order: first your reading app's own text color
# (white on dark pages, black on light pages), then each color below.
# Every color has a shade for light pages and a shade for dark pages.
# Add a row, take one out, or move them around to change the pattern.
LINE_COLOR_TURNS = [
    # (name,  on light pages, on dark pages)
    ("red", "#B3261E", "#FF6B5E"),
    ("blue", "#1F5FAD", "#8CC8F2"),
]


# ===========================================================================
# Part 2: Finding where lines break
#
# Everything in this part works on plain text, and none of it ever changes
# the text. It only answers one question: "where should a new line start?"
# The answer is always a list of positions in the string.
# ===========================================================================

# Joining words and small words. A long line can break right before these
# when there's no punctuation to break at.
_JOINING_WORDS = (
    "because|though|although|while|whereas|which|who|whom|whose|where|when|"
    "whenever|unless|until|since|if|that|and|but|or|nor|yet"
)
_SMALL_WORDS = (
    "of|in|with|from|by|on|for|into|through|under|over|without|within|before|"
    "after|upon|among|between|against|toward|towards|across|beyond|about|like|as|at"
)

# The "pecking order" of pauses, strongest first.
# Each pattern ends exactly where the next line should start,
# right in front of the next word.
_PAUSES = (
    # 1. A semicolon, a colon, or a dash.
    re.compile(r"[;:]\s+(?=\S)|\u2014\s*(?=\S)|\s\u2013\s+(?=\S)"),
    # 2. A comma right before "and," "but," "or," "nor," "yet," or "so."
    re.compile(r",\s+(?=(?:and|but|or|nor|yet|so)\b)"),
    # 3. Any other comma, or right before an opening parenthesis.
    re.compile(r",\s+(?=\S)|\s+(?=\()"),
    # 4. Right before a joining word, like "which," "because," or "that."
    re.compile(r"\s+(?=(?:" + _JOINING_WORDS + r")\b)"),
    # 5. Right before a small word, like "of," "in," or "with."
    re.compile(r"\s+(?=(?:" + _SMALL_WORDS + r")\b)"),
)

# "Leaning" words lean into the word after them, so a line never ends on one.
# That's what keeps "the great events of / that Age" from ever happening.
_LEANING_WORDS = {
    "a", "an", "the", "of", "to", "in", "on", "at", "by", "for", "with", "from",
    "into", "onto", "upon", "about", "than", "as", "that", "this", "these", "those",
    "my", "your", "his", "her", "its", "our", "their", "whose", "very", "not", "no",
    "and", "or", "but", "nor",
}

# Short words that end in a period without ending the sentence.
# Quite a few of these come straight out of Catholic books: saints, priests,
# bishops, and the books of the Bible.
ABBREVIATIONS = {
    # titles
    "mr", "mrs", "ms", "dr", "st", "sts", "fr", "frs", "rev", "revd", "msgr",
    "mgr", "bp", "abp", "card", "sr", "br", "bro", "mt", "jr", "prof", "ven",
    "bl",
    # references
    "cf", "viz", "vs", "ed", "eds", "fig", "ibid",
    # books of the Bible (only the ones that aren't also everyday words)
    "gen", "ex", "exod", "lev", "deut", "josh", "judg", "sam", "kgs", "chr",
    "neh", "esth", "ps", "pss", "prov", "eccl", "eccles", "cant", "wis", "sir",
    "ecclus", "isa", "jer", "lam", "bar", "ezek", "hos", "obad", "mic", "nah",
    "hab", "zeph", "hag", "zech", "mal", "macc", "matt", "mk", "lk", "jn",
    "rom", "cor", "gal", "eph", "phil", "col", "thess", "tim", "tit",
    "philem", "heb", "jas", "pet", "apoc",
}

# These only count as short forms when a number comes right after them.
# "See No. 5" keeps going, but "He said No. Then he left." breaks.
NUMBER_ABBREVIATIONS = {"no", "nos", "p", "pp", "vol", "vols", "ch", "chap", "art", "q"}

# I write the special characters below as escape codes (like \u2014 for a dash),
# so this file stays plain and easy to open anywhere.
_TERMINALS = ".!?\u2026"                      # marks that can end a sentence
_CLOSERS = "\"')]\u201d\u2019\u00bb"          # quotes and brackets that close after them
_OPENERS = "\"'([\u201c\u2018\u00ab"          # quotes and brackets that can open the next one
_ROMAN_NUMERAL = re.compile(r"(?:[IVXLCDM]{2,}|[ivxlcdm]{2,}|[VXLCDM]|[vxlcdm])\b")


def _count_words(text: str) -> int:
    return len(text.split())


def _ends_leaning(text: str) -> bool:
    """True if the last word "leans" into the next line, like "of" or "the"."""
    words = text.split()
    return bool(words) and words[-1].isalpha() and words[-1].lower() in _LEANING_WORDS


def _word_before(text: str, index: int) -> str:
    """The run of letters sitting right before position `index`."""
    start = index
    while start > 0 and text[start - 1].isalpha():
        start -= 1
    return text[start:index]


def _starts_new_sentence(text: str, index: int) -> bool:
    ch = text[index]
    return ch.isupper() or ch.isdigit() or ch in _OPENERS


def _is_abbreviation(text: str, period_index: int, next_word_index: int) -> bool:
    """True when the period at `period_index` belongs to a short form, like "St."."""
    word = _word_before(text, period_index)
    if not word:
        return False
    if len(word) == 1 and word.isupper():
        return True  # an initial, like the G. in G. K. Chesterton
    lowered = word.lower()
    if lowered in ABBREVIATIONS:
        return True
    if lowered in NUMBER_ABBREVIATIONS:
        rest = text[next_word_index:]
        return bool(rest[:1].isdigit() or _ROMAN_NUMERAL.match(rest))
    return False


def find_sentence_breaks(text: str) -> list[int]:
    """Find where each new sentence starts.

    Every position that comes back is the first letter of the next sentence,
    which is exactly where the new line goes. Any spaces stay at the end of
    the line before, where nobody can see them. The last sentence never gets
    a break, since nothing comes after it.
    """
    breaks: list[int] = []
    length = len(text)
    i = 0
    while i < length:
        if text[i] not in _TERMINALS:
            i += 1
            continue

        end_of_marks = i
        while end_of_marks < length and text[end_of_marks] in _TERMINALS:
            end_of_marks += 1
        after = end_of_marks
        while after < length and text[after] in _CLOSERS:
            after += 1

        if after < length and text[after].isspace():
            next_word = after
            while next_word < length and text[next_word].isspace():
                next_word += 1
            if next_word < length and _starts_new_sentence(text, next_word):
                single_period = text[i:end_of_marks] == "."
                if not (single_period and _is_abbreviation(text, i, next_word)):
                    breaks.append(next_word)

        i = after if after > i else i + 1
    return breaks


def find_pause_breaks(text: str, start: int, end: int) -> list[int]:
    """Find the natural pauses inside one long line.

    The line is `text[start:end]`. If it's MAX_LINE_WORDS words or shorter,
    it comes back with no pauses at all. If it's longer, it breaks at its
    strongest pause (see the pecking order in _PAUSES), and when there are a
    few of those, it picks the one closest to the middle, so both halves come
    out even. Then each half gets the same treatment, until every line fits.

    And if there's honestly nowhere good to break? The line just stays a
    little long. That's better than cutting a phrase in half.
    """
    if _count_words(text[start:end]) <= MAX_LINE_WORDS:
        return []

    line = text[start:end]
    middle = (start + end) / 2
    for pause in _PAUSES:
        spots = [
            start + match.end()
            for match in pause.finditer(line)
            if _count_words(text[start : start + match.end()]) >= MIN_LINE_WORDS
            and _count_words(text[start + match.end() : end]) >= MIN_LINE_WORDS
            and not _ends_leaning(text[start : start + match.end()])
        ]
        if spots:
            spot = min(spots, key=lambda candidate: abs(candidate - middle))
            return [
                *find_pause_breaks(text, start, spot),
                spot,
                *find_pause_breaks(text, spot, end),
            ]
    return []


def line_break_offsets(text: str) -> list[int]:
    """Every place a new line should start: sentence ends first, then pauses."""
    sentence_breaks = find_sentence_breaks(text)
    edges = [0, *sentence_breaks, len(text)]
    offsets = set(sentence_breaks)
    for start, end in zip(edges, edges[1:]):
        offsets.update(find_pause_breaks(text, start, end))
    return sorted(offsets)


# ===========================================================================
# Part 3: Turning paragraphs into stanzas
#
# Each chapter of an EPUB is actually a little web page (XHTML).
# To start a new line, I drop a <br/> tag in exactly the right spot.
# That's the only change the text ever sees. Then, just to be sure,
# I compare every single character before and after.
# ===========================================================================

STANZA_CLASS = "lbl-stanza"

_EPUB_TYPE = "{http://www.idpf.org/2007/ops}type"
_XML_ENTITIES = {"amp", "lt", "gt", "quot", "apos"}
_NAMED_ENTITY = re.compile(rb"&([A-Za-z][A-Za-z0-9]*);")
_FOOTNOTE_MARK = re.compile(r"\[?\*?\d{1,4}\]?|[*\u2020\u2021\u00a7]+")

# Apple Books keeps a book's own text colors in its dark themes only when the
# page asks for it with this exact class name.
_APPLE_KEEP_COLORS = "ibooks-dark-theme-use-custom-text-color"

# A paragraph inside any of these stays exactly the way it is.
_LEAVE_ALONE_INSIDE = {
    "table", "ul", "ol", "li", "dl", "pre", "code", "nav", "math", "svg",
    "script", "style", "head", "h1", "h2", "h3", "h4", "h5", "h6",
}

# Poetry marks. Anything tagged with one of these keeps the poet's own lines.
_POETRY_TYPES = ("poem", "verse", "song", "hymn", "lyrics")

# Tags that hold other blocks. (This is how I spot a <div> that's really
# just a paragraph wearing a different name.)
_BLOCK_TAGS = {
    "p", "div", "blockquote", "section", "article", "aside", "header", "footer",
    "figure", "hr", "table", "ul", "ol", "li", "dl", "pre", "nav",
    "h1", "h2", "h3", "h4", "h5", "h6",
}


class TextChangedError(Exception):
    """Raised if the words afterward don't match the words before, exactly."""


def _local_name(element) -> str:
    tag = element.tag
    if not isinstance(tag, str):
        return ""  # comments and processing instructions don't have names
    return tag.rsplit("}", 1)[-1].lower()


def _numeric_entities(data: bytes) -> bytes:
    """Swap named entities, like &nbsp;, for numbered ones, like &#160;.

    Older EPUBs use names that a strict XML reader doesn't recognize.
    The numbered version shows the exact same character on the page,
    so the book doesn't change at all.
    """

    def swap(match: re.Match) -> bytes:
        name = match.group(1).decode("ascii")
        if name in _XML_ENTITIES:
            return match.group(0)
        if name in html.entities.name2codepoint:
            return f"&#{html.entities.name2codepoint[name]};".encode("ascii")
        chars = html.entities.html5.get(name + ";")
        if chars is None:
            return match.group(0)
        return "".join(f"&#{ord(c)};" for c in chars).encode("ascii")

    return _NAMED_ENTITY.sub(swap, data)


def _is_hidden_from_splitting(element) -> bool:
    """Footnote numbers and page markers sit right between sentences.

    I step right over them while looking for sentence ends,
    so "end.<sup>1</sup> Next" still breaks right after the 1.
    """
    name = _local_name(element)
    types = (element.get(_EPUB_TYPE) or "").split()
    role = element.get("role") or ""
    if name == "sup":
        return True
    if "pagebreak" in types or role == "doc-pagebreak":
        return True
    if name == "a":
        if "noteref" in types or role == "doc-noteref":
            return True
        return bool(_FOOTNOTE_MARK.fullmatch("".join(element.itertext()).strip()))
    return False


def _is_stanza_candidate(element) -> bool:
    """True for a plain paragraph of prose that's ready to become a stanza."""
    name = _local_name(element)
    if name == "p":
        pass
    elif name == "div":
        own_text = (element.text or "").strip() or any(
            (child.tail or "").strip() for child in element
        )
        if not own_text or any(_local_name(child) in _BLOCK_TAGS for child in element):
            return False
    else:
        return False
    if any(_local_name(inner) == "br" for inner in element.iter()):
        return False  # it already has its own line breaks (a poem, a verse, an address)
    for marked in (element, *element.iterancestors()):
        types = (marked.get(_EPUB_TYPE) or "").lower()
        if any(word in types for word in _POETRY_TYPES):
            return False  # poetry keeps the poet's own lines
    return not any(_local_name(up) in _LEAVE_ALONE_INSIDE for up in element.iterancestors())


def _text_pieces(block) -> list[tuple]:
    """Every piece of text in a paragraph, in the order you'd read it.

    Each piece is (owner, "text" or "tail", hidden). "text" is the text right
    inside an element, and "tail" is the text that comes right after it.
    """
    pieces: list[tuple] = []

    def walk(element, hidden: bool) -> None:
        if element.text:
            pieces.append((element, "text", hidden))
        for child in element:
            if isinstance(child.tag, str):
                walk(child, hidden or _is_hidden_from_splitting(child))
            if child.tail:
                pieces.append((child, "tail", hidden))

    walk(block, False)
    return pieces


def _insert_br(owner, kind: str, at: int, br_tag: str):
    """Put a <br/> at position `at` in the owner's text or tail, and hand it back."""
    current = getattr(owner, kind) or ""
    br = etree.Element(br_tag)
    br.tail = current[at:]
    setattr(owner, kind, current[:at])
    if kind == "text":
        owner.insert(0, br)
    else:
        parent = owner.getparent()
        parent.insert(parent.index(owner) + 1, br)
    return br


def _color_class(turn: int) -> str:
    """lbl-a for the first turn (the app's own color), then lbl-b, lbl-c, and so on."""
    return "lbl-" + "abcdefghijklmnopqrstuvwxyz"[turn]


def _color_lines(block, our_breaks: set) -> None:
    """Give every line its color: lbl-a, lbl-b, lbl-c, then back to lbl-a.

    A line can run in and out of italics, so I don't wrap whole lines.
    I wrap each little piece of text instead, and every piece wears its
    own line's color. The words don't move. They just get dressed.
    """
    namespace = etree.QName(block).namespace
    span_tag = f"{{{namespace}}}span" if namespace else "span"
    plan: list[tuple] = []
    line = 0

    def walk(element) -> None:
        nonlocal line
        if element.text and element.text.strip():
            plan.append((element, "text", line))
        for child in element:
            if child in our_breaks:
                line += 1
            elif isinstance(child.tag, str):
                walk(child)
            if child.tail and child.tail.strip():
                plan.append((child, "tail", line))

    walk(block)
    turns = 1 + len(LINE_COLOR_TURNS)
    for owner, kind, number in plan:
        span = etree.Element(span_tag, attrib={"class": _color_class(number % turns)})
        span.text = getattr(owner, kind)
        setattr(owner, kind, None)
        if kind == "text":
            owner.insert(0, span)
        else:
            parent = owner.getparent()
            parent.insert(parent.index(owner) + 1, span)


def _verse_runs(root) -> set:
    """Find poems written as one short paragraph per verse line.

    Three or more short paragraphs in a row, all wearing the same class,
    is almost always a poem. Those keep the poet's own lines.
    """

    def short_line(element) -> bool:
        return (
            isinstance(element.tag, str)
            and _local_name(element) in ("p", "div")
            and _count_words("".join(element.itertext())) <= 12
        )

    def same_kind(one, other) -> bool:
        return one.tag == other.tag and one.get("class") == other.get("class")

    found: set = set()
    for parent in root.iter():
        run: list = []
        for child in [*parent, None]:
            if child is not None and short_line(child) and (not run or same_kind(child, run[0])):
                run.append(child)
                continue
            if len(run) >= 3:
                found.update(run)
            run = [child] if child is not None and short_line(child) else []
    return found


def _make_stanza(block, colors: bool = True) -> bool:
    """Add the line breaks (and the colors) to one paragraph. True if anything changed."""
    reading_text: list[str] = []
    where: list[tuple[int, int]] = []  # for every visible character: (piece number, position)
    pieces = _text_pieces(block)
    for number, (owner, kind, hidden) in enumerate(pieces):
        if hidden:
            continue
        chunk = getattr(owner, kind)
        reading_text.append(chunk)
        where.extend((number, position) for position in range(len(chunk)))

    offsets = line_break_offsets("".join(reading_text))
    if not offsets:
        return False

    namespace = etree.QName(block).namespace
    br_tag = f"{{{namespace}}}br" if namespace else "br"
    # I work from the end back to the start, so the earlier positions stay put.
    our_breaks = set()
    for offset in sorted((o for o in offsets if o < len(where)), reverse=True):
        number, position = where[offset]
        owner, kind, _ = pieces[number]
        our_breaks.add(_insert_br(owner, kind, position, br_tag))

    if colors:
        _color_lines(block, our_breaks)

    classes = (block.get("class") or "").split()
    if STANZA_CLASS not in classes:
        block.set("class", " ".join([*classes, STANZA_CLASS]))
    return True


def transform_xhtml(data: bytes, css_href: str | None, colors: bool | None = None) -> tuple[bytes, int]:
    """Turn the paragraphs in one chapter into stanzas.

    Hands back the new chapter and how many paragraphs changed.
    If nothing changed, the original bytes come back exactly as they were.
    `colors` turns the colored lines on or off. Leave it out, and it simply
    follows LINE_COLORS up in the settings.
    """
    colors = (LINE_COLORS and bool(LINE_COLOR_TURNS)) if colors is None else colors
    parser = etree.XMLParser(resolve_entities=False, huge_tree=True, strip_cdata=False)
    tree = etree.parse(io.BytesIO(_numeric_entities(data)), parser)
    root = tree.getroot()
    words_before = "".join(root.itertext())

    poems = _verse_runs(root)
    blocks = [e for e in root.iter() if e not in poems and _is_stanza_candidate(e)]
    changed = sum(1 for block in blocks if _make_stanza(block, colors))
    if changed == 0:
        return data, 0

    # The promise: every character after matches every character before.
    if "".join(root.itertext()) != words_before:
        raise TextChangedError("The words changed, so this chapter was left alone.")

    if colors:
        classes = (root.get("class") or "").split()
        if _APPLE_KEEP_COLORS not in classes:
            root.set("class", " ".join([*classes, _APPLE_KEEP_COLORS]))

    if css_href:
        head = next((child for child in root if _local_name(child) == "head"), None)
        if head is not None:
            namespace = etree.QName(root).namespace
            link_tag = f"{{{namespace}}}link" if namespace else "link"
            etree.SubElement(head, link_tag, rel="stylesheet", type="text/css", href=css_href)

    return etree.tostring(tree, xml_declaration=True, encoding="utf-8"), changed


# ===========================================================================
# Part 4: Reading and writing the book
#
# An EPUB is really just a zip file that follows a few rules:
#   mimetype        always first, and never compressed
#   META-INF/       says where the book's "package" file lives
#   content.opf     the package: the title, the ID, and a list of every file
#   chapters        the XHTML pages that become stanzas
# I read the original, build a brand new zip right next to it,
# and never write a single byte to the original.
# ===========================================================================

CSS_NAME = "line-by-line.css"
OUTPUT_SUFFIX = " (Line by Line)"

STANZA_CSS = """/* Line by Line: a calm, clean page. */

/* Room at the top and bottom of every page (not just the first one),
   in the reading apps that allow it. */
body {
  padding-top: 3em !important;
  padding-bottom: 2em !important;
  -webkit-box-decoration-break: clone;
  box-decoration-break: clone;
}

/* Each stanza: lined up on the left, no indent, roomy lines,
   and a clear gap after it. It stays whole on one page whenever it fits. */
p.lbl-stanza, div.lbl-stanza {
  text-indent: 0 !important;
  text-align: left !important;
  margin-top: 0 !important;
  margin-bottom: 1.4em !important;
  line-height: 1.6 !important;
  hyphens: none !important;
  -webkit-hyphens: none !important;
  orphans: 2;
  widows: 2;
  page-break-inside: avoid;
  break-inside: avoid;
  -webkit-column-break-inside: avoid;
}

/* The colored lines come from LINE_COLOR_TURNS in the settings. */
"""


def _stylesheet() -> str:
    """The stylesheet, with a light-page rule and a dark-page rule for every color."""
    light, dark = [], []
    for turn, (name, on_light, on_dark) in enumerate(LINE_COLOR_TURNS, start=1):
        selector = f".lbl-stanza .{_color_class(turn)}"
        light.append(f"{selector} {{ color: {on_light}; -webkit-text-fill-color: {on_light}; }}  /* {name} */")
        dark.append(f"  {selector} {{ color: {on_dark}; -webkit-text-fill-color: {on_dark}; }}  /* {name} */")
    colors = "\n".join(light) + "\n@media (prefers-color-scheme: dark) {\n" + "\n".join(dark) + "\n}\n"
    return STANZA_CSS + colors


_NS = {
    "c": "urn:oasis:names:tc:opendocument:xmlns:container",
    "enc": "http://www.w3.org/2001/04/xmlenc#",
    "opf": "http://www.idpf.org/2007/opf",
    "dc": "http://purl.org/dc/elements/1.1/",
    "ncx": "http://www.daisy.org/z3986/2005/ncx/",
}
_IDPF_FONT = "http://www.idpf.org/2008/embedding"
_ADOBE_FONT = "http://ns.adobe.com/pdf/enc#RC"
_SAFE_XML = etree.XMLParser(resolve_entities=False, huge_tree=True)


class SetAside(Exception):
    """A book I can't (or shouldn't) convert. The message says why, in plain words."""


@dataclass
class Report:
    """How one book went: where the new copy is, and what changed."""

    source: Path
    output: Path | None = None
    chapters_changed: int = 0
    blocks_changed: int = 0
    left_alone: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    new_identifier: str = ""


def output_path_for(src: Path) -> Path:
    """Where the new book goes: right next to the original."""
    return src.with_name(f"{src.stem}{OUTPUT_SUFFIX}.epub")


def _package_path(book: zipfile.ZipFile) -> str:
    try:
        container = etree.fromstring(book.read("META-INF/container.xml"), _SAFE_XML)
    except (KeyError, etree.XMLSyntaxError):
        raise SetAside("This book is missing the file that says where its pages are.")
    rootfile = container.find(".//c:rootfile", _NS)
    if rootfile is None or not rootfile.get("full-path"):
        raise SetAside("This book is missing the file that says where its pages are.")
    return rootfile.get("full-path")


def _check_protection(book: zipfile.ZipFile) -> dict[str, str]:
    """Stop right here if the book is copy-protected.

    Some books only "scramble" their fonts, which is perfectly normal and fine.
    Anything else that's encrypted means copy protection, so the book gets set
    aside. Hands back the scrambled fonts as {path inside the zip: method}.
    """
    names = set(book.namelist())
    if "META-INF/rights.xml" in names:
        raise SetAside("This book is copy-protected, so I left it alone.")
    if "META-INF/encryption.xml" not in names:
        return {}
    try:
        encryption = etree.fromstring(book.read("META-INF/encryption.xml"), _SAFE_XML)
    except etree.XMLSyntaxError:
        raise SetAside("This book's protection file is damaged, so I left it alone.")
    fonts: dict[str, str] = {}
    for entry in encryption.iterfind(".//enc:EncryptedData", _NS):
        method = entry.find("enc:EncryptionMethod", _NS)
        reference = entry.find(".//enc:CipherReference", _NS)
        algorithm = method.get("Algorithm") if method is not None else ""
        if algorithm not in (_IDPF_FONT, _ADOBE_FONT) or reference is None:
            raise SetAside("This book is copy-protected, so I left it alone.")
        fonts[unquote(reference.get("URI", ""))] = algorithm
    return fonts


def _idpf_unscramble(data: bytes, identifier: str) -> bytes:
    """Scramble or unscramble a font the IDPF way. (The same step does both.)"""
    key = hashlib.sha1("".join(identifier.split()).encode("utf-8")).digest()
    head = bytes(byte ^ key[i % len(key)] for i, byte in enumerate(data[:1040]))
    return head + data[1040:]


def _new_identifier(old: str) -> str:
    # The same old ID always makes the same new ID,
    # so running a book twice gives you the exact same book.
    return f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, old + '#line-by-line')}"


def _update_package(package, *, keep_identifier: bool) -> tuple[str, str]:
    """A new title, a new ID, and the stylesheet added to the list of files.

    Hands back (old ID, new ID).
    """
    metadata = package.find("opf:metadata", _NS)
    unique_id = package.get("unique-identifier")
    identifiers = package.findall(".//dc:identifier", _NS)
    identifier = next((i for i in identifiers if i.get("id") == unique_id), None)
    if identifier is None and identifiers:
        identifier = identifiers[0]
    if identifier is None:
        identifier = etree.SubElement(metadata, f"{{{_NS['dc']}}}identifier", id="line-by-line-id")
        package.set("unique-identifier", "line-by-line-id")
    old_id = (identifier.text or "").strip()
    new_id = old_id if keep_identifier else _new_identifier(old_id)
    identifier.text = new_id

    title = package.find(".//dc:title", _NS)
    if title is not None:
        title.text = (title.text or "").rstrip() + OUTPUT_SUFFIX

    manifest = package.find("opf:manifest", _NS)
    taken = {item.get("id") for item in manifest}
    css_id = "line-by-line-css"
    while css_id in taken:
        css_id += "-x"
    etree.SubElement(
        manifest, f"{{{_NS['opf']}}}item", id=css_id, href=CSS_NAME, attrib={"media-type": "text/css"}
    )

    if (package.get("version") or "").startswith("3") and metadata is not None:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        modified = next(
            (m for m in metadata.iterfind("opf:meta", _NS) if m.get("property") == "dcterms:modified"),
            None,
        )
        if modified is None:
            modified = etree.SubElement(metadata, f"{{{_NS['opf']}}}meta", property="dcterms:modified")
        modified.text = now
    return old_id, new_id


def _update_ncx(data: bytes, new_id: str) -> bytes:
    """EPUB 2 books keep a second copy of the ID in toc.ncx, so I keep the two matching."""
    tree = etree.parse(io.BytesIO(_numeric_entities(data)), _SAFE_XML)
    for meta in tree.getroot().iterfind(".//ncx:meta", _NS):
        if meta.get("name") == "dtb:uid":
            meta.set("content", new_id)
    return etree.tostring(tree, xml_declaration=True, encoding="utf-8")


def _in_book(base_dir: str, href: str) -> str:
    return posixpath.normpath(posixpath.join(base_dir, unquote(href.split("#")[0])))


def transform_epub(src: Path) -> Report:
    """Make "<title> (Line by Line).epub" right next to `src`.

    Raises SetAside, with the reason, if the book can't be converted.
    """
    src = Path(src)
    report = Report(source=src)
    try:
        book = zipfile.ZipFile(src)
    except FileNotFoundError:
        raise SetAside("I couldn't find that file.")
    except (zipfile.BadZipFile, OSError):
        raise SetAside("This file isn't a working EPUB, so I couldn't open it.")

    with book:
        names = book.namelist()
        fonts = _check_protection(book)
        package_path = _package_path(book)
        base_dir = posixpath.dirname(package_path)
        css_path = posixpath.join(base_dir, CSS_NAME) if base_dir else CSS_NAME
        if css_path in names:
            raise SetAside("This book has already been through Line by Line.")

        try:
            package_tree = etree.parse(io.BytesIO(book.read(package_path)), _SAFE_XML)
        except (KeyError, etree.XMLSyntaxError):
            raise SetAside("This book's package file (its list of pages) is damaged, so I couldn't read it.")
        package = package_tree.getroot()
        manifest = package.find("opf:manifest", _NS)
        if manifest is None:
            raise SetAside("This book's package file (its list of pages) is missing its list.")
        replacements: dict[str, bytes] = {}

        # Step 1: the chapters.
        for item in manifest.iterfind("opf:item", _NS):
            properties = (item.get("properties") or "").split()
            if item.get("media-type") != "application/xhtml+xml" or "nav" in properties:
                continue
            path = _in_book(base_dir, item.get("href", ""))
            if path not in names:
                continue
            css_href = posixpath.relpath(css_path, posixpath.dirname(path) or ".")
            try:
                data, changed = transform_xhtml(book.read(path), css_href)
            except etree.XMLSyntaxError:
                report.left_alone.append(f"{item.get('href')} (its page code has a mistake in it)")
                continue
            except TextChangedError:
                report.left_alone.append(f"{item.get('href')} (the words didn't match, so I kept the original)")
                continue
            if changed:
                replacements[path] = data
                report.chapters_changed += 1
                report.blocks_changed += changed

        # Step 2: the title, the ID, and the stylesheet.
        adobe_fonts = any(method == _ADOBE_FONT for method in fonts.values())
        old_id, new_id = _update_package(package, keep_identifier=adobe_fonts)
        report.new_identifier = new_id
        if adobe_fonts:
            report.notes.append("This book's fonts are tied to its ID, so the new book keeps the same ID.")
            report.notes.append("Your reading app might group the two books together.")
        replacements[package_path] = etree.tostring(package_tree, xml_declaration=True, encoding="utf-8")

        # Step 3: scrambled fonts follow the new ID.
        if new_id != old_id:
            for path, method in fonts.items():
                if method == _IDPF_FONT and path in names:
                    plain = _idpf_unscramble(book.read(path), old_id)
                    replacements[path] = _idpf_unscramble(plain, new_id)

        # Step 4: EPUB 2 books keep a copy of the ID in toc.ncx.
        for item in manifest.iterfind("opf:item", _NS):
            if item.get("media-type") == "application/x-dtbncx+xml":
                path = _in_book(base_dir, item.get("href", ""))
                if path in names:
                    try:
                        replacements[path] = _update_ncx(book.read(path), new_id)
                    except etree.XMLSyntaxError:
                        report.notes.append("The table of contents still carries the old ID.")

        # Step 5: write the new book. (It's built under a temporary name first,
        # so a half-finished book never shows up in your folder.)
        output = output_path_for(src)
        partial = output.with_name(output.name + ".part")
        try:
            with zipfile.ZipFile(partial, "w") as new_book:
                mimetype = book.read("mimetype") if "mimetype" in names else b"application/epub+zip"
                new_book.writestr(zipfile.ZipInfo("mimetype"), mimetype, compress_type=zipfile.ZIP_STORED)
                for info in book.infolist():
                    if info.filename == "mimetype":
                        continue
                    copy = zipfile.ZipInfo(info.filename, date_time=info.date_time)
                    copy.compress_type = info.compress_type
                    copy.external_attr = info.external_attr
                    new_book.writestr(copy, replacements.get(info.filename, book.read(info.filename)))
                new_book.writestr(css_path, _stylesheet().encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            os.replace(partial, output)
        finally:
            if partial.exists():
                partial.unlink()

    report.output = output
    if report.chapters_changed == 0:
        report.notes.append("No paragraphs needed new lines, so the new book reads the same as the old one.")
    return report


# ===========================================================================
# Part 5: Talking with the person at the keyboard
#
# Run it with a book (or a folder) after the command,
# or run it with nothing at all, and it asks you which book.
# Quick side note: when you drag a file into Terminal,
# macOS types out the file's location for you.
# ===========================================================================


def parse_dragged_paths(line: str) -> list[Path]:
    r"""Turn what Terminal typed (after a drag and drop) back into real paths.

    Terminal puts a backslash in front of spaces and apostrophes, so
    "St. Augustine's.epub" shows up as St.\ Augustine\'s.epub.
    """
    line = line.strip()
    if not line:
        return []
    if Path(line).expanduser().exists():
        return [Path(line).expanduser()]
    try:
        parts = shlex.split(line)
    except ValueError:
        parts = [line]
    return [Path(part).expanduser() for part in parts]


def collect_books(paths: list[Path]) -> list[Path]:
    """Every book to convert. A folder means every EPUB sitting right inside it.

    Books that have already been through Line by Line get skipped, so running
    it twice never makes a "(Line by Line) (Line by Line)" book.
    """
    books: list[Path] = []
    for path in paths:
        if path.is_dir():
            books.extend(
                sorted(
                    item
                    for item in path.iterdir()
                    if item.is_file()
                    and item.suffix.lower() == ".epub"
                    and not item.stem.endswith(OUTPUT_SUFFIX)
                )
            )
        else:
            books.append(path)
    return books


def _ask_for_books() -> list[Path]:
    print("Which book?")
    print("Drag a book or a folder into this window.")
    print("Then press Return.")
    print()
    try:
        return parse_dragged_paths(input("> "))
    except (EOFError, KeyboardInterrupt):
        print()
        return []


def _convert_and_tell(book: Path) -> bool:
    """Convert one book and say how it went. True if it worked."""
    print()
    print(book.name)
    if book.suffix.lower() == ".pdf":
        print("  PDFs aren't ready yet.")
        print("  EPUBs only, for the time being.")
        return False
    if book.stem.endswith(OUTPUT_SUFFIX):
        print("  This one has already been through Line by Line.")
        return False
    try:
        report = transform_epub(book)
    except SetAside as reason:
        print("  Set aside.")
        print(f"  {reason}")
        return False
    except Exception as problem:  # a book built in a way nobody planned for
        print("  Set aside.")
        print("  Something unexpected came up with this book.")
        print(f"  The details, in computer words: {type(problem).__name__}: {problem}")
        return False

    print("  Done.")
    print(f"  New book: {report.output.name}")
    print("  It's in the same folder as the original.")
    print(f"  Chapters changed: {report.chapters_changed}")
    print(f"  Paragraphs turned into stanzas: {report.blocks_changed}")
    for chapter in report.left_alone:
        print(f"  Left alone: {chapter}")
    for note in report.notes:
        print(f"  Note: {note}")
    return True


def main(argv: list[str] | None = None) -> int:
    """Run Line by Line. Hands back 0 when every book worked, and 1 otherwise."""
    args = sys.argv[1:] if argv is None else argv
    print("Line by Line")
    print()
    paths = [Path(arg).expanduser() for arg in args] if args else _ask_for_books()
    if not paths:
        print("No book was given, so there's nothing to do.")
        return 1

    books = collect_books(paths)
    if not books:
        print("I didn't find any EPUB books there.")
        return 1

    results = [_convert_and_tell(book) for book in books]
    print()
    if all(results):
        print("All done.")
        return 0
    print(f"Finished {sum(results)} of {len(results)}.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
