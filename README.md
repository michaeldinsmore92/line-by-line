# Line by Line

Books laid out for autistic and neurodivergent readers.

![Line by Line: books laid out for autistic and neurodivergent readers](images/cover.png)

I read best when every sentence has its own line... like the lyric booklet that used to come in a CD case. So I built a tool that does exactly that to an EPUB.

Every sentence gets its own line.\
Every paragraph becomes a stanza.\
The lines take turns in color, so your eyes never lose their place.\
And not one of the author's words changes.

Here's a passage from the Baltimore Catechism (1885), before and after.

Before:

> Why did God make you? God made me to know Him, to love Him, and to serve Him in this world, and to be happy with Him forever in the next.

After:

```
Why did God make you?
God made me to know Him, to love Him,
and to serve Him in this world,
and to be happy with Him forever in the next.
```

And here's a real page, before and after.

![The same page of Orthodoxy by G. K. Chesterton, before and after Line by Line](images/before-and-after.png)

## Don't reading apps already do this?

Some come close. The tools I found show one sentence at a time, or color the text as you go, but only inside their own app or browser.

Line by Line changes the book file itself. The new book opens in Apple Books, calibre, or whatever you already read in.

It also never rewrites, shortens, or "simplifies" anything. Every word is still the author's.

## The chart

| FROM | TO | TIME | BRING |
|---|---|---|---|
| An EPUB book on your Mac | A new copy of that book, laid out line by line, right next to the original | About 5 minutes to set up. After that, a few seconds per book. | A Mac with Python 3.9 or newer, an internet connection for the first setup, and an EPUB without copy protection |

## Plain talk

*EPUB* is the most common kind of ebook file. Inside, it's actually a zip file full of small web pages, one for each chapter.

*Stanza* is a group of lines in a poem. Here, it's one paragraph, with each sentence on its own line.

*Terminal* is the Mac app where you type commands. It lives in Applications, inside the Utilities folder.

## Setting it up (one time)

### Waypoint 1: Click the green Code button near the top of this page

**Reached when:** a small menu opens.

### Waypoint 2: Click Download ZIP

**Reached when:** `line-by-line-main` shows up in your Downloads folder.

### Waypoint 3: Move the `line-by-line-main` folder into your Documents folder

If it's still a zip file, double-click it first to unzip it.

**Reached when:** you can see `Line by Line.command`, `line_by_line.py`, and `README.md` inside it.

### Waypoint 4: Open Terminal

**Reached when:** a Terminal window is open and waiting.

### Waypoint 5: Type `bash` and a space

**Reached when:** you see `bash ` in the window, with the cursor after the space.

### Waypoint 6: Drag `Line by Line.command` into the Terminal window

**Reached when:** the launcher's location shows up after `bash`.

### Waypoint 7: Press Return

The first run sets up a private Python space for the app and installs the one helper it needs (`lxml`). This only happens once.

**Reached when:** Terminal says "Setup is done." and asks "Which book?"

You can drag a book in right then, or close the window. Either way, setup is finished.

## Using it (every time after that)

### Waypoint 1: Double-click `Line by Line.command`

**Reached when:** Terminal opens and asks "Which book?"

### Waypoint 2: Drag a book into the Terminal window

A whole folder works too. It lays out every EPUB sitting right inside that folder.

**Reached when:** the book's location shows up in the window.

### Waypoint 3: Press Return

**Reached when:** Terminal says "Done." and names the new book.

### Waypoint 4: Open the new book

It sits right next to the original, with "(Line by Line)" at the end of its name.

**Reached when:** you're reading one sentence per line.

Rather type it out? From inside the folder:

```
.venv/bin/python line_by_line.py "Introduction to the Devout Life.epub"
```

Prefer a printed guide? [Read Your Books Line by Line on Your Own Mac](docs/Line_by_Line_User_Guide.pdf) has the same steps, plus what to do if something goes wrong.

