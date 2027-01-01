# Design

## Context

Part k of a model already depends only on versions 1 to k, but the packer sorted all versions together, and one saved result held the whole model. Measured on the biggest model (16 versions, 30 million triangles in all): packing took 108 s, and change colors were measured for 11.1 million triangles, of which 0.15 million belong to the newest version.

## Goals / Non-Goals

**Goals:** adding a version costs about as much as that version; identical data.

**Non-Goals:** reusing results after an earlier version changes; removing old saved results.

## Decisions

- **Pack one version at a time.** The earlier parts are opened again, which gives back their points and triangles exactly, and the new version is compared with those. One way of packing, for first builds too, instead of a fast and a slow one that could differ.
- **One saved file per version,** holding its part, change colors, check number and size. Its name comes from a chain: the scripts and settings, then for each version up to it the file's fingerprint, its settings and what it was made from. One file per model was the alternative, but it stores every earlier version again each time one is added.
- **The small picture is saved on its own,** because picking another current version changes only that.
- **Earlier versions are checked before going on from them,** with the same check number the page check uses.
- **Line endings are evened out** before the scripts count towards the name.

## Risks / Trade-offs

- [Data differs from before, and everything is downloaded again] -> compare byte for byte with the earlier packer on real libraries and on random models with repeated triangles.
- [First builds of one model get slower, since each version is compared in turn] -> measured at 1.4 to 1.7 times the packing time on two models, once per model.

## Migration Plan

Build both real libraries once with the new scripts before installing them, so nobody waits.
