# Design

## Context

History is in `library.json`: each version has a name, date, note, file and optionally `from`, `choice` and `picked`. `history.py` works out the tree and labels. The live page asks the server every 4 seconds for comments and the build number, and shows a reload button if the build number is new. Reloading starts with no model open, which the user asked for.

## Goals / Non-Goals

**Goals:** one step for Claude, one press for the user, no silent loss of history.

**Non-Goals:** picking in the page, faster builds, watching folders, fixing the history of existing models.

## Decisions

- **One script, `versions.py`, with `add`, `pick` and `accept`.** `accept` saves a new fingerprint after a change that was meant. `--from` takes a name, a label or `scratch`. `--wait` on `add` skips the build.
- **The entry is tested by running `history.py` on the changed library before saving,** so the command and the build follow the same rules.
- **Use the lock from `comments.py`,** moved to `safe.py`, which both use. It cannot stop someone editing by hand, but the command reads the file again just before writing, and the dated copies cover the rest.
- **New optional keys on a version:** `fingerprint` (SHA-256 of the file), `picked_on` and `why`. Old scripts ignore them.
- **`add` also fills in missing fingerprints for that model's other versions.** This records them as they are today; it can't tell whether they changed earlier.
- **A mismatch stops the build instead of only warning.** The live page then keeps the last good build, which still shows the right shape. A warning in long output is easy to miss.
- **Read a file again for its fingerprint only if its size or time changed.** Files can be large, and most builds change nothing. The result is remembered in the build cache.
- **Builds of one live page take turns.** Two chats adding at once would otherwise both write the page, and the older library could win.
- **Copies go in `library_backups\` beside the library, newest 100 kept.** They are small text files. Going back means copying one over `library.json`.
- **The button reloads the page and hands over the place,** through the browser's session storage, used once and then cleared. Swapping data inside the open page was the alternative, but it touches every part of the page, and a reload already takes unchanged data from the browser's own copy.
- **The place is stored by model and version names,** not list positions, which can shift between builds.
- **The server sends the version names of the current build with the build number,** so the page can work out what is new to it, even after several builds.

## Risks / Trade-offs

- [The build stops because another chat regenerated an old file] -> the message names the version and gives both ways on: `accept`, or save the new shape as a version of its own.
- [Session storage is blocked or full] -> the button still reloads, and the page starts with no model open. If there is an unsaved comment, it asks before reloading.
- [A long wait on large models] -> not solved here. Building faster can be a later change.

## Migration Plan

Nothing to convert. After installing, run `start` once so open pages get the new button.
