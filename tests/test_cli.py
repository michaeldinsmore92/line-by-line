"""Tests for the part you actually talk to: the prompt and the folder handling."""

from pathlib import Path

from line_by_line import collect_books, main, parse_dragged_paths


def test_parse_dragged_path_with_escapes():
    line = r"/Users/me/Books/St.\ Augustine\'s\ Confessions.epub "
    assert parse_dragged_paths(line) == [Path("/Users/me/Books/St. Augustine's Confessions.epub")]


def test_parse_two_quoted_paths():
    assert parse_dragged_paths("'/a b.epub' '/c.epub'") == [Path("/a b.epub"), Path("/c.epub")]


def test_collect_skips_outputs(tmp_path):
    (tmp_path / "A.epub").write_bytes(b"x")
    (tmp_path / "A (Line by Line).epub").write_bytes(b"x")
    (tmp_path / "notes.txt").write_text("x")
    assert collect_books([tmp_path]) == [tmp_path / "A.epub"]


def test_main_converts_a_book(tmp_path, make_epub, sample_chapter, capsys):
    src = make_epub(tmp_path, {"ch1.xhtml": sample_chapter})
    assert main([str(src)]) == 0
    assert (tmp_path / "book (Line by Line).epub").exists()
    assert "Line by Line" in capsys.readouterr().out


def test_main_reports_a_missing_file(tmp_path, capsys):
    assert main([str(tmp_path / "nope.epub")]) == 1
    assert "couldn't find" in capsys.readouterr().out


def test_main_explains_a_damaged_book_instead_of_crashing(tmp_path, make_epub, sample_chapter, capsys):
    import zipfile
    src = make_epub(tmp_path, {"ch1.xhtml": sample_chapter})
    damaged = tmp_path / "damaged.epub"
    with zipfile.ZipFile(src) as old, zipfile.ZipFile(damaged, "w") as new:
        for info in old.infolist():
            data = old.read(info.filename)
            if info.filename == "OEBPS/content.opf":
                data = data[: len(data) // 2]
            new.writestr(info, data)
    assert main([str(damaged)]) == 1
    out = capsys.readouterr().out
    assert "Set aside." in out and "Traceback" not in out
