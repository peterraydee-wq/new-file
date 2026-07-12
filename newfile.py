#!/usr/bin/env python3
"""
newfile.py - a terminal text editor with a "new file" menu.

the ascii art at the top changes to match whichever file type is
currently selected in the menu (rendered in patorjk's "small slant"
font via pyfiglet). the menu is grouped under category headers (text &
docs, code, web, data & config, scripts, build files) and scrolls if it
runs past the screen. pick a type, choose a folder and filename, and it
drops you into a small in-terminal editor.

covers .txt .md .rst .adoc .tex .rtf .odt .ipynb, .c .h .cpp .hpp .cs
.java .py .go .rs .rb .php .lua .asm .swift .kt .scala .hs .jl .r .pl
.dart, .html .css .ts .js .jsx .tsx .vue .svelte, .json .yaml .toml .ini
.xml .csv .env .sql, .sh .bash .zsh .fish .ps1 .vbs .bat, and dockerfile
/ makefile. .odt and .ipynb get real export handling (valid zip/json
structure) instead of just being renamed plain text.

requirements:
    pip install pyfiglet --break-system-packages

  (native windows only, skip if you're in wsl):
    pip install windows-curses

colors are pulled from your terminal's normal ansi palette (default
background, standard green/yellow/etc) so it plays nicely with an
everforest-themed terminal without hardcoding anything.
"""

import curses
import os
import json
import zipfile
import xml.sax.saxutils as sx

try:
    import pyfiglet
    HAS_FIGLET = True
except ImportError:
    HAS_FIGLET = False


