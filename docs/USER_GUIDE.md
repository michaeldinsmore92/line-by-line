# Read Your Books Line by Line on Your Own Mac

A printable guide to Line by Line, by Michael Dinsmore.

Line by Line takes an EPUB and hands you back the same book, laid out one sentence per line. Every paragraph becomes a stanza, and the lines take turns in color, so your eyes never lose their place. Not one of the author's words changes.

This guide walks through setting it up, laying out your first book, and reading it. It ends with what to do if something goes wrong.

![The same page of Orthodoxy by G. K. Chesterton, before and after Line by Line](../images/before-and-after.png)

## The chart

| FROM | TO | TIME | BRING |
|---|---|---|---|
| An EPUB book on your Mac | A new copy of that book, laid out line by line, right next to the original | About 5 minutes to set up. After that, a few seconds per book. | A Mac with Python 3.9 or newer, an internet connection for the first setup, and an EPUB without copy protection |

## Plain talk

*EPUB* is the most common kind of ebook file. Inside, it's actually a zip file full of small web pages, one for each chapter.

*Terminal* is the Mac app where you type commands. It lives in Applications, inside the Utilities folder.

*Launcher* is the file you double-click to start the app. Here, it's `Line by Line.command`.

*Copy protection* (sometimes called DRM) is a lock some stores put on the books they sell. Line by Line doesn't take it off, so it sets those books aside.

## Set it up (one time)

### Waypoint 1: Go to github.com/michaeldinsmore92/line-by-line

**Reached when:** you can see the Line by Line page, with the cover picture.

### Waypoint 2: Click the green Code button near the top of the page

**Reached when:** a small menu opens.

### Waypoint 3: Click Download ZIP

**Reached when:** `line-by-line-main` shows up in your Downloads folder.

### Waypoint 4: Move the `line-by-line-main` folder into your Documents folder

If it's still a zip file, double-click it first to unzip it.

**Reached when:** you can see `Line by Line.command`, `line_by_line.py`, and `README.md` inside it.

### Waypoint 5: Open Terminal

**Reached when:** a Terminal window is open and waiting.

### Waypoint 6: Type `bash` and a space

**Reached when:** you see `bash ` in the window, with the cursor after the space.

### Waypoint 7: Drag `Line by Line.command` into the Terminal window

**Reached when:** the launcher's location shows up after `bash`.

### Waypoint 8: Press Return

The first run sets up a private Python space for the app and installs the one helper it needs (`lxml`). It takes about a minute, and it only happens once.

**Reached when:** Terminal says "Setup is done." and asks "Which book?"

From here on, a double-click on the launcher is all it takes.

## Lay out a book

### Waypoint 1: Double-click `Line by Line.command`

**Reached when:** Terminal opens and asks "Which book?"

### Waypoint 2: Drag a book into the Terminal window

A whole folder works too. It lays out every EPUB sitting right inside that folder.

**Reached when:** the book's location shows up in the window.

### Waypoint 3: Press Return

**Reached when:** Terminal says "Done." and names the new book.

### Waypoint 4: Press Return once more to close the window

**Reached when:** the app has finished, and you can close the window.

## Read it

### Waypoint 1: Open the folder your book came from

The new book sits right next to the original, with "(Line by Line)" at the end of its name.

**Reached when:** you can see both books side by side.

### Waypoint 2: Double-click the new book

**Reached when:** it opens in Apple Books, one sentence per line.

The colors work on light pages and dark pages, including Apple Books' dark themes.

![Two pages of Orthodoxy on dark pages, with the lines taking turns in white, red, and blue](../images/dark-pages.png)

Reading in calibre instead? The colors work in calibre's viewer too, as long as "Override all book colors" (in the viewer's preferences, under Colors) is set to Never.

## If something goes wrong

| What you see | What it means | What to do |
|---|---|---|
| A box asks to install the command line developer tools | The Python that comes with macOS needs Apple's free developer tools first | Click Install, wait for it to finish, then go back to Waypoint 5 of the setup |
| macOS won't open `Line by Line.command` on a double-click | The launcher hasn't had its first run yet | Do Waypoints 5 to 8 of the setup, which run it once with `bash` |
| "I couldn't find Python 3 on this Mac." | Python 3 isn't installed | Install it from [python.org](https://www.python.org/downloads/macos/), then do the setup again |
| "Setup couldn't install its one helper (lxml)." | The download during setup didn't finish | Check the internet connection, then do the setup again |
| "This book is copy-protected, so I left it alone." | The book has copy protection | Use a copy without it. Public-domain books, like the ones from [Standard Ebooks](https://standardebooks.org/), come without it |
| "PDFs aren't ready yet." | Line by Line only reads EPUBs for now | Look for an EPUB edition of the same book |
| "Left alone:" and a chapter name, then "(the words didn't match, so I kept the original)" | That one chapter kept its original layout, so nothing in it could change | The rest of the book is fine. If you'd like, open an issue on GitHub with the book's title |
| "This one has already been through Line by Line." | The book you dragged in is already laid out | Open it and enjoy the read |
| The colors don't show in calibre | calibre is using its own colors | In the viewer's preferences, under Colors, set "Override all book colors" to Never |
| The text sits close to the top in Apple Books | Apple Books decides for itself where the text starts on each page | Try full screen, or the spacing under the AA button |

## Change the settings

Open `line_by_line.py` in any text editor. Near the top are these lines:

```
MIN_LINE_WORDS = 4
MAX_LINE_WORDS = 10
LINE_COLORS = True
LINE_COLOR_TURNS = [
    ("red", "#B3261E", "#FF6B5E"),
    ("blue", "#1F5FAD", "#8CC8F2"),
]
```

- Make the word numbers smaller for shorter lines, or bigger for longer ones.
- Set `LINE_COLORS = False` for plain one-color text.
- In `LINE_COLOR_TURNS`, each row is one color: its name, its shade for light pages, and its shade for dark pages.

Save the file, then lay out your book again. The new copy simply replaces the old one... no need to delete anything first.

## Logbook

Last checked: December 12, 2026 (version 1.3.1).

Checked against: every message in `line_by_line.py` and `Line by Line.command`, the 46 tests on Python 3.9 through 3.14, and a full run on G. K. Chesterton's *Orthodoxy* (1908), the sample book in the `examples` folder.

Found a step that doesn't match what you see? Open an issue on [the Line by Line page](https://github.com/michaeldinsmore92/line-by-line/issues) and say which waypoint.
