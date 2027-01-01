# Tasks

## 1. Trial

- [x] 1.1 Measure a plate, a wedge, a tube, two overlapping boxes and an open surface with known sizes in the page's own language; verify against the known numbers
- [x] 1.2 Time it on a version with 3 million triangles and compare some points with a separate measuring script; stop and report if it takes over about 20 seconds or the numbers differ

## 2. Page

- [x] 2.1 Measure in the background with progress and a way to stop; verify that the model still turns meanwhile
- [x] 2.2 Add the button, colors, legend and limits; verify colors can be told apart by someone who is color blind
- [x] 2.3 Show the number at the pointer and at a tap
- [x] 2.4 Pass `thin_levels` from the library; verify with limits for the library, for one model, and none

## 3. Whole

- [x] 3.1 Extend `check_viewer.mjs` with a model of known thickness; run it on a page opened from disk and on a served one, and at phone size
- [x] 3.2 Look at pictures of two real models and compare thin areas with earlier measurements
- [x] 3.3 Update `SKILL.md`: the button, the setting, and what the colors don't show
- [x] 3.4 Let a library turn thickness off; verify that the button is gone, and that one model can still have it