# ---------------------------------------------------------------------------
# file types shown in the menu. "ext" is what's rendered as ascii art
# (unless "art" overrides it - used for extensionless files like
# dockerfile/makefile), "label" is the menu row text, "default" is the
# pre-filled filename, "category" groups rows under a header.
#
# only plain-text-editable formats are listed here - things you can
# meaningfully type into a blank buffer. binary formats (images, audio,
# archives, compiled executables, etc.) aren't a fit for a text editor.
# ---------------------------------------------------------------------------
FILE_TYPES = [
    # -- text & docs --------------------------------------------------------
    {"ext": ".txt",   "label": "new .txt",   "default": "untitled.txt",   "kind": "plain text",           "category": "text & docs"},
    {"ext": ".md",    "label": "new .md",    "default": "untitled.md",    "kind": "markdown",             "category": "text & docs"},
    {"ext": ".rst",   "label": "new .rst",   "default": "untitled.rst",   "kind": "restructuredtext",      "category": "text & docs"},
    {"ext": ".adoc",  "label": "new .adoc",  "default": "untitled.adoc",  "kind": "asciidoc",              "category": "text & docs"},
    {"ext": ".tex",   "label": "new .tex",   "default": "untitled.tex",   "kind": "latex source",         "category": "text & docs"},
    {"ext": ".rtf",   "label": "new .rtf",   "default": "untitled.rtf",   "kind": "rich text format",     "category": "text & docs"},
    {"ext": ".odt",   "label": "new .odt",   "default": "untitled.odt",   "kind": "opendocument text",    "category": "text & docs"},
    {"ext": ".ipynb", "label": "new .ipynb", "default": "untitled.ipynb", "kind": "jupyter notebook",     "category": "text & docs"},

    # -- code -----------------------------------------------------------------
    {"ext": ".c",     "label": "new .c",     "default": "untitled.c",     "kind": "c source",             "category": "code"},
    {"ext": ".h",     "label": "new .h",     "default": "untitled.h",     "kind": "c/c++ header",         "category": "code"},
    {"ext": ".cpp",   "label": "new .cpp",   "default": "untitled.cpp",   "kind": "c++ source",           "category": "code"},
    {"ext": ".hpp",   "label": "new .hpp",   "default": "untitled.hpp",   "kind": "c++ header",           "category": "code"},
    {"ext": ".cs",    "label": "new .cs",    "default": "untitled.cs",    "kind": "c# source",            "category": "code"},
    {"ext": ".java",  "label": "new .java",  "default": "untitled.java",  "kind": "java source",          "category": "code"},
    {"ext": ".py",    "label": "new .py",    "default": "untitled.py",    "kind": "python",               "category": "code"},
    {"ext": ".go",    "label": "new .go",    "default": "untitled.go",    "kind": "go source",            "category": "code"},
    {"ext": ".rs",    "label": "new .rs",    "default": "untitled.rs",    "kind": "rust source",          "category": "code"},
    {"ext": ".rb",    "label": "new .rb",    "default": "untitled.rb",    "kind": "ruby script",          "category": "code"},
    {"ext": ".php",   "label": "new .php",   "default": "untitled.php",   "kind": "php script",           "category": "code"},
    {"ext": ".lua",   "label": "new .lua",   "default": "untitled.lua",   "kind": "lua script",           "category": "code"},
    {"ext": ".asm",   "label": "new .asm",   "default": "untitled.asm",   "kind": "assembly source",      "category": "code"},
    {"ext": ".swift", "label": "new .swift", "default": "untitled.swift", "kind": "swift source",         "category": "code"},
    {"ext": ".kt",    "label": "new .kt",    "default": "untitled.kt",    "kind": "kotlin source",        "category": "code"},
    {"ext": ".scala", "label": "new .scala", "default": "untitled.scala", "kind": "scala source",         "category": "code"},
    {"ext": ".hs",    "label": "new .hs",    "default": "untitled.hs",    "kind": "haskell source",       "category": "code"},
    {"ext": ".jl",    "label": "new .jl",    "default": "untitled.jl",    "kind": "julia source",         "category": "code"},
    {"ext": ".r",     "label": "new .r",     "default": "untitled.r",     "kind": "r script",             "category": "code"},
    {"ext": ".pl",    "label": "new .pl",    "default": "untitled.pl",    "kind": "perl script",          "category": "code"},
    {"ext": ".dart",  "label": "new .dart",  "default": "untitled.dart",  "kind": "dart source",          "category": "code"},

    # -- web --------------------------------------------------------------
    {"ext": ".html",   "label": "new .html",   "default": "untitled.html",   "kind": "html",              "category": "web"},
    {"ext": ".css",    "label": "new .css",    "default": "untitled.css",    "kind": "css",               "category": "web"},
    {"ext": ".ts",     "label": "new .ts",     "default": "untitled.ts",     "kind": "typescript",        "category": "web"},
    {"ext": ".js",     "label": "new .js",     "default": "untitled.js",     "kind": "javascript",        "category": "web"},
    {"ext": ".jsx",    "label": "new .jsx",    "default": "untitled.jsx",    "kind": "react jsx",         "category": "web"},
    {"ext": ".tsx",    "label": "new .tsx",    "default": "untitled.tsx",    "kind": "react tsx",         "category": "web"},
    {"ext": ".vue",    "label": "new .vue",    "default": "untitled.vue",    "kind": "vue component",     "category": "web"},
    {"ext": ".svelte", "label": "new .svelte", "default": "untitled.svelte", "kind": "svelte component",  "category": "web"},

    # -- data & config ----------------------------------------------------
    {"ext": ".json",  "label": "new .json",  "default": "untitled.json",  "kind": "json",                "category": "data & config"},
    {"ext": ".yaml",  "label": "new .yaml",  "default": "untitled.yaml",  "kind": "yaml",                "category": "data & config"},
    {"ext": ".toml",  "label": "new .toml",  "default": "untitled.toml",  "kind": "toml",                "category": "data & config"},
    {"ext": ".ini",   "label": "new .ini",   "default": "untitled.ini",   "kind": "ini config",          "category": "data & config"},
    {"ext": ".xml",   "label": "new .xml",   "default": "untitled.xml",   "kind": "xml",                 "category": "data & config"},
    {"ext": ".csv",   "label": "new .csv",   "default": "untitled.csv",   "kind": "csv data",            "category": "data & config"},
    {"ext": ".env",   "label": "new .env",   "default": ".env",           "kind": "environment vars",    "category": "data & config"},
    {"ext": ".sql",   "label": "new .sql",   "default": "untitled.sql",   "kind": "sql script",          "category": "data & config"},

    # -- scripts ------------------------------------------------------------
    {"ext": ".sh",   "label": "new .sh",   "default": "untitled.sh",   "kind": "shell script",           "category": "scripts"},
    {"ext": ".bash", "label": "new .bash", "default": "untitled.bash", "kind": "bash script",             "category": "scripts"},
    {"ext": ".zsh",  "label": "new .zsh",  "default": "untitled.zsh",  "kind": "zsh script",              "category": "scripts"},
    {"ext": ".fish", "label": "new .fish", "default": "untitled.fish", "kind": "fish script",             "category": "scripts"},
    {"ext": ".ps1",  "label": "new .ps1",  "default": "untitled.ps1",  "kind": "powershell",              "category": "scripts"},
    {"ext": ".vbs",  "label": "new .vbs",  "default": "untitled.vbs",  "kind": "vbscript",                "category": "scripts"},
    {"ext": ".bat",  "label": "new .bat",  "default": "untitled.bat",  "kind": "batch script",            "category": "scripts"},

    # -- build files (no extension - the filename itself is the format) ----
    {"ext": "", "art": "dockerfile", "label": "new dockerfile", "default": "Dockerfile", "kind": "docker build instructions", "category": "build files"},
    {"ext": "", "art": "makefile",   "label": "new makefile",   "default": "Makefile",   "kind": "make build instructions",   "category": "build files"},
]


