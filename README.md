```
                   ____ __               
  ___  ___ _    __/ _(_) /__   ___  __ __
 / _ \/ -_) |/|/ / _/ / / -_) / _ \/ // /
/_//_/\__/|__,__/_//_/_/\__(_) .__/\_, / 
                            /_/   /___/
```
# newfile.py

a terminal text editor with a "new file" menu. pick a file type, watch
the ascii art banner change to match it, choose a folder and filename,
and start typing — all without leaving the terminal.

![status](https://img.shields.io/badge/status-personal%20project-a7c080)

---

## what it does

- **live ascii art banner** — rendered in patorjk's "small slant" font
  (via `pyfiglet`). the banner updates instantly as you move through
  the menu, always showing the extension (or name) you're about to create.
- **54 file types, grouped under category headers** — the menu scrolls
  if it runs past your terminal height, with "more above / more below"
  hints so you always know there's more.
- **choose where files go** — every new file asks for a folder (remembers
  the last one you used) and a filename, creating the folder if it
  doesn't exist yet.
- **real export handling, not just renamed text** — `.odt` and `.ipynb`
  are written as actual valid files (a proper zipped OpenDocument
  package, and real notebook JSON with `nbformat`/cells/kernelspec),
  not plain text wearing a costume.
- **terminal-native colors** — uses your terminal's own ansi palette
  (default background, standard green/yellow/cyan) instead of
  hardcoding rgb values, so it just inherits whatever theme your
  terminal is already running (everforest, etc.) with no extra config.

---

## requirements

```bash
pip install pyfiglet --break-system-packages
```

that's the only real dependency. `curses` ships with python on
linux/macOS/wsl. if you're running this on **native windows** (not wsl),
you'll also need:

```bash
pip install windows-curses
```

if `pyfiglet` isn't installed, the banner falls back to a plain boxed
label instead of crashing — you'll just lose the fancy font.

---

## usage

```bash
python3 newfile.py
```

### menu screen

| key | action |
|---|---|
| `up` / `down` (or `j` / `k`) | browse file types |
| `enter` | create/open a file of the selected type |
| `q` | quit |

hitting enter asks two things, in order:

1. **which folder** — prefilled with the current directory (or
   whatever folder you used last this session). type a relative or
   absolute path (`~` is expanded), and it'll be created if it doesn't
   exist.
2. **filename** — prefilled with a sensible default (`untitled.py`,
   `Dockerfile`, `.env`, etc). the right extension is appended
   automatically if you don't type one.

in either prompt: `ctrl+u` clears the field fast (handy for replacing
the whole prefilled path), `esc` cancels and backs out to the menu.

### editor screen

| key | action |
|---|---|
| arrow keys | move the cursor |
| `enter` | new line |
| `backspace` / `delete` | delete characters |
| `tab` | insert 4 spaces |
| `home` / `end` | jump to start/end of line |
| `page up` / `page down` | scroll a screen at a time |
| `ctrl+s` | save |
| `ctrl+q` or `esc` | back to the menu (asks first if there are unsaved changes) |

the title bar shows the full save path and a `*` while there are
unsaved changes; the status line flashes `saved -> <path>` after a save.

---

## supported file types

organized exactly as they appear in the menu:

**text & docs**
`.txt` `.md` `.rst` `.adoc` `.tex` `.rtf` `.odt` `.ipynb`

**code**
`.c` `.h` `.cpp` `.hpp` `.cs` `.java` `.py` `.go` `.rs` `.rb` `.php`
`.lua` `.asm` `.swift` `.kt` `.scala` `.hs` `.jl` `.r` `.pl` `.dart`

**web**
`.html` `.css` `.ts` `.js` `.jsx` `.tsx` `.vue` `.svelte`

**data & config**
`.json` `.yaml` `.toml` `.ini` `.xml` `.csv` `.env` `.sql`

**scripts**
`.sh` `.bash` `.zsh` `.fish` `.ps1` `.vbs` `.bat`

**build files**
`dockerfile` `makefile` (no extension — the filename itself *is* the format)

only plain-text-editable formats are included. binary formats (images,
audio, compiled executables, archives, fonts, etc.) don't fit a text
editor's workflow, so they're intentionally left out.

### special cases

- **`.odt`** — saved as a real, minimal, valid OpenDocument Text file
  (a zip containing `content.xml`, `styles.xml`, `meta.xml`, and a
  manifest), openable in LibreOffice/OpenOffice. each line of your
  buffer becomes a paragraph.
- **`.ipynb`** — saved as a real Jupyter notebook (valid `nbformat` 4.5
  JSON) with your buffer as a single code cell. reopening an existing
  `.ipynb` reads that first cell's source back into the editor. if the
  notebook has more than one cell, only the first is editable here —
  saving collapses everything back down to one cell.
- **everything else** — written as plain UTF-8 text with a trailing
  newline.

---

## adding your own file type

each entry in the `FILE_TYPES` list near the top of the script looks
like this:

```python
{"ext": ".zig", "label": "new .zig", "default": "untitled.zig",
 "kind": "zig source", "category": "code"},
```

- `ext` — the extension, and also what's rendered as ascii art (unless
  you set `art` to override it — used for extensionless entries like
  `dockerfile`/`makefile`)
- `label` — the text shown in the menu row
- `default` — the prefilled filename
- `kind` — short description shown under the banner
- `category` — which header this item is grouped under (new category
  names automatically get their own header row)

drop a new dict anywhere in the list and it shows up in the menu — no
other wiring needed, unless it needs special save/load handling like
`.odt`/`.ipynb` do (see `save_file()` / `load_file()`).

---

## troubleshooting

- **colors look off / mismatched border around the edges** — this
  usually isn't the app; it's your terminal's own window padding or
  border setting (e.g. kitty's `window_padding_width` /
  `window_border_width`). the app explicitly paints its whole window
  to match your terminal's default background, so any remaining
  border is coming from the terminal itself.
- **`ModuleNotFoundError: pyfiglet`** — run the pip install command
  above. the app still runs without it, just with a plainer banner.
- **curses import errors on windows** — you're on native windows, not
  wsl. install `windows-curses` (see requirements above).
