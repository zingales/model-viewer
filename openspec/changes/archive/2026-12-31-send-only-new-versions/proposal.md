# Proposal

## Why

All versions of a model travel in one file. Adding version 5 makes the browser download versions 1 to 4 again, although it already has them. For big models that is tens of MB for each new version.

## What Changes

- Each version's data travels on its own and holds only what earlier versions don't have.
- Textures travel apart from shapes.
- The page downloads and opens only what the ticked versions need.
- Every version must still match its source file exactly, and the build still stops if one doesn't.

## Capabilities

### New Capabilities

None.

### Modified Capabilities
- `model-delivery`: adding a version sends only what is new, and only what is needed is loaded

## Impact

- `scripts/meshpack.py`, `scripts/build_viewer.py`, `scripts/serve.py`, `scripts/viewer_template.html`, `scripts/check_viewer.mjs`, `SKILL.md`
- Every model is built and downloaded once more after the update.
- Do `fix-viewer-caching` first; its `model-delivery` spec is the base for this one.
