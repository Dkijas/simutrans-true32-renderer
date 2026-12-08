# Patch acceptance matrix

**Date:** 2026-12-08. **Base:** SVN r12423.

**Patches:** `patches/` (hashes in `patches/SHA256SUMS`).

**Common to every patch:**
- **Base:** SVN r12423, live HEAD on 2026-12-08. X1 and X2 apply to the XR32 tree instead, which is the branch `xr32/trunk-integration-r12423` without its last two commits.
- **Format:** `svn diff`, `-p0`, LF, 0 CR.
- **Applicability:** a fresh-export dry run with 0 fuzz and 0 offset (`evidence/patches.txt`). The control, S1 with one context line altered, is rejected.
- **Sequential application:** `evidence/series.txt` (§2).
- **Pak format and network protocol:** no patch changes either.

## 1. Patch by patch

| Field | U5 | U6 | U1 | U2 | U3 | S1 | X1 | X2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Objective | link fix `old32` → `ole32` (r12362 typo) | pak words typed `STORED_PIXVAL` | translucent red/green decode in `get_rgba()` | mask specials and translucent words used as RGB in `create_alpha_tile()` | no new special colours in `create_textured_tile()` | colour boundaries through `gfx`; fixes the dedicated-server minimap | XR32 derived terrain through optional `gfx` hooks | `xr32_images` in `simuconf.tab` |
| Files | `CMakeLists.txt` | `ground_desc.cc`, `image_reader.cc` | `image.h` | `ground_desc.cc` | `ground_desc.cc` | `gameinfo.cc`, `tabfile.cc`, `image_writer.cc`, `simgraph.h`, `simgraph0.cc`, `simgraph16.cc`, `simgraph_palette.h` (new), `simcolor.h`, `simmesg.cc` | `ground_desc.cc`, `simgraph.h`, `simgraph0.cc`, `simgraph16.cc`, `simgraph32.cc` | `environment.h/.cc`, `settings.cc`, `stlab_xr32.cc` |
| +/− | +1 −1 | +9 −9 | +2 −2 | +7 −8 | +3 −1 | +107 −45 | +20 −19 | +10 −2 |
| SHA-256 | `39a790f3…` | `b4ef3c87…` | `e817f701…` | `f6ed678a…` | `135ef5d9…` | `1090ff4b…` | `ded314e1…` | `f4af2ca8…` |
| Dependencies | none | none | none | functional: U1, for translucent mask words (none in 13 paks) | none | none | `simgraph32` (XR32 tree) | `stlab_xr32.cc` (XR32 tree) |
| Compatibility | build only | byte-identical executable | public paks: 0 words; TA fixture: 24 words | 1 mask level on pak64.german and pak48.Excentrique | pak64.german: 40 night pixels as before r12388 | wire, savegame and 16-bit picture identical on SDL and GDI-565; depth 0 and GDI-555 corrected; makeobj byte-identical | XR32 pictures identical (0 of 5,850 tile rows) | default off; old paks unchanged; key ignored by older builds |
| Tests passed | without U5 the link fails, with U5 it links (MinGW, MSVC on r12411) | identical executable; suite (testing-9 round) | unit test of 31,744 words; ground dumps of 13 paks; control | ground dumps of 13 paks; control | unit test, 20 M pairs, ground dumps, night captures = r12387 | suite 309/309 SDL3/SDL2; 48/48 16-bit frames (SDL3); wire 0/65,536; server 224/224 vs control 0/224; gdb on the r12423 server; warning sets equal | XR32 suite 309/309; identity 0 rows; X16 frames 48/48 | C1–C5; suite 309/309 |
| Risks | none known | none | paks relying on the broken decode (none found) | visible change on keyed masks (intended) | a pak that wanted lit pixels in terrain (none known) | GDI-555 builds now send RGB565 (correct); `simgraph0` slightly larger | hook semantics if prissi wants the whole mix in renderers | key name may change |
| Limitations | — | — | — | effect measured on 13 paks only | depends on r12388's intent (P1) | Windows only; no end-to-end network game; no GDI window run | XR32 tree only | XR32 tree only; Windows only |
| Rollback | revert | revert | revert | revert | revert | revert; no format version involved | revert | revert |
| Maintainer decision | — | — | — | — | **P1** | **Q3** | **Q2** | **Q5** |
| **Class** | **READY FOR REVIEW** | **READY FOR REVIEW** | **READY FOR REVIEW** | **READY FOR REVIEW** | **DEPENDENT ON MAINTAINER DECISION** | **READY WITH LIMITATIONS** | **DEPENDENT ON MAINTAINER DECISION** | **DEPENDENT ON MAINTAINER DECISION** |

**Not delivered:** the outside-map repaint (Q9) is **REQUIRES ADDITIONAL WORK**. It is one hunk of the XR32 `simview.cc`, and it needs its own patch, reproduction and identity run.

**Classified NOT RECOMMENDED:** none.

## 2. Sequential application (`evidence/series.txt`)

**Published as commits:** branch `xr32/upstream-stage-1-r12423` holds the six Standard states (one commit per patch), and `xr32/trunk-integration-r12423` ends with X1 and X2. Each state was built fresh with the tree as it is, with nothing edited at build time.

| State | Tree | Build (SHA-256) | Result |
| --- | --- | --- | --- |
| r12423 + U5 | `fd3348b8` | SDL3 `ec360704` | builds; **= r12423 built with the hand edit** (U5 is exactly that edit) |
| + U6 | `68ad38bd` | SDL3 `ec360704` | builds; **byte-identical** to the previous state (U6 no-op confirmed again) |
| + U1 | `ce17236e` | SDL3 `9237ff50` | builds |
| + U2 | `a32fb686` | SDL3 `0884108c` | builds |
| + U3 | `96f7164d` | SDL3 `15614595` | builds |
| + S1 | `7d17bfb2` | SDL3 `8834f1e3`, SDL2 `5de5d932`, depth 0 `3f5fc75e`, makeobj `38e949ef` | builds; depth 0 = S1 alone (U1–U3 are unused at depth 0); makeobj = r12423 |
| t9 + X1 | `97b56a3e` | XR32 SDL3 `d634a808`, 16-bit SDL3 `62000ecc` | builds |
| t9 + X1 + X2 | `fe8f17d6` | — | **the same tree as `proto/x-all`**, already built and tested |

**Checks across the states:**

| Check | Result |
| --- | --- |
| S1 applied alone | **the same tree as `proto/a-boundaries`** (`f44ecae9`): the delivered file is what was validated |
| Warning sets | identical in all 11 comparisons, compared without line:column (the patches shift lines). The first comparison, made with line numbers, reported 22 lines for depth 0: all were shifted line numbers of the same warnings. **Control:** two different sets (`base-none` vs `base-makeobj`) differ by 34 lines |
| Suites | `std6-s3` 309/309, `std6-s2` 309/309, `x1-X32-s3` 309/309. **Control** on `std6-s3`: FAIL [1/310] |

**Result:** no intermediate state stops compiling, and none breaks the game.

## 3. Value for Standard without XR32

| Patch | Value on its own |
| --- | --- |
| U5 | CMake builds link again (MinGW and MSVC) |
| U6 | correct typing; prepares any wider `PIXVAL` |
| U1, U2, U3 | three r12388 defects fixed; U3 visible on an official pak |
| S1 | a real dedicated-server bug fixed; no backend call outside `gfx`; makeobj independent of `PIXVAL` |
| X1, X2 | none until a 32-bit renderer is in trunk |