def build_menu_rows(file_types):
    """flattens FILE_TYPES into a render order that interleaves category
    header rows (and a blank spacer before each, except the first) with
    the actual selectable items. returns the row list plus a lookup from
    a FILE_TYPES index to its row index, used to keep the menu scrolled
    to the current selection."""
    rows = []
    item_row_of = {}
    last_category = None
    for i, ft in enumerate(file_types):
        category = ft.get("category", "")
        if category != last_category:
            if rows:
                rows.append(("blank", None))
            rows.append(("header", category))
            last_category = category
        rows.append(("item", i))
        item_row_of[i] = len(rows) - 1
    return rows, item_row_of


MENU_ROWS, ITEM_ROW_OF = build_menu_rows(FILE_TYPES)
MENU_LABEL_WIDTH = max(len(ft["label"]) for ft in FILE_TYPES) + 2


# ---------------------------------------------------------------------------
# ascii art
# ---------------------------------------------------------------------------
def get_art(text):
    """render text in patorjk's 'small slant' font. falls back to a plain
    boxed label if pyfiglet isn't installed. an empty string (used for
    extensionless entries with no meaningful blank-art case) is guarded
    against upstream by always passing ft.get('art', ft['ext']) or similar,
    never a raw empty extension."""
    if HAS_FIGLET:
        fig = pyfiglet.Figlet(font="smslant")
        art = fig.renderText(text).rstrip("\n")
        return art.split("\n")
    # fallback banner, still lowercase, still on-theme
    pad = " " * 2
    bar = "-" * (len(text) + 4)
    return [bar, f"|{pad}{text}{pad}|", bar]


# ---------------------------------------------------------------------------
# color setup - uses the terminal's own ansi palette, no hardcoded rgb,
# so an everforest-themed terminal just works.
# ---------------------------------------------------------------------------
def init_colors():
    curses.curs_set(0)
    if not curses.has_colors():
        return
    curses.start_color()
    try:
        curses.use_default_colors()
        bg = -1
    except curses.error:
        bg = curses.COLOR_BLACK
    curses.init_pair(1, curses.COLOR_GREEN, bg)   # art / accents
    curses.init_pair(2, curses.COLOR_YELLOW, bg)  # selected row
    curses.init_pair(3, curses.COLOR_WHITE, bg)   # normal text
    curses.init_pair(4, curses.COLOR_CYAN, bg)    # help / status text
    curses.init_pair(5, curses.COLOR_RED, bg)     # warnings


