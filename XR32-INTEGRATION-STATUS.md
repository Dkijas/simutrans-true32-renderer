# XR32 integration status after the review of December 2026

**Mission:** XR32-UPSTREAM-MAINTAINER-FEEDBACK-01 · **Date:** 2026-12-12 · **Trunk:** SVN r12425

This is the state of our proposals, not a statement about the trunk's plans. Only the maintainers decide what is integrated.

## 1. Where each part is

| Part | State | Reference |
| --- | --- | --- |
| Stage 1 (U1, U2, U3, U5, U6, S1) | **in the trunk**, r12424/r12425; S1 with prissi's changes | `XR32-UPSTREAM-MERGED-PATCH-ANALYSIS.md` |
| Stage 2 (S2-1 … S2-5), Standard only | **proposed**, waiting for review | `XR32-STAGE-2-PATCHSET.md` |
| XR32 tree ("patch2"): 32-bit renderer, XR32 image nodes, X1 ground hooks, X2 `xr32_images` key | **proposed**, waiting for review ("patch2 needs more time") | `XR32-UPSTREAM-CONVERGENCE-MATRIX.md` |
| testing-8 (public pre-release) | unchanged | — |
| testing-9 | not published | — |

## 2. What the XR32 tree no longer carries

After the rebase onto r12425 plus stage 2, the tree drops everything the trunk now does itself:
- **colour conversions:** the six private helpers in `simcolor.h` are gone; the tree uses `rgb888_to_rgb565`, `rgb565_to_rgb888` and the gfx accessors;
- **`get_system_color`:** neither declared, defined nor called;
- **the light colours:** one table, shared in `simgraph_palette.h`;
- **`gameinfo.cc` and `simmesg.cc`:** the trunk's code plus S2-4/S2-5; no XR32 variant;
- **`stlab_` names:** none, apart from the deprecated makeobj variable aliases.

What remains XR32-specific:
- the 32-bit renderer `simgraph32.cc`;
- the image node (`xr32_image*`) and the makeobj writer (`xr32_writer`, `xr32_semantic*`, `mres_writer`);
- the derived-ground hooks (X1);
- the `xr32_images` configuration key (X2);
- the `FLAGGED_PIXVAL_FLAG_SHIFT` value of 16 at 32 bit.

## 3. Open questions for the maintainers

Carried over from the previous review package, still open:
- **Q3:** special colours in composed terrain.
- **P1:** the minimap pixel representation.

From this mission:

| # | Question | Our default until decided |
| --- | --- | --- |
| F1 | Should the old `STLAB_*` makeobj variable names be kept for a release, or removed now? | kept, with a deprecation warning |
| F2 | The XR32 CMake honours `SIMUTRANS_TRUE32` only for SDL2/SDL3. With GDI it silently builds 16 bit. Warn, stop, or add 32-bit GDI? | unchanged; documented |
| F3 | `#ifdef NC_POLICY16` in `simgraph32.cc` is a dormant negative control for our identity harness (compiles to nothing). Keep or remove for the trunk? | kept |

## 4. What this mission did not do

- **Publication:** no SVN commit, no forum post, no mail, no pull request.
- **Earlier work:** testing-8 and the earlier review branches are untouched, and nothing was force-pushed.
- **Scope:** no new XR32 features, no OpenGL, no dynamic lighting.
- **Platforms:** no Linux, macOS, ARM64 or Android build; MSVC was checked at compile level only.
- **Open measurement:** the memory growth question (9–13 MB/h in earlier long sessions) remains open. This mission did not measure it.
