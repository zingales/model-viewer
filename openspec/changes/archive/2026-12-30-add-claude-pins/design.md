# Design

## Context

A comment already stores its point, direction, radius and full view, and the page can reopen that view. Comments live in `comments.json` beside the library, apart from the model data. An open page asks for them every 4 seconds. `comments.py wait` looks at the file every 2 seconds without using Claude, and ends when there is something new, which wakes the chat.

## Goals / Non-Goals

**Goals:** one list and one set of numbers for both sides; no rebuild to add a pin; Claude sees what the user will see.

**Non-Goals:** threads on a pin (the user chose to carry on in chat); painted areas and lines, thickness colors, measuring, and a plain-bronze look for textured versions, each a later change.

## Decisions

- **Pins and comments share `comments.json`.** A pin has `kind: "pin"`, `versions`, `choices`, `answer` and `outcome`. A second file would need its own locking and numbers.
- **States:** pins go hidden, open, answered, read, resolved. Comments go sent, read, resolved. Old `draft` counts as sent and old `done` as resolved when read, so old files need no conversion.
- **Two commands instead of one.** `pin` stores a hidden pin and makes its picture; `publish` shows it and prints the link. The picture is stored with a fingerprint of the pin, so a changed pin needs a new one. The tool cannot prove that Claude looked, so `SKILL.md` makes that a rule.
- **The picture comes from the real page in a headless browser**, as `check_viewer.mjs` already does. That page finds the surface nearest the given point, faces it, and uses the page's own pointing code to tell whether something is in front. It needs Node and Chrome or Edge, which the check already needs.
- **A link is only a number.** Writing the whole camera into the address was the alternative; it is long, breaks when versions are renamed, and has no note. The part after `#` never leaves the browser.
- **The server filters hidden pins**, not the page, so they never reach a visitor.
- **Listening is a time mark** that `wait` renews in the live page's temporary folder, not in the synced project folder. The page treats it as gone after 10 seconds.
- **Anyone allowed on the page can answer and resolve.** Who did it is recorded, as it is for comments.

## Risks / Trade-offs

- [Saving sends at once, so a comment can't be held back] -> it can still be deleted or changed until it is read, and 30 quiet seconds pass before the chat wakes.
- [`wait` ends after 2 hours at most] -> the page shows that nobody is listening; nothing is lost.
- [A picture takes several seconds for a big model] -> only the models in the pin are opened.
- [The nearest surface may be the wrong one in a deep groove] -> the output gives the distance moved, and Claude checks the picture.

## Migration Plan

Old `comments.json` files are read as they are. Going back to the old scripts keeps the comments, but shows pins as ordinary comments.
