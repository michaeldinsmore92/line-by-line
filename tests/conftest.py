"""Little helpers that build tiny test books on the fly."""

import hashlib
import zipfile

import pytest

CONTAINER = (
    b'<?xml version="1.0"?>\n'
    b'<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
    b'<rootfiles><rootfile full-path="OEBPS/content.opf" '
    b'media-type="application/oebps-package+xml"/></rootfiles></container>'
)

NAV = (
    b'<?xml version="1.0" encoding="utf-8"?>\n'
    b'<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
    b'<head><title>Contents</title></head><body><nav epub:type="toc"><ol>'
    b'<li><a href="ch1.xhtml">One</a></li></ol></nav></body></html>'
)


def _idpf_obfuscate(data: bytes, identifier: str) -> bytes:
    key = hashlib.sha1("".join(identifier.split()).encode("utf-8")).digest()
    head = bytes(b ^ key[i % len(key)] for i, b in enumerate(data[:1040]))
    return head + data[1040:]


@pytest.fixture
def idpf_obfuscate():
    return _idpf_obfuscate


@pytest.fixture
def sample_chapter():
    return (
        b'<?xml version="1.0" encoding="utf-8"?>\n'
        b'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>One</title></head>'
        b"<body><p>God made me. He loves me.</p><p>Short.</p></body></html>"
    )


@pytest.fixture
def make_epub():
    def build(
        tmp_path,
        chapters,
        *,
        title="Test Book",
        identifier="urn:uuid:12345678-1234-5678-1234-567812345678",
        encryption=None,
        fonts=None,
        font_obfuscation=None,
        version="3.0",
    ):
        fonts = fonts or {}
        epub3 = version.startswith("3")
        items, spine = [], []
        if epub3:
            items.append('<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>')
        else:
            items.append('<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>')
        for number, name in enumerate(chapters, start=1):
            items.append(f'<item id="c{number}" href="{name}" media-type="application/xhtml+xml"/>')
            spine.append(f'<itemref idref="c{number}"/>')
        for number, name in enumerate(fonts, start=1):
            items.append(f'<item id="f{number}" href="{name}" media-type="font/otf"/>')
        modified = '<meta property="dcterms:modified">2020-01-01T00:00:00Z</meta>' if epub3 else ""
        toc = "" if epub3 else ' toc="ncx"'
        opf = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            f'<package xmlns="http://www.idpf.org/2007/opf" version="{version}" unique-identifier="bookid">'
            '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
            f'<dc:identifier id="bookid">{identifier}</dc:identifier>'
            f"<dc:title>{title}</dc:title><dc:language>en</dc:language>{modified}</metadata>"
            f'<manifest>{"".join(items)}</manifest><spine{toc}>{"".join(spine)}</spine></package>'
        ).encode()

        if font_obfuscation == "idpf":
            entries = "".join(
                '<enc:EncryptedData><enc:EncryptionMethod Algorithm="http://www.idpf.org/2008/embedding"/>'
                f'<enc:CipherData><enc:CipherReference URI="OEBPS/{name}"/></enc:CipherData></enc:EncryptedData>'
                for name in fonts
            )
            encryption = (
                '<encryption xmlns="urn:oasis:names:tc:opendocument:xmlns:container" '
                f'xmlns:enc="http://www.w3.org/2001/04/xmlenc#">{entries}</encryption>'
            ).encode()

        path = tmp_path / "book.epub"
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
            z.writestr("META-INF/container.xml", CONTAINER, compress_type=zipfile.ZIP_DEFLATED)
            if encryption:
                z.writestr("META-INF/encryption.xml", encryption, compress_type=zipfile.ZIP_DEFLATED)
            z.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)
            if epub3:
                z.writestr("OEBPS/nav.xhtml", NAV, compress_type=zipfile.ZIP_DEFLATED)
            else:
                ncx = (
                    '<?xml version="1.0" encoding="utf-8"?>\n'
                    '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head>'
                    f'<meta name="dtb:uid" content="{identifier}"/></head>'
                    "<docTitle><text>T</text></docTitle><navMap/></ncx>"
                )
                z.writestr("OEBPS/toc.ncx", ncx, compress_type=zipfile.ZIP_DEFLATED)
            for name, data in chapters.items():
                z.writestr(f"OEBPS/{name}", data, compress_type=zipfile.ZIP_DEFLATED)
            for name, data in fonts.items():
                z.writestr(f"OEBPS/{name}", data, compress_type=zipfile.ZIP_DEFLATED)
        return path

    return build
