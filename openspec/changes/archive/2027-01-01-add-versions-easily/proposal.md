# Proposal

## Why

Adding a version means editing `library.json` by hand, where a slip or two chats writing at once can lose history, and nobody notices if an old version's file is overwritten. The user then has to reload the page and find the model, versions and angle again.

## What Changes

- One command adds a version: it checks the entry, saves it and updates the running live page.
- "Made from" must be stated for each version added this way.
- Each version gets a fingerprint of its file, so a later change to that file is noticed.
- A copy of `library.json` is kept whenever it has changed.
- Recording the user's pick also saves the date and, if given, the reason. The page shows them.
- On the live page, "New version ready: reload" becomes a button that names the new version, opens it beside the one it was made from, and keeps the angle, zoom, cut and any unsaved comment.

Not included: picking options in the page, faster builds, and watching a folder.

## Capabilities

### New Capabilities
- `version-history`: how versions, what they were made from and the user's picks are recorded and protected

### Modified Capabilities
- `live-page`: an open page can show a new version without losing the user's place

## Impact

- New `scripts/versions.py`, `scripts/safe.py` and `scripts/check_versions.py`; changes to `scripts/build_viewer.py`, `scripts/serve.py`, `scripts/comments.py` (shared file lock), `scripts/viewer_template.html`, `scripts/check_viewer.mjs`, `SKILL.md`
- Existing `library.json` files keep working unchanged, and editing them by hand stays possible.
- Sent files show pick dates and reasons. They have no "new version" button, because they never change.