## Want to see it first?

The `examples` folder has G. K. Chesterton's *Orthodoxy* (1908), already laid out line by line. It comes from the [Standard Ebooks edition](https://standardebooks.org/ebooks/g-k-chesterton/orthodoxy), which is in the public domain. (It's my converted copy, so any oddities in it are mine, not theirs.)

## The rules it follows

- Every sentence gets its own line.
- Every paragraph becomes a stanza, with a gap after it.
- Every line aims for 4 to 10 words.
- A longer line breaks at its strongest natural pause, in this order: semicolons, colons, and dashes; commas right before "and," "but," or "or"; any other comma; joining words like "which," "because," or "that"; and last, small words like "of," "in," or "with."
- No piece cut from inside a sentence is shorter than 4 words. A whole short sentence, like "They do.", still gets its own line.
- If a line has nowhere good to break, it stays a little long rather than breaking mid-phrase.
- No line ends on a small word that leans into the next one, like "of," "the," or "to."
- Names like "St. Thomas," "Fr. Faber," and "G. K. Chesterton" stay whole.
- Poetry keeps the poet's own lines. That includes poems that already have line breaks, poems marked as poetry in the book's code, and poems written as one short paragraph per verse line.
- Headings, tables, lists, and code stay as they are.
- Footnotes, links, pictures, and page markers all stay.
- The original book is never touched. The new one is a separate file with its own title and its own ID (the code reading apps use to tell books apart), so your app won't mix the two up.

## Colored lines

The lines take turns in three colors: your reading app's own text color (white on dark pages, black on light ones), then red, then blue. Each color has a deeper shade for light pages and a brighter shade for dark pages.

Your eyes always know which line they're on, even when a long line wraps on a small screen.

![Two pages of Orthodoxy on dark pages, with the lines taking turns in white, red, and blue](images/dark-pages.png)

It works in Apple Books, including its dark themes. It also works in calibre's viewer, as long as "Override all book colors" (in the viewer's preferences, under Colors) is set to Never.

## A clean page

- Roomier space between lines.
- Each stanza stays whole on one page whenever it fits. That can leave some space at the bottom of a page, and the book ends up with more pages. That's on purpose.
- Room at the top and bottom of every page, in the reading apps that allow it.

Quick side note about Apple Books on a Mac: it decides for itself where the text starts at the top of each page. I tested four different ways of adding room from inside the book, and Books looked exactly the same with all four. If the top feels tight there, Books' own settings are the way to go. Full screen helps, and so does the spacing under the AA button.

## Changing the settings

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
- In `LINE_COLOR_TURNS`, each row is one color: its name, its shade for light pages, and its shade for dark pages. Add a row, take one out, or change the order to change the pattern.

Save the file, then run your book again. The new copy simply replaces the old one.

## How do I know it didn't change any words?

Before it saves a chapter, it lines up every character of the new chapter against the original, from the first letter to the last. Line breaks and colors aren't characters, so the only thing allowed to change is the layout.

If even one character doesn't match, that chapter stays exactly as it was, and Terminal tells you which one.

## What it won't do (yet)

- PDFs. EPUBs only, for now.
- Copy-protected books. It sets those aside and tells you why.
- Rewrite anything. Every word stays the author's... that's the whole point.

## Running the tests

```
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

The same tests run on GitHub every time something new lands here, on Python 3.9 through 3.14.

## Logbook

Last checked: December 12, 2026 (version 1.3.1).

Checked against:

- The 46 tests in `tests/`, on Python 3.9, 3.10, 3.11, 3.12, 3.13, and 3.14.
- A full run on *Orthodoxy* (the sample in `examples`). Every character in all 13 changed chapters matched the original. That's 8,696 lines, the typical line is 7 words long, and 92 percent of lines land in the 4 to 10 word range.
- Apple Books on my own Mac, with my own books.

Found a book it trips over? Open an issue with the book's title and what you saw on the page.
