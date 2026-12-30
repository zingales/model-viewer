# Design

## Context

Model files are named by a hash of their content. Shapes and change levels come from saved results, so they repeat exactly. Texture data is compressed again on every build, and gzip writes the current time into its header. `serve.py` decides whether a page is running by asking `127.0.0.1` only; the Tailscale helper is a separate process that can end on its own.

## Goals / Non-Goals

**Goals:** stable names for unchanged models; honest `status` and `start`.

**Non-Goals:** smaller downloads for a changed model (see `send-only-new-versions`); restarting the page by itself after the computer restarts.

## Decisions

- **Write zero as the gzip time in the texture data.** Hashing only the uncompressed data was the alternative, but identical bytes are simpler and also stop the repeated files.
- **Leave the other two gzip calls alone for now.** Their results are saved, so they repeat. Changing them would make every model of every library rebuild once. `send-only-new-versions` replaces that code and will fix them there. Until then, a model gets a new name if the saved results are deleted.
- **Test the address from this computer.** The request goes through the Tailscale helper, so it fails when the helper is gone. It cannot prove that another device has a connection, so the wording is "answers at its address".
- **Under WSL, use the Windows `curl.exe` for that request**, because WSL may not know Tailscale names.
- **The page itself says whether its own Tailscale helper is alive.** Then a shared port with no helper of its own must belong to someone else. Comparing process numbers was the alternative, but those get reused and differ under WSL. `start` never ends a program that the page did not start.
- **Skip any system proxy**, which would give wrong answers for a private address.

## Risks / Trade-offs

- [Tailscale needs a moment after starting] -> try for several seconds before calling it a failure.
- [`start` after an update restarts the page] -> already happens today; the link stays the same.
