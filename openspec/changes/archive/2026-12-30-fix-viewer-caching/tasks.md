# Tasks

## 1. Lasting names

- [x] 1.1 Write zero as the time in the texture data's gzip header in `build_viewer.py`; verify that two builds of a library copy, more than a second apart, give the same name for every model
- [x] 1.2 Verify on the same copy that adding a version to one model changes only that model's name
- [x] 1.3 Run `check_viewer.mjs` on a page opened from disk and on a served one; verify all pass

## 2. Honest status

- [x] 2.1 Make `status` request the user's address; verify it reports a working page, a page whose Tailscale helper was ended, a `--local` page and a stopped page correctly
- [x] 2.2 Make `start` restart a page whose address does not answer, and test the address before reporting success; verify by ending the helper of a test page and running `start`
- [x] 2.4 Before a restart, make `start` check that no other program holds the Tailscale port; verify on a test page with a helper started by hand: page still up, clear message, then a new port when the page is stopped
- [x] 2.3 Describe both in `SKILL.md`; verify the documented commands run as written
