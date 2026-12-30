# Proposal

## Why

When Claude wants to point at something on a model, it can only send a picture with a fixed angle, or describe the place in words, which gets misread. The user can already circle a spot and comment; Claude cannot do the same back, and neither can send a link that opens an exact view.

## What Changes

- Claude can place pins: a circle in its own color, a short note or question, optional answer buttons, and the versions it applies to.
- Claude must make and check a picture of a pin before the user can see it.
- The user gives one answer on the pin. The conversation then goes on in the chat.
- Every pin and comment has a link that opens its exact view.
- An open page shows a "New pin from Claude" button.
- Pins and comments can be resolved by either side. Resolved ones leave the model but stay in the list, with an optional one-line outcome.
- A circle shows only on the versions it is about; the user's own comments also show, faded, on newer versions beside them.
- **BREAKING**: the "Send to chat" button goes away on the live page. Saving sends. "Copy all as text" stays in sent files.
- The page says whether Claude is listening.

## Capabilities

### New Capabilities
- `pins`: comments from the user and pins from Claude, their states, and how they reach the chat
- `view-links`: links that open a pin's exact versions, angle, zoom and cut

### Modified Capabilities
- `live-page`: the page also says whether a chat is listening

## Impact

- `scripts/comments.py`, `scripts/serve.py`, `scripts/viewer_template.html`, `scripts/check_viewer.mjs`, `scripts/build_viewer.py` (option to include pins in a sent file), one new script that takes the picture, `SKILL.md`
- `comments.json` gets new fields. Existing files keep working. Comments that were saved but never sent count as sent after the update.
- No model needs to be built again to add a pin.
