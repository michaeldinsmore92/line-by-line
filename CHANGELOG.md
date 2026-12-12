# Changelog

Every version of Line by Line, newest first.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the version numbers follow [Semantic Versioning](https://semver.org/).

## [1.3.1] - 2026-12-12

### Changed

- The app has a new name, Line by Line. New books now end in "(Line by Line)".
- The tests now run on GitHub every time something new lands, on Python 3.9 through 3.14.

## [1.3.0] - 2026-12-12

### Added

- Lines take turns in three colors: your reading app's own text color, then red, then blue. Each color has its own shade for light pages and for dark pages.
- Apple Books keeps the colors in its dark themes.

### Fixed

- Paragraphs marked as poetry in the book's code keep the poet's own lines.
- A book with a damaged list of pages gets set aside with a plain message, instead of stopping the app.
- The launcher notices a first setup that didn't finish, and finishes it.

## [1.2.0] - 2026-12-12

### Added

- Lines take turns in two colors.
- Room at the top and bottom of every page, in the reading apps that allow it.
- Three or more short paragraphs in a row, all styled the same way, are read as a poem and left alone.

### Changed

- No line ends on a word that leans into the next one, like "of," "the," or "to."
- Roomier space between lines, a gap after each stanza, and stanzas kept whole on a page whenever they fit.

## [1.1.0] - 2026-12-12

### Changed

- Every line aims for 4 to 10 words. A longer line breaks at its strongest natural pause, in a set order.
- No piece cut from inside a sentence is shorter than 4 words.

### Fixed

- No more stray spaces at the start of a line.

## [1.0.0] - 2026-12-12

### Added

- Every sentence gets its own line, and every paragraph becomes a stanza.
- Every character is checked against the original before a chapter is saved.
- Copy-protected books are set aside, with the reason in plain words.
- Books with scrambled fonts keep their fonts working in the new copy.
- A double-click launcher for the Mac that sets itself up on the first run.

