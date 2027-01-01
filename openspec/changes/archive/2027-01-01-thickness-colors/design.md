# Design

## Context

The page already holds each version's exact triangles and draws them in up to five color groups for "Show changes". Models have up to 3 million triangles.

## Goals / Non-Goals

**Goals:** see thin and thick areas at a glance, and trust the numbers.

**Non-Goals:** measuring gaps, judging printability, changing the models.

## Decisions

- **Measure straight through, against the surface's direction.** It matches what a caliper reads on a blade or plate, and is easy to check. The biggest ball that fits inside was the alternative: it gives nearly zero along every sharp corner, also of thick blocks, which would color the whole model.
- **Count surfaces on the way.** Going into a part adds one, coming out takes one away, and the far side is where the count reaches zero. That handles parts that overlap.
- **Measure in the page, in the background, when asked.** The result is not stored, so builds, downloads and sent files stay the same. Measuring during the build was the alternative: it would add a wait and data for every version, also those nobody looks at. If the trial below is too slow, go back to that one.
- **Measure at each triangle's center, and color big triangles in pieces.** Where a limit runs through a big triangle, it is split into small pieces, for the colors only. Coloring a whole triangle by its thinnest corner was tried first: it made a whole coarse blade red because of its sharp edge.
- **Say when a mesh isn't closed.** On a line through an open mesh the count of surfaces doesn't add up, and the answer can be wrong. A thousand spots are tried first; if more than 1 in 100 is bad, every line is tested, bad ones count as not measured, and the label says how much that is.
- **Color by the rounded number.** 1.297 reads 1.30 at the pointer, so it counts as 1.3.
- **Split the search boxes by surface size.** Equal halves were tried first: two to four times slower, most of all on figures with many overlapping sheets.
- **Standard limits:** 0.4, 0.8, 1.3 and 3 when the unit is mm; otherwise the library has to set them. Setting: `thin_levels`, next to `change_levels`.
- **"Thickness" and "Show changes" can't both be on,** since both color the surface. Turning on one turns off the other.
- **Textured versions** show in plain thickness colors while it is on.

## Risks / Trade-offs

- [Too slow or too much memory for 3 million triangles] -> trial first. Go on only if a large version takes under about 20 seconds on this computer and a phone fails politely.
- [Near the edge of a slanted surface, straight through is longer than the thinnest way] -> the number at the pointer shows what was measured; SKILL.md says so.
- [Parts thickened without merging have thin layers with hairline gaps behind them, which show as red flecks] -> they are in the model, so they stay; SKILL.md explains them.
- [Thin is not the same as unprintable] -> the legend says what the colors don't show.

## Open Questions

- Should the pointer's number also be there while "Thickness" is off? Left out unless the user asks.
