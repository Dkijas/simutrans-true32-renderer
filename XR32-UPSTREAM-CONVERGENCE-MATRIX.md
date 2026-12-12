# Convergence matrix: every published patch against SVN r12425

**Mission:** XR32-UPSTREAM-MAINTAINER-FEEDBACK-01 · **Date:** 2026-12-12

**Reference:** SVN trunk r12425, the live HEAD on 2026-12-12.

**Classes:**
- **MERGED UPSTREAM:** in the trunk as proposed.
- **SUPERSEDED BY UPSTREAM:** the trunk has its own version; ours is dropped.
- **ADAPT:** changed to fit the trunk.
- **RETAIN:** unchanged.
- **PARTIAL:** part merged, part still proposed.
- **WAITING FOR REVIEW**.
- **DROP**.

**Patch identity:** the rebased XR32 commits were compared with the published ones by `git patch-id --stable`.

## 1. Stage 1 (published `xr32/upstream-stage-1-r12423`)

| Patch | Class | Where now |
| --- | --- | --- |
| U1 `get_rgba()` translucent decode | MERGED UPSTREAM | r12424 |
| U2 `create_alpha_tile()` special/translucent words | MERGED UPSTREAM | r12424; expressed through `nospecial` in S2-2 (same words) |
| U3 `create_textured_tile()` no new special colours | MERGED UPSTREAM | r12424; expressed through `nospecial` in S2-2 (same words) |
| U5 CMake `ole32` | MERGED UPSTREAM | r12424 |
| U6 `STORED_PIXVAL` | MERGED UPSTREAM | r12424 |
| S1 colour boundaries through gfx | **PARTIAL** | r12424, with prissi's changes. The rest is proposed as S2-1 (simgraph0 palette), S2-3 (dead code, guard), S2-4 (our 32-bit message-colour defect) and S2-5 (C++14) |

## 2. New, from the review

| Patch | Class |
| --- | --- |
| S2-1 simgraph0 full colour | WAITING FOR REVIEW |
| S2-2 `nospecial` (prissi's suggestion) | WAITING FOR REVIEW |
| S2-3 remove dead `get_system_color`, RGB555 guard | WAITING FOR REVIEW |
| S2-4 `simmesg` through gfx accessors | WAITING FOR REVIEW |
| S2-5 `gameinfo` without `if constexpr` | WAITING FOR REVIEW |

## 3. XR32 tree (published `xr32/trunk-integration-r12423`, 19 commits on r12423)

| Published | Rebased | Class | Notes |
| --- | --- | --- | --- |
| 245ca9b XR32 testing-2 source | 7d46d65 | **ADAPT** | The only commit whose content changed: 354 lines of diff. Conflicts are resolved by taking the trunk's `simgraph_palette.h`, `gameinfo.cc` and `simmesg.cc`; the light tables stay in `simgraph32.cc` |
| ↳ its private colour helpers in `simcolor.h` (6 functions) | — | **SUPERSEDED BY UPSTREAM** | deleted in A2; the trunk's `rgb888_to_rgb565` / `rgb565_to_rgb888` and the gfx accessors do the same |
| ↳ its 32-bit branches of `get_system_color` in `simsys_*` | — | **SUPERSEDED BY UPSTREAM** | the trunk removed the declaration; S2-3 removes the definitions |
| ↳ its `gameinfo.cc` and `simmesg.cc` versions | — | **SUPERSEDED BY UPSTREAM** | trunk version + S2-4/S2-5 |
| ↳ its own `display_day_lights` copy | — | **SUPERSEDED BY UPSTREAM** | shared table in `simgraph_palette.h` (S2-1, A2) |
| 55305b0 whole screen dirty on night/colour change | 07a9168 | RETAIN | patch-id identical |
| f9cc8ef screen texture unblended | cec82d7 | RETAIN | identical |
| f13db7c `draw_rect` marks tiles | 690b12b | RETAIN | identical |
| 7fe7162 upload only dirty tiles | b3b3ffa | RETAIN | identical |
| 8f6de6d A4 coast water | 211f4ba | RETAIN | identical |
| 9de95c2 A4 clean-up | 8d4d98c | RETAIN | identical |
| 3f9e7bc A4 stage texture kept | f53d26e | RETAIN | identical |
| 87a3c5b translucent special-colour company colour | d0f6b3f | RETAIN | identical |
| 1579660 A11 coast outline | c74083c | RETAIN | identical |
| 8392f65 A12-A climate/snow tiles | b7eeb39 | RETAIN | identical |
| 304abcb A12-B light map | 2a868d2 | RETAIN | identical |
| e3006a0 A12-C exact special greys | 6797de3 | RETAIN | identical |
| 12913f5 A12-D exact special colours | 5645f22 | RETAIN | identical |
| 520b7d5 A4-K coast with special light map | 6244f4e | RETAIN | identical |
| c58c832 A12-P1 raster reuse | bbe26dc | RETAIN | identical |
| 1c69275 TCC-R zoom key share | f14c875 | RETAIN | identical |
| b2d7b8a X1 ground hooks (review prototype) | 6b261a5 | WAITING FOR REVIEW | identical; part of "patch2" |
| 6d00fa1 X2 `xr32_images` in `simuconf.tab` (review prototype) | 973a98f | WAITING FOR REVIEW | identical; part of "patch2" |

## 4. New XR32 commits

| Commit | Class | Content |
| --- | --- | --- |
| A1 4989069 | ADAPT | `simgraph32_rgb_to_pixval` replaces `get_system_color` (12 calls) |
| A2 6afe774 | ADAPT | `FLAGGED_PIXVAL_FLAG_SHIFT` 16; private helpers and light copy deleted |
| R1 e9423b9 | ADAPT (names only) | `stlab_*` → descriptive names |
| R2 80fabc6 | ADAPT | `MAKEOBJ_XR32_*` variables; `STLAB_*` kept as a deprecated alias |
| R3 5a6767c | DROP | a declaration nothing defined or called |

**Correction during this mission:** A1 was first committed as b67176d, which defined `simgraph32_rgb_to_pixval` after its first use. That breaks every 32-bit build.

- The defect was caught by the first 32-bit build.
- The series was rebuilt with the definition moved (`tools/fix_a1.py`; A1 = 4989069). The later commits were cherry-picked without conflict.
- R1 was re-verified on its new parent.
- The first series is kept under its tags (`x3/*`, `x3r/*`), never published.

**Where the 32-bit build starts:** the series compiles at 32 bit from **A2** (6afe774) onward. Measured:
- A1 alone (4989069) fails, because `display_day_lights` is defined twice: on stage 2 the table is in `simgraph_palette.h`, and A2 removes simgraph32's copy.
- The 19 rebased commits before it call `get_system_color`, which r12425 no longer declares.

They are kept as separate commits, with identical patch-ids, so each one can be traced to the published history. They are not meant to be built on their own. If the maintainers prefer a bisectable series, A1+A2 can be folded into the first commit.

## 5. "patch2"

**Inferred, not stated by prissi:** "patch2" is item 2 of post #116, the trunk-integration branch.

This mission does not treat it as approved. It is offered again, rebased and renamed, as `xr32/maintainer-review-r12425`. In the meantime, stage 2 (§2) is the part that does not depend on it.
