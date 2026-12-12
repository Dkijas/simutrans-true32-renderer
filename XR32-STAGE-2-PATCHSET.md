# Stage 2: five small Standard patches on r12425

**Mission:** XR32-UPSTREAM-MAINTAINER-FEEDBACK-01 · **Date:** 2026-12-12 · **Base:** SVN trunk r12425

**Status:** proposals for review. None of them needs XR32 code. They are independent of "patch2" (the XR32 integration branch), which prissi said needs more time and which is not part of this set.

Files: `deliver/patches/S2-*.diff`. They use the `svn diff` layout (`Index:` lines, apply with `patch -p0` from the trunk root), LF line endings, and are hashed in `SHA256SUMS`.

Git branch: `stage2/r12425`; commits `s2/c1`…`s2/c5`.

| # | Patch | Files | Answers | What it changes for players |
| --- | --- | --- | --- | --- |
| S2-1 | `simgraph0`: `palette_lookup` returns the full RGB565 colour, and the light colours are shared in `simgraph_palette.h` | 3 (+37/−26) | #117 "why not just convert to a full pixval?" | A dedicated server's minimap preview shows real colours (0 of 4,096 wrong instead of 4,096 of 4,096) |
| S2-2 | `image_t::get_pixval(rgba, nospecial)`; the ground tiles use it | 2 (+13/−8) | #117 "nospecial flag" | nothing: the same words on 13 paksets and on all 16,777,216 colours |
| S2-3 | remove the dead `get_system_color` definitions; `RBG555` → `RGB555` guard | 5 (+1/−46) | #117 get_system_color | nothing (dead code; the guard can now fire) |
| S2-4 | message colour save/load through `gfx` accessors and `FLAGGED_PIXVAL_FLAG_SHIFT` | 2 (+10/−5) | our S1 defect at 32 bit | nothing at 16 bit (same machine code); correct savegame words at 32 bit |
| S2-5 | `gameinfo.cc` without `if constexpr`: always convert (identity for RGB565) | 1 (+8/−12) | C++14 build | nothing; one warning less (GCC `-Wc++17-extensions`, MSVC C4984) |

## 1. Applying

Each patch was checked on a fresh copy of the r12425 SVN export, which contains `src/simutrans/builder/` (16 files):

| Check | Result |
| --- | --- |
| each patch alone on r12425 | all five: rc 0, **0 fuzz, 0 offset**, no CR |
| the series S2-1…S2-5 in order | the result equals `git archive s2/tip-frozen` byte for byte (0 differences) |
| CONTROL: S2-1 with one context line altered | fuzz 1 (rejected by the zero-fuzz rule) |
| CONTROL: the series without S2-5 | 1 difference from `s2/tip-frozen` |

Log: `logs/patches.txt`.

## 2. Building

All builds are fresh and non-incremental: MinGW-w64 GCC 16.1, Release, multi-threaded, revision 12425.

**Warning sets** (line and column removed) compared with r12425:
- **S2-1 … S2-4:** identical on every backend built: SDL3, SDL2, GDI, headless and makeobj.
- **S2-5:** the set is r12425's minus exactly one warning (`gameinfo.cc: 'if constexpr' only available with -std=c++17`), on SDL3, SDL2, GDI and headless.
- **makeobj:** byte-identical to r12425's (38e949ef…). Stage 2 does not touch it.

**Binaries that do not change:**
- **S2-2:** the headless build equals S2-1's, because the depth-0 image stub ignores the flag.
- **S2-4:** the headless build equals S2-3's (35794bdc…), and SDL3 too (01f5a844…).

**MSVC 14.44:** compile only, no link, because the third-party libraries are not installed for MSVC.
- The touched units compile at depth 16 and depth 0.
- The only difference from r12425 is that C4984 disappears.

Logs: `logs/batch2.txt`, `logs/build-*.warnings`, `logs/msvc-*.log`.

## 3. Tests

| Test | r12425 | stage 2 |
| --- | --- | --- |
| automated suite (309 tests, pak64), SDL3 | 309/309 | 309/309 |
| the same, SDL2 | 309/309 | 309/309 |
| control (one injected failing test) | FAIL, as it must | — |
| server minimap, real protocol (`XR32-SIMGRAPH0-COLOR-PRECISION.md`) | 4,096 of 4,096 wrong | 0 |
| ground tiles, 13 paksets (`XR32-NOSPECIAL-IMPLEMENTATION.md`) | reference | 0 words differ |
| message colour word, unit (`XR32-UPSTREAM-MERGED-PATCH-ANALYSIS.md` §3) | reference | equal on 4,194,304 cases |

## 4. Formats

| Format | Change |
| --- | --- |
| network (`NETWORK_VERSION`, gameinfo layout) | none: 4,096 RGB565 words, as before |
| savegame | none: the message colour word is bit-identical at 16 bit |
| pak | none |

## 5. Order and independence

**Measured:** each patch applies alone on r12425, and the builds were done in series order (c1, c1+c2, …).

**Reasoning, not built alone:** no patch uses a symbol another one introduces. S2-1 is the one with a visible effect, so it can go first. S2-3 and S2-5 are clean-ups and can be taken or left.
