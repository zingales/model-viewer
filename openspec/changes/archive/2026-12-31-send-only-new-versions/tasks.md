# Tasks

## 1. Measure first

- [x] 1.1 Write a trial packer and compare sizes with today's on copies of two real libraries; verify every version unpacks exactly, and stop and report if whole models grow by more than about 15%

## 2. Packing

- [x] 2.1 Pack one part per version in `meshpack.py`, with the parts each version needs; verify each version unpacks to exactly its source triangles, including repeated triangles and versions that share nothing
- [x] 2.2 Build parts, change levels and textures as separate files in `build_viewer.py`; verify that adding a version leaves all earlier file names the same

## 3. Page and server

- [x] 3.1 Load and open only the needed parts in the page, for live, folder and single-file pages; extend `check_viewer.mjs` to count what is downloaded for one version, then for a second
- [x] 3.2 Keep the circle, "Try again" and damaged-data handling working for parts; verify with the check's slow and broken connection tests
- [x] 3.3 Update `SKILL.md` on sizes and on adding versions last; verify against measured numbers

## 4. Whole

- [x] 4.1 Run `check_viewer.mjs` on a page opened from disk and on a served one, with every model of a real library; verify that all versions match their source files
