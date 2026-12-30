# Design

## Context

`meshpack.py` stores the points and triangles of all versions once, with one bit per version on each triangle, sorted by which versions share them. That makes one small file, but any new version changes the order and so the whole file.

## Goals / Non-Goals

**Goals:** earlier data never changes when a version is added at the end; exact models; a sent file about as small as now.

**Non-Goals:** keeping data stable when old versions are edited or moved; making the build itself faster.

## Decisions

- **One part per version, in library order.** Part k holds the points and triangles that first appear in version k, and which triangles of parts 1 to k-1 it uses again. It depends only on versions 1 to k. Cutting the present file into content-based pieces was the alternative, but the sort order mixes versions, so few pieces would survive.
- **Each version lists the parts it needs**, for its triangles and for points they share with earlier ones, so the page skips the rest.
- **Change levels go in the version's part.** They depend on the version it was made from, which comes earlier in the list; if it does not, the build puts them in a separate small piece.
- **Textures are a separate piece per version**, named by content.
- **No times in any compressed data**, which also completes `fix-viewer-caching`.
- **A sent file holds all parts**, so it still works offline.

## Risks / Trade-offs

- [Sorting without knowing later versions may compress less] -> measure first on real libraries. Go on only if a whole model grows by less than about 15%; otherwise bring the numbers to the user.
- [Exactness is the viewer's main promise] -> keep today's comparison in the build, and the independent one in `check_viewer.mjs`.
- [More, smaller requests] -> keep the limit of four at a time and the 1 MB parts.

## Migration Plan

Nothing to convert: pages are built again from the source files. Going back means building with the old scripts.
