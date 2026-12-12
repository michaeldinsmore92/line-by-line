"""Tests for finding where each line should break.

Every break position is the first letter of the next line, so any spaces
stay at the end of the line before (where nobody can see them).
"""

from line_by_line import (
    MAX_LINE_WORDS,
    MIN_LINE_WORDS,
    find_pause_breaks,
    find_sentence_breaks,
    line_break_offsets,
)


def lines_of(text):
    edges = [0, *line_break_offsets(text), len(text)]
    return [text[a:b].strip() for a, b in zip(edges, edges[1:])]


def test_two_sentences():
    assert find_sentence_breaks("God made me. He loves me.") == [13]


def test_saints_and_priests_stay_whole():
    t = "We read St. Thomas and Fr. Faber today. Then we prayed."
    assert find_sentence_breaks(t) == [t.index("Then")]


def test_initials_stay_whole():
    assert find_sentence_breaks("G. K. Chesterton wrote it. It is good.") == [27]


def test_lowercase_after_period_is_not_a_break():
    assert find_sentence_breaks("He said etc. and left.") == []


def test_closing_quote_and_question():
    t = "\u201cWhy?\u201d he asked. \u201cBecause.\u201d"
    assert find_sentence_breaks(t) == [t.index("\u201cBecause")]


def test_number_abbreviation_only_before_a_number():
    assert find_sentence_breaks("See No. 5 below. Then go.") == [17]
    assert find_sentence_breaks("He said No. Then he left.") == [12]


def test_unbreakable_space_stays_on_the_line_before():
    t = "One two.\u00a0 Three four."
    assert find_sentence_breaks(t) == [t.index("Three")]


def test_short_line_never_splits():
    t = "Hobbits are a merry folk; they dress in green."
    assert len(t.split()) <= MAX_LINE_WORDS
    assert find_pause_breaks(t, 0, len(t)) == []


def test_strongest_pause_wins():
    t = "Hobbits have always been a merry little folk; they dress in bright yellow, and green."
    assert t.index("they") in find_pause_breaks(t, 0, len(t))


def test_catechism_example():
    t = ("God made me to know Him, to love Him, and to serve Him in this world, "
         "and to be happy with Him forever in the next.")
    assert lines_of(t) == [
        "God made me to know Him, to love Him,",
        "and to serve Him in this world,",
        "and to be happy with Him forever in the next.",
    ]


def test_every_line_fits_when_there_are_pauses():
    t = ("They loved peace, and quiet, and good tilled earth, and they were shy of the "
         "Big Folk, as they call us, and now they avoid us with dismay and are hard to find.")
    for line in lines_of(t):
        assert len(line.split()) <= MAX_LINE_WORDS, line
        assert len(line.split()) >= MIN_LINE_WORDS, line


def test_no_punctuation_falls_back_to_joining_words():
    t = "The beginning of the story lies far back in the old days that are now lost and forgotten."
    lines = lines_of(t)
    assert len(lines) >= 2
    assert all(len(line.split()) <= MAX_LINE_WORDS for line in lines)
    assert "that are now lost and forgotten." in lines


def test_a_line_with_nowhere_to_break_stays_whole():
    t = ("Supercalifragilistic antidisestablishmentarianism floccinaucinihilipilification "
         "pneumonoultramicroscopic hippopotomonstrosesquippedaliophobia incomprehensibilities "
         "uncharacteristically counterrevolutionaries electroencephalographically "
         "psychophysicotherapeutics spectrophotofluorometrically thyroparathyroidectomized.")
    assert len(t.split()) > MAX_LINE_WORDS
    assert find_pause_breaks(t, 0, len(t)) == []


def test_em_dash_break_goes_after_the_dash():
    t = ("He walked the whole long road from the village to the old abbey"
         "\u2014and there he found the monks at prayer.")
    assert t.index("\u2014") + 1 in find_pause_breaks(t, 0, len(t))


def test_line_break_offsets_merges_and_sorts():
    t = ("Short one. Hobbits have always been a merry little folk; "
         "they dress in bright yellow, and green.")
    offsets = line_break_offsets(t)
    assert offsets == sorted(offsets)
    assert 11 in offsets and t.index("they") in offsets


def test_no_choppy_fragments():
    t = ("If he were really so clever as all that, then he ought to be a mere common "
         "millionaire; for a man of his mental activity could invent a sophistry every six minutes.")
    for line in lines_of(t):
        assert len(line.split()) >= MIN_LINE_WORDS, line


def test_the_range_is_four_to_ten_words():
    assert (MIN_LINE_WORDS, MAX_LINE_WORDS) == (4, 10)


def test_never_ends_a_line_on_a_small_word():
    t = ("It was an adventure which later involved every one of the Hobbits in the great "
         "events of that Age that are here related.")
    for line in lines_of(t)[:-1]:
        assert line.split()[-1] not in {"a", "an", "the", "of", "to", "in", "that"}, line


def test_to_stays_with_its_verb():
    t = "The old monks of the quiet abbey did not ever wish to meet the noisy travellers on the road."
    assert not any(line.startswith("to ") for line in lines_of(t))
