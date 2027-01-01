# Proposal

## Why

Adding one version to a big model works every earlier version out again. For a model with 16 versions of up to 3 million triangles that takes minutes, although only the new version is new. A fresh copy of the scripts from Git can also rebuild everything once, only because its line endings differ.

## What Changes

- The build saves its result per version and reuses it for as long as that version and those before it are the same.
- Saved results go by what a file holds, not by its place or time, so moving or copying files rebuilds nothing.
- Different line endings in the scripts no longer count as a change.
- The data sent to the browser stays byte for byte the same.
- The small picture in the list follows the current version. Until now it could stay on an earlier one after a pick changed.

## Capabilities

### New Capabilities

None.

### Modified Capabilities
- `model-delivery`: building works out only what is new

## Impact

- `scripts/meshpack.py`, `scripts/build_viewer.py`, `scripts/check_versions.py`, `SKILL.md`. Live pages and sent files stay as they are.
- Results saved by earlier scripts are not used any more, so each model is worked out once more.
