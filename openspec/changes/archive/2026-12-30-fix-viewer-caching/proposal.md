# Proposal

## Why

Every build gives every textured model a new file name, even when nothing in it changed, because the build time ends up inside the texture data. Browsers then download every model again, and the live page's folder fills with identical copies. Separately, `status` and `start` can say the live page is running when it answers only on this computer and not on the user's other devices.

## What Changes

- A model that did not change keeps its file name from build to build, so browsers use the copy they already have.
- `status` tests the address the user was given, not only this computer's own, and says plainly when it does not answer.
- `start` repairs a page whose Tailscale address stopped answering, and only reports success after testing it.
- `start` leaves the page running if another program holds its link, instead of stopping a page it can't bring back.

## Capabilities

### New Capabilities
- `model-delivery`: how model data gets to the browser, stays exact, and is reused between builds
- `live-page`: starting, stopping and checking the page served over the user's own Tailscale network

### Modified Capabilities

None.

## Impact

- `scripts/build_viewer.py` (texture packing), `scripts/serve.py` (`status`, `start`), `SKILL.md`
- After the update, each textured model is downloaded one last time under its lasting name.
- Repeated copies already in the live page's folder are removed by the existing clean-up, a day after they were last used.
