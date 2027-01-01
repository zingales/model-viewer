# Proposal

## Why

Parts that are too thin may not print or cast, and very thick ones may need hollowing. Both are hard to see on a turning model, and today they take a separate measuring script.

## What Changes

- A "Thickness" button colors each shown version by how thick it is, with a legend in the library's unit.
- Pointing at the model shows the thickness there as a number.
- A library or model can set its own limits.
- Works the same on a live page and in a sent file. It makes neither bigger.

Not included: gaps that are too narrow, a list of thin spots, and a promise that something will print or cast.

## Capabilities

### New Capabilities
- `thickness-colors`: see how thick a model is, where it is thinner than a limit, and read the thickness at a point

### Modified Capabilities

None.

## Impact

- `scripts/viewer_template.html`, `scripts/build_viewer.py` (passes the limits on), `scripts/check_viewer.mjs`, `SKILL.md`
- Existing libraries work unchanged, with the standard limits.
