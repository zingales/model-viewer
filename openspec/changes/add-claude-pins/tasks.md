# Tasks

## 1. Storing pins

- [ ] 1.1 Add pins, versions, choices, answer, outcome and the new states to `comments.py`, reading old files as they are; verify with a copy of an old file holding draft, sent, read and done comments
- [ ] 1.2 Add answering, resolving and reopening to `serve.py`, and leave out hidden pins; verify that a request to a test page never contains a hidden pin and that a read answer can't be changed
- [ ] 1.3 Make saving send, and make `wait` hold until 30 quiet seconds; verify that three quick comments arrive together

## 2. Pins in the page

- [ ] 2.1 Show pins in their own color, only on their versions, and the user's comments faded on later versions; extend `check_viewer.mjs` to test each case
- [ ] 2.2 Add the note, answer box, choices, resolve, outcome, and the Open / Resolved / All list; extend the check, and look at the pictures on a wide screen and a phone
- [ ] 2.3 Add the "New pin from Claude" button and the listening line, and remove "Send to chat"; extend the check with a pin published while the page is open

## 3. Links

- [ ] 3.1 Open a view from `#` and a number, also when the page is already open; keep starting with no model open when there is no number; extend the check with an open, a resolved and a missing number
- [ ] 3.2 Fit the circled area to the screen; verify at phone size with two versions side by side

## 4. Making pins

- [ ] 4.1 Turn source coordinates into viewer coordinates; verify by turning a comment's point there and back
- [ ] 4.2 Add the picture script and the `pin` and `publish` commands with their refusals; verify a clear view, a covered point, a pin changed after its picture, an unknown version and a sixth open pin
- [ ] 4.3 Add the option to include pins in a sent file; verify that an ordinary file contains no pin or comment text

## 5. Whole

- [ ] 5.1 Update `SKILL.md`: when to pin, look at the picture first, picture plus link in chat; verify every documented command runs
- [ ] 5.2 Run `check_viewer.mjs` on a page opened from disk and on a served one, with a copy of a library; verify all pass
