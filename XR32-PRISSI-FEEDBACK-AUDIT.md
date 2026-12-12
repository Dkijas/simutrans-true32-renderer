# prissi's review of 9–10 December 2026: point-by-point audit

**Mission:** XR32-UPSTREAM-MAINTAINER-FEEDBACK-01 · **Date:** 2026-12-12 · **Base:** SVN trunk r12425 (live HEAD on 2026-12-12)

**Source:** forum topic 24081, posts #117 (9 Dec) and #118 (10 Dec), read on 2026-12-12 (`logs/forum-24081-115-119.txt`).

**Scope:** every point of the review, what was done about it, where the evidence is, and what remains open. Nothing here is an official decision. Every change below is a proposal for review.

## 1. What upstream did

| SVN | Author, date | Content |
| --- | --- | --- |
| r12424 | prissi, 2026-12-10 | "Patch 1 to prepare for 32 bit support", 15 files |
| r12425 | prissi, 2026-12-10 | "ADD missing palette file" (`simgraph_palette.h`) |

Compared with the stage-1 branch we published (`xr32/upstream-stage-1-r12423`), r12425 differs in exactly five files: `gameinfo.cc`, `simgraph0.cc`, `simgraph16.cc`, `simconst.h` and `simsys.h`.

- **U1, U2, U3, U5 and U6** were merged verbatim.
- **S1** was merged with prissi's changes.

The detailed analysis is in `XR32-UPSTREAM-MERGED-PATCH-ANALYSIS.md`.

## 2. The points

| # | Review point (quoted) | What was done | Evidence | Status |
| --- | --- | --- | --- | --- |
| 1 | "All get_system_color should be converted to gfx->rgb_to_pixval(rgb888) I think after introducing this routine." | **Standard (S2-3):** r12425 has no caller left. The four dead definitions in `simsys_{posix,s2,s3,w}.cc` are removed.<br>**XR32 (A1):** the 12 calls in `simgraph32.cc` go through the new `simgraph32_rgb_to_pixval`, which is also the `rgb_to_pixval` entry of its gfx table. | `XR32-GET-SYSTEM-COLOR-MIGRATION.md` | **Done** in both trees |
| 2 | "Also, I do not understand the code for zero depth, why not just convert to a full pixval?" | **S2-1:** simgraph0's `palette_lookup` now returns the full RGB565 colour, the same one simgraph16 draws. `palette_indexof` searches through it.<br>The light colours of the palette are shared with simgraph16 in `simgraph_palette.h`. | `XR32-SIMGRAPH0-COLOR-PRECISION.md`: real server, real client, 0 of 4,096 minimap pixels differ from a graphical server (r12425: 4,096 of 4,096) | **Done** |
| 3 | Remainder of #117 (paraphrased): the zero-depth renderer could lose precision for server maps; minimap factory colours can be any colour. | simgraph0 keeps RGB565 end to end: `rgb_to_pixval`, `get_pixval_rgb` and `palette_lookup`. The gameinfo stream carries RGB565 at every depth (S2-5). | same document | **Done** for the colours in the measured savegame. Factory colours outside it: see that document §5 |
| 4 | "For the ground renderer, one should rather add "nospecial flag" and use the routine from the image." / "If the flag is true, the special colors get converted as rgb." | **S2-2:** `image_t::get_pixval(RGBA, bool nospecial = false)`. With the flag, the special-colour loops are skipped and the colour is converted as RGB. Both ground-tile conversions in `ground_desc.cc` pass `true`. | `XR32-NOSPECIAL-IMPLEMENTATION.md`: ground tiles dumped on 13 paksets | **Done**. It is **not** assumed to be U3: see that document §4 |
| 5 | "Otherwise patch1 is ok, I think." / "Ok patch 1 committed with slight changes inside simgraph0/16. Should nto affect the 32 build." | Verified rather than assumed.<br>**prissi's changes in simgraph0/16 do not affect a 32-bit build:** neither file is compiled into it.<br>**Removing `get_system_color` from `simsys.h` does affect it:** XR32 no longer compiles until A1. This is a loud failure, not a silent one.<br>**A defect of ours, merged verbatim:** S1's message-colour save/load in `simmesg.cc` is correct only for a 16-bit PIXVAL. Against a 32-bit PIXVAL, a unit test gives 16,777,216 wrong saved words and 2,031,616 wrong loads out of 18,874,368 cases. We missed it because the XR32 tree used its own helpers there.<br>**S2-4** expresses the same save/load through the gfx accessors and one constant. At depth 0 its -O3 machine code is identical to r12425's; at 32 bit it is correct. | `XR32-UPSTREAM-MERGED-PATCH-ANALYSIS.md` §3 | **Our fix of our defect**, needs review |
| 6 | "patch2 needs more time for me." | Not treated as approved.<br>The XR32 tree is rebased onto r12425 plus stage 2 and cleaned up.<br>A smaller stage 2 is offered first: five Standard commits that need no XR32 code. | `XR32-STAGE-2-PATCHSET.md`, `XR32-INTEGRATION-STATUS.md` | **Waiting for review** |
| 7 | "filenames starting with "stlab_" are nondescriptive and are better renamed to something that has a meaning to a human." | **R1:** 14 files and 223 identifiers renamed, names only. Proven token for token with comments removed: 85,835 tokens, and a mutant makes the check fail.<br>**R2:** the four makeobj variables get `MAKEOBJ_XR32_*` names, and the old `STLAB_*` names still work with a warning.<br>**R3:** one dead declaration removed. | `XR32-PRODUCTION-NAMING-CLEANUP.md` | **Done** in the XR32 candidate |

## 3. Also found while doing this

- **r12425 `simgraph16.cc`:** the guard is spelled `#ifdef RBG555`, so the RGB555 branch can never be compiled. Fixed as `RGB555` in S2-3.
- **r12425 `gameinfo.cc`:** it uses `if constexpr`, which is C++17, while CMake builds C++14. This adds one warning with GCC (`-Wc++17-extensions`) and C4984 with MSVC. S2-5 removes it: the loop now always converts, which is the identity for an RGB565 PIXVAL.
- **Our own leftovers:** the XR32 makeobj writer still carried "NOT FOR COMMIT / Laboratory only" labels from its lab days. They are replaced by "Under review; not part of the trunk." (R1, comments only).

## 4. Not done, on purpose

- **No SVN commit, no forum post, no mail.** Nothing is presented as integrated.
- **No new XR32 features**, and no OpenGL or dynamic lighting.
- **testing-8 is untouched and testing-9 is not published.** The previous review branches stay as they are.
