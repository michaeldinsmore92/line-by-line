#!/bin/bash
# Line by Line launcher.
# Double-click this file to lay out an EPUB line by line.
# The very first run sets up a private Python space just for this app.
# That part takes about a minute, and it only happens once.

cd "$(dirname "$0")" || exit 1

finish() {
  echo
  read -r -p "Press Return to close this window." _
  exit "${1:-0}"
}

# If the private Python space is missing (or only half built), set it up.
if ! .venv/bin/python -c "import lxml" >/dev/null 2>&1; then
  rm -rf .venv
  echo "First run."
  echo "Setting up a private Python space for Line by Line."
  echo "This only happens once."
  echo

  if ! command -v python3 >/dev/null 2>&1; then
    echo "I couldn't find Python 3 on this Mac."
    echo "Install it from python.org, then try again."
    finish 1
  fi

  if ! python3 -m venv .venv; then
    echo "Setup didn't work."
    echo "The messages above say why."
    finish 1
  fi

  if ! .venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt; then
    echo "Setup couldn't install its one helper (lxml)."
    echo "Check the internet connection, then try again."
    rm -rf .venv
    finish 1
  fi

  # From here on, a double-click is all it takes.
  chmod +x "$0"
  xattr -d com.apple.quarantine "$0" 2>/dev/null

  echo "Setup is done."
  echo
fi

.venv/bin/python line_by_line.py "$@"
finish $?
