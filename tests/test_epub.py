"""Tests for reading a whole EPUB and writing the new one right next to it."""

import hashlib
import zipfile

import pytest

from line_by_line import CSS_NAME, SetAside, output_path_for, transform_epub


def test_output_name(tmp_path):
    assert output_path_for(tmp_path / "Orthodoxy.epub").name == "Orthodoxy (Line by Line).epub"


def test_new_book_is_made_and_original_untouched(tmp_path, make_epub, sample_chapter):
    src = make_epub(tmp_path, {"ch1.xhtml": sample_chapter})
    before = hashlib.sha256(src.read_bytes()).hexdigest()
    report = transform_epub(src)
    assert hashlib.sha256(src.read_bytes()).hexdigest() == before
    with zipfile.ZipFile(report.output) as z:
        first = z.infolist()[0]
        assert first.filename == "mimetype" and first.compress_type == zipfile.ZIP_STORED
        opf = z.read("OEBPS/content.opf").decode()
        assert "Test Book (Line by Line)" in opf
        assert "12345678-1234-5678-1234-567812345678" not in opf
        assert CSS_NAME in opf and f"OEBPS/{CSS_NAME}" in z.namelist()
        assert b"<br/>" in z.read("OEBPS/ch1.xhtml")
    assert report.chapters_changed == 1


def test_copy_protected_book_is_set_aside(tmp_path, make_epub, sample_chapter):
    enc = (
        b'<encryption xmlns="urn:oasis:names:tc:opendocument:xmlns:container" '
        b'xmlns:enc="http://www.w3.org/2001/04/xmlenc#"><enc:EncryptedData>'
        b'<enc:EncryptionMethod Algorithm="http://www.w3.org/2001/04/xmlenc#aes128-cbc"/>'
        b'<enc:CipherData><enc:CipherReference URI="OEBPS/ch1.xhtml"/></enc:CipherData>'
        b"</enc:EncryptedData></encryption>"
    )
    src = make_epub(tmp_path, {"ch1.xhtml": sample_chapter}, encryption=enc)
    with pytest.raises(SetAside):
        transform_epub(src)
    assert not output_path_for(src).exists()


def test_obfuscated_font_is_rekeyed(tmp_path, make_epub, sample_chapter, idpf_obfuscate):
    font = bytes(range(256)) * 8
    old_id = "urn:uuid:12345678-1234-5678-1234-567812345678"
    src = make_epub(
        tmp_path,
        {"ch1.xhtml": sample_chapter},
        fonts={"f.otf": idpf_obfuscate(font, old_id)},
        font_obfuscation="idpf",
    )
    report = transform_epub(src)
    with zipfile.ZipFile(report.output) as z:
        assert idpf_obfuscate(z.read("OEBPS/f.otf"), report.new_identifier) == font


def test_broken_chapter_is_left_alone(tmp_path, make_epub, sample_chapter):
    broken = b"<html><body><p>Not closed. Still here.</body></html>"
    src = make_epub(tmp_path, {"ch1.xhtml": sample_chapter, "ch2.xhtml": broken})
    report = transform_epub(src)
    with zipfile.ZipFile(report.output) as z:
        assert z.read("OEBPS/ch2.xhtml") == broken
    assert "ch2.xhtml" in " ".join(report.left_alone)
    assert report.chapters_changed == 1


def test_epub2_ncx_uid_matches_new_identifier(tmp_path, make_epub, sample_chapter):
    src = make_epub(tmp_path, {"ch1.xhtml": sample_chapter}, version="2.0")
    report = transform_epub(src)
    with zipfile.ZipFile(report.output) as z:
        assert report.new_identifier in z.read("OEBPS/toc.ncx").decode()


def test_every_page_gets_room_at_the_top_and_stanzas_stay_whole(tmp_path, make_epub, sample_chapter):
    report = transform_epub(make_epub(tmp_path, {"ch1.xhtml": sample_chapter}))
    with zipfile.ZipFile(report.output) as z:
        css = z.read(f"OEBPS/{CSS_NAME}").decode()
    assert "padding-top" in css and "box-decoration-break: clone" in css
    assert "break-inside: avoid" in css and "line-height" in css
    assert "prefers-color-scheme: dark" in css
    assert ".lbl-b" in css and ".lbl-c" in css
    assert "#B3261E" in css and "#1F5FAD" in css
