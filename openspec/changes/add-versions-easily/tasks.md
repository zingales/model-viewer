# Tasks

Work in a separate clone, because an edit to the installed skill is live at once.

## 1. Recording versions

- [x] 1.1 Move the lock and safe save out of `comments.py` into a shared function; verify that `check_pins.py` still passes
- [x] 1.2 Write `versions.py add` with its refusals; verify each refusal leaves `library.json` byte for byte the same, and that two adds at once both arrive
- [x] 1.3 Add `pick`; verify a pick with a reason, a changed pick, and the refusal when work already went on
- [x] 1.4 Keep dated copies on commands and builds; verify that a hand edit gets a copy, an unchanged build gets none, and only the newest 100 stay

## 2. Noticing changed files

- [x] 2.1 Save fingerprints on `add` and check them in `build_viewer.py`; verify with an overwritten file, a file with only a new time, and a library with no fingerprints
- [x] 2.2 Add `accept`; verify that the live page keeps the last good build until then

## 3. Page

- [x] 3.1 Send the current version names from `serve.py`; name the new version on the button
- [x] 3.2 Hand over the place and unsaved text through the reload; verify all scenarios in the `live-page` spec, and that an ordinary reload starts with no model open
- [x] 3.3 Show the pick's date and reason in the list, on live pages and sent files

## 4. Whole

- [x] 4.1 Extend `check_viewer.mjs` for the button, the kept place and the pick details; run it on a page opened from disk and on a served one, with comments only on a copy of a library
- [x] 4.2 Run `check_pins.py`; build copies of two real libraries and verify that every version matches its source file
- [x] 4.3 Update `SKILL.md`: the add and pick commands replace editing by hand in the steps, and the three new keys are listed