def paint_background(win):
    """explicitly set the window's background to the default-bg pair so
    every cell (including ones we never write to) matches, instead of
    silently sitting on curses' unstyled pair 0. this is what actually
    gets rid of the mismatched border around the edges."""
    try:
        win.bkgd(" ", curses.color_pair(3))
    except curses.error:
        pass


def safe_addstr(win, y, x, s, attr=0):
    """addstr that just clips instead of crashing when it runs off screen.

    only trims to width, not width-1 - the old version shaved a column
    off every line to dodge curses' bottom-right-corner quirk, which
    left an unpainted strip down the right edge of the screen. the
    try/except below already covers that one corner case, so there's
    no need to sacrifice the whole column for it.
    """
    h, w = win.getmaxyx()
    if y < 0 or y >= h or x >= w:
        return
    s = s[: max(0, w - x)]
    if s:
        try:
            win.addstr(y, x, s, attr)
        except curses.error:
            pass


# ---------------------------------------------------------------------------
# menu screen
# ---------------------------------------------------------------------------
def draw_menu(stdscr, selected, list_top):
    """returns the (possibly adjusted) list_top so the caller can keep
    it across frames - same pattern as the editor's scroll offset."""
    paint_background(stdscr)
    stdscr.erase()
    h, w = stdscr.getmaxyx()

    ft = FILE_TYPES[selected]
    art_text = ft.get("art", ft["ext"])
    art_lines = get_art(art_text)
    art_attr = curses.color_pair(1) | curses.A_BOLD
    start_y = 1
    for i, line in enumerate(art_lines):
        x = max(0, (w - len(line)) // 2)
        safe_addstr(stdscr, start_y + i, x, line, art_attr)

    subtitle = f"[ {ft['kind']} ]"
    safe_addstr(stdscr, start_y + len(art_lines) + 1, max(0, (w - len(subtitle)) // 2),
                subtitle, curses.color_pair(4))

    menu_top = start_y + len(art_lines) + 3
    footer_h = 2  # one row for a "more below" hint, one for the help line
    viewport_h = max(1, h - menu_top - footer_h)

    # keep the selected item's row inside the viewport, scrolling the
    # minimum amount needed rather than jumping around
    current_row = ITEM_ROW_OF[selected]
    if current_row < list_top:
        list_top = current_row
    elif current_row >= list_top + viewport_h:
        list_top = current_row - viewport_h + 1
    list_top = max(0, min(list_top, max(0, len(MENU_ROWS) - viewport_h)))

    left_x = max(0, (w - MENU_LABEL_WIDTH) // 2)
    for row_offset in range(viewport_h):
        row_idx = list_top + row_offset
        if row_idx >= len(MENU_ROWS):
            break
        kind, payload = MENU_ROWS[row_idx]
        y = menu_top + row_offset
        if kind == "blank":
            continue
        elif kind == "header":
            safe_addstr(stdscr, y, left_x, payload, curses.color_pair(1) | curses.A_BOLD | curses.A_UNDERLINE)
        else:  # "item"
            i = payload
            item = FILE_TYPES[i]
            marker = "> " if i == selected else "  "
            text = marker + item["label"]
            attr = curses.color_pair(2) | curses.A_BOLD | curses.A_REVERSE if i == selected else curses.color_pair(3)
            safe_addstr(stdscr, y, left_x, text.ljust(MENU_LABEL_WIDTH), attr)

    # a small scroll hint so it's clear there's more above/below
    if list_top > 0:
        safe_addstr(stdscr, menu_top - 1, left_x, "^ more above", curses.color_pair(4) | curses.A_DIM)
    if list_top + viewport_h < len(MENU_ROWS):
        safe_addstr(stdscr, menu_top + viewport_h, left_x, "v more below", curses.color_pair(4) | curses.A_DIM)

    help_text = "up/down: browse   enter: create   q: quit"
    safe_addstr(stdscr, h - 1, max(0, (w - len(help_text)) // 2), help_text, curses.color_pair(4) | curses.A_DIM)
    stdscr.refresh()
    return list_top


# ---------------------------------------------------------------------------
# small modal text prompt (used for asking the filename)
# ---------------------------------------------------------------------------
def show_message(stdscr, lines):
    """small alert box, waits for any keypress."""
    h, w = stdscr.getmaxyx()
    box_w = min(70, max(len(l) for l in lines) + 4, w - 4)
    box_h = len(lines) + 2
    win = curses.newwin(box_h, box_w, max(0, h // 2 - box_h // 2), max(0, (w - box_w) // 2))
    paint_background(win)
    win.border()
    for i, line in enumerate(lines):
        safe_addstr(win, i + 1, 2, line, curses.color_pair(5))
    win.refresh()
    win.getch()


def prompt_input(stdscr, prompt, default=""):
    h, w = stdscr.getmaxyx()
    # wide enough for a reasonably long absolute path, still bounded
    # to the actual terminal size on smaller windows
    box_h, box_w = 3, min(80, w - 4)
    win = curses.newwin(box_h, box_w, h // 2 - 1, max(0, (w - box_w) // 2))
    paint_background(win)
    win.keypad(True)
    text = list(default)
    curses.curs_set(1)

    while True:
        win.erase()
        win.border()
        safe_addstr(win, 0, 2, f" {prompt} (ctrl+u clear, esc cancel) ", curses.color_pair(2) | curses.A_BOLD)
        content = "".join(text)
        safe_addstr(win, 1, 2, content, curses.color_pair(3))
        win.move(1, min(2 + len(content), box_w - 2))
        win.refresh()

        ch = win.getch()
        if ch in (curses.KEY_ENTER, 10, 13):
            curses.curs_set(0)
            return "".join(text).strip()
        elif ch == 27:  # esc
            curses.curs_set(0)
            return None
        elif ch in (curses.KEY_BACKSPACE, 127, 8):
            if text:
                text.pop()
        elif ch == 21:  # ctrl+u: clear the field (handy for replacing a prefilled path)
            text = []
        elif 32 <= ch <= 126:
            text.append(chr(ch))


# ---------------------------------------------------------------------------
# saving
# ---------------------------------------------------------------------------
def save_as_odt(path, lines):
    """writes a minimal, valid opendocument text file."""
    paragraphs = "\n".join(
        f"   <text:p>{sx.escape(l) if l else ''}</text:p>" for l in (lines or [""])
    )
    content_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" office:version="1.2">
 <office:body>
  <office:text>
{paragraphs}
  </office:text>
 </office:body>
</office:document-content>"""

    styles_xml = """<?xml version="1.0" encoding="UTF-8"?>
<office:document-styles xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" office:version="1.2"/>"""

    meta_xml = """<?xml version="1.0" encoding="UTF-8"?>
<office:document-meta xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" office:version="1.2">
<office:meta/></office:document-meta>"""

    manifest_xml = """<?xml version="1.0" encoding="UTF-8"?>
<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2">
 <manifest:file-entry manifest:full-path="/" manifest:version="1.2"
   manifest:media-type="application/vnd.oasis.opendocument.text"/>
 <manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>
 <manifest:file-entry manifest:full-path="styles.xml" manifest:media-type="text/xml"/>
 <manifest:file-entry manifest:full-path="meta.xml" manifest:media-type="text/xml"/>
</manifest:manifest>"""

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        zi = zipfile.ZipInfo("mimetype")
        zi.compress_type = zipfile.ZIP_STORED
        z.writestr(zi, "application/vnd.oasis.opendocument.text")
        z.writestr("META-INF/manifest.xml", manifest_xml)
        z.writestr("content.xml", content_xml)
        z.writestr("styles.xml", styles_xml)
        z.writestr("meta.xml", meta_xml)


def save_as_ipynb(path, lines):
    """writes a minimal, valid jupyter notebook with the buffer as a
    single code cell."""
    lines = lines or [""]
    source = [l + "\n" for l in lines[:-1]] + [lines[-1]]
    notebook = {
        "cells": [
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": source,
            }
        ],
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(notebook, f, indent=1)
        f.write("\n")


def load_ipynb(path):
    """pulls the source of the first cell back out into plain lines for
    editing. if the notebook has more than one cell, only the first is
    editable here - saving will collapse it back to a single cell."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        cells = data.get("cells", [])
        if cells:
            text = "".join(cells[0].get("source", []))
            lines = text.split("\n")
            if lines and lines[-1] == "":
                lines.pop()
            return lines if lines else [""]
    except (json.JSONDecodeError, OSError, KeyError, IndexError, TypeError):
        pass
    return [""]


def save_file(path, lines, ext):
    if ext == ".odt":
        save_as_odt(path, lines)
    elif ext == ".ipynb":
        save_as_ipynb(path, lines)
    else:
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
            if lines:
                f.write("\n")


def load_file(path):
    if os.path.exists(path):
        if path.endswith(".ipynb"):
            return load_ipynb(path)
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            lines = content.split("\n")
            if lines and lines[-1] == "":
                lines.pop()
            return lines if lines else [""]
        except (UnicodeDecodeError, OSError):
            pass
    return [""]


# ---------------------------------------------------------------------------
# editor
# ---------------------------------------------------------------------------
def editor(stdscr, path, ext):
    lines = load_file(path)
    cy, cx = 0, 0          # cursor row/col within buffer
    top = 0                # first visible buffer row
    left = 0                # horizontal scroll
    dirty = False
    status = ""

    curses.curs_set(1)

    while True:
        h, w = stdscr.getmaxyx()
        text_h = h - 3
        text_w = w - 1

        # keep cursor on screen
        if cy < top:
            top = cy
        elif cy >= top + text_h:
            top = cy - text_h + 1
        if cx < left:
            left = cx
        elif cx >= left + text_w:
            left = cx - text_w + 1

        paint_background(stdscr)
        stdscr.erase()
        title = f" {path}{'  *' if dirty else ''} "
        safe_addstr(stdscr, 0, 0, title.center(w, " "), curses.color_pair(2) | curses.A_REVERSE)

        for row in range(text_h):
            buf_row = top + row
            if buf_row >= len(lines):
                break
            line = lines[buf_row]
            visible = line[left:left + text_w]
            safe_addstr(stdscr, row + 1, 0, visible, curses.color_pair(3))

        help_text = "ctrl+s save   ctrl+q / esc back to menu"
        status_line = status if status else help_text
        safe_addstr(stdscr, h - 1, 0, status_line.ljust(w - 1), curses.color_pair(4) | curses.A_DIM)

        screen_y = cy - top + 1
        screen_x = cx - left
        stdscr.move(min(max(screen_y, 1), h - 2), min(max(screen_x, 0), w - 1))
        stdscr.refresh()

        status = ""
        ch = stdscr.getch()

        if ch in (17, 27):  # ctrl+q or esc
            if dirty:
                confirm = prompt_input(stdscr, "unsaved changes! type y to discard, anything else to cancel", "")
                if confirm is not None and confirm.lower() == "y":
                    curses.curs_set(0)
                    return
                continue
            curses.curs_set(0)
            return
        elif ch == 19:  # ctrl+s
            save_file(path, lines, ext)
            dirty = False
            status = f"saved -> {path}"
        elif ch in (curses.KEY_ENTER, 10, 13):
            current = lines[cy]
            lines[cy] = current[:cx]
            lines.insert(cy + 1, current[cx:])
            cy += 1
            cx = 0
            dirty = True
        elif ch in (curses.KEY_BACKSPACE, 127, 8):
            if cx > 0:
                lines[cy] = lines[cy][:cx - 1] + lines[cy][cx:]
                cx -= 1
                dirty = True
            elif cy > 0:
                prev_len = len(lines[cy - 1])
                lines[cy - 1] += lines[cy]
                lines.pop(cy)
                cy -= 1
                cx = prev_len
                dirty = True
        elif ch == curses.KEY_DC:  # delete
            if cx < len(lines[cy]):
                lines[cy] = lines[cy][:cx] + lines[cy][cx + 1:]
                dirty = True
            elif cy < len(lines) - 1:
                lines[cy] += lines[cy + 1]
                lines.pop(cy + 1)
                dirty = True
        elif ch == curses.KEY_UP:
            if cy > 0:
                cy -= 1
                cx = min(cx, len(lines[cy]))
        elif ch == curses.KEY_DOWN:
            if cy < len(lines) - 1:
                cy += 1
                cx = min(cx, len(lines[cy]))
        elif ch == curses.KEY_LEFT:
            if cx > 0:
                cx -= 1
            elif cy > 0:
                cy -= 1
                cx = len(lines[cy])
        elif ch == curses.KEY_RIGHT:
            if cx < len(lines[cy]):
                cx += 1
            elif cy < len(lines) - 1:
                cy += 1
                cx = 0
        elif ch == curses.KEY_HOME:
            cx = 0
        elif ch == curses.KEY_END:
            cx = len(lines[cy])
        elif ch == curses.KEY_PPAGE:
            cy = max(0, cy - text_h)
            cx = min(cx, len(lines[cy]))
        elif ch == curses.KEY_NPAGE:
            cy = min(len(lines) - 1, cy + text_h)
            cx = min(cx, len(lines[cy]))
        elif ch == 9:  # tab
            lines[cy] = lines[cy][:cx] + "    " + lines[cy][cx:]
            cx += 4
            dirty = True
        elif 32 <= ch <= 126:
            lines[cy] = lines[cy][:cx] + chr(ch) + lines[cy][cx:]
            cx += 1
            dirty = True
        # anything else (resize, unmapped keys, etc) just re-loops


# ---------------------------------------------------------------------------
# where to save - remembers the last folder you picked for the rest
# of the session so you're not retyping it for every new file.
# ---------------------------------------------------------------------------
LAST_DIR = os.getcwd()


def ask_for_path(stdscr, ft):
    global LAST_DIR
    while True:
        raw_dir = prompt_input(stdscr, "save in which folder?", LAST_DIR)
        if raw_dir is None:
            return None
        directory = os.path.abspath(os.path.expanduser(raw_dir)) if raw_dir.strip() else LAST_DIR
        try:
            os.makedirs(directory, exist_ok=True)
        except OSError as e:
            show_message(stdscr, [
                "couldn't use that folder:",
                str(e),
                "press any key to try again",
            ])
            continue
        break

    hint = ft["ext"] if ft["ext"] else ft.get("art", ft["kind"])
    name = prompt_input(stdscr, f"filename ({hint})", ft["default"])
    if name is None or name.strip() == "":
        return None
    name = name.strip()
    if not name.endswith(ft["ext"]):
        name += ft["ext"]

    LAST_DIR = directory
    return os.path.join(directory, name)


# ---------------------------------------------------------------------------
# main menu loop
# ---------------------------------------------------------------------------
def main(stdscr):
    init_colors()
    stdscr.keypad(True)
    selected = 0
    list_top = 0

    while True:
        list_top = draw_menu(stdscr, selected, list_top)
        ch = stdscr.getch()

        if ch in (curses.KEY_UP, ord("k")):
            selected = (selected - 1) % len(FILE_TYPES)
        elif ch in (curses.KEY_DOWN, ord("j")):
            selected = (selected + 1) % len(FILE_TYPES)
        elif ch in (curses.KEY_ENTER, 10, 13):
            ft = FILE_TYPES[selected]
            path = ask_for_path(stdscr, ft)
            if path is None:
                continue
            editor(stdscr, path, ft["ext"])
        elif ch in (ord("q"), ord("Q")):
            break


if __name__ == "__main__":
    curses.wrapper(main)
