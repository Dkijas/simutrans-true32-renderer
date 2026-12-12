# What r12424/r12425 merged, and what it means for a 32-bit build

**Mission:** XR32-UPSTREAM-MAINTAINER-FEEDBACK-01 · **Date:** 2026-12-12

**Compared:**
- our stage-1 branch `xr32/upstream-stage-1-r12423` (645575d, published 2026-12-08);
- the LF export of SVN r12425 (`svn-r12425` = fe7b949, tree 56d4e162).

Raw evidence: `logs/stage1-vs-r12425.diff`, `logs/svn-log-12424-12425.txt`.

## 1. Mapping

`git diff pub/upstream-stage-1-r12423 svn-r12425` touches exactly five files. Everything else in stage 1 is in the trunk byte for byte.

| Stage-1 patch | In r12425 | Notes |
| --- | --- | --- |
| U5 (`ole32`) | verbatim | |
| U6 | verbatim | |
| U1 | verbatim | |
| U2 `create_alpha_tile()` | verbatim | |
| U3 `create_textured_tile()` | verbatim | |
| S1 colour boundaries through gfx | **modified** in `gameinfo.cc`, `simgraph0.cc`, `simgraph16.cc`, `simconst.h`, `simsys.h` | see §2 |

## 2. prissi's modifications of S1

| File | Change | 16-bit build | 32-bit build (XR32) |
| --- | --- | --- | --- |
| `simgraph16.cc` | `rgb_to_pixval` is computed inline (RGB565) instead of calling `get_system_color`. The 12 other calls (7 system colours, 5 palette tables) use it. The run-time 15/16-bit probe, the 14th call, is removed. `#ifdef RBG555 #error` is added. | Same colours as before (RGB565). **The guard is misspelt:** `RBG555` is never defined, so the `#error` can never fire (fixed in S2-3). | not compiled |
| `simgraph0.cc` | `rgb_to_pixval` / `get_pixval_rgb` become RGB565 instead of the nearest palette index. | `palette_lookup` still returns the **index**. A headless server therefore mixes the two meanings, and its minimap preview shows palette indices: 4,096 of 4,096 words differ from a graphical server, measured end to end (fixed in S2-1). | not compiled |
| `simsys.h`, `simsys_*.cc` | `get_system_color` is no longer declared. Its four definitions stay. | nothing calls them: dead code (removed in S2-3) | **XR32 no longer compiles:** `simgraph32.cc` had 12 calls (adapted in A1) |
| `simconst.h` | The commented `//#define RGB555` is removed. | RGB555 builds are no longer offered | — |
| `gameinfo.cc` | `if constexpr (sizeof(PIXVAL) != 2)`: convert at other depths, send the raw PIXVAL at 16 bit. | Correct once simgraph0 has full RGB565 (S2-1). `if constexpr` is C++17, but CMake builds C++14: one new warning with GCC and C4984 with MSVC (removed in S2-5). | converts: correct |

## 3. What does affect a 32-bit build, and it was ours

The message-colour save/load in `simmesg.cc` comes from **our S1** and is in r12424 unchanged:

```cpp
SAVED_PIXVAL saved = (color & PLAYER_FLAG) ? (SAVED_PIXVAL)color
	: (SAVED_PIXVAL)( (color & ~0xFFFFu) | rgb888_to_rgb565( gfx->get_pixval_rgb( (PIXVAL)(color & 0xFFFFu) ) ) );
```

It assumes that the colour is the low 16 bits and the draw flags sit at bits 19–23. Both hold for a 16-bit PIXVAL. In the XR32 tree, a FLAGGED_PIXVAL is 64 bit, with the ARGB8888 colour in the low 32 bits and the flags at bits 35–39.

The XR32 branch never used this code: it had its own helpers. That is why our own validation did not catch it.

**Unit test** (`tools/unit/msgword_test.cpp`):
- It compiles the r12425 expression against the XR32 `simcolor.h`.
- Every flag combination × every colour is compared with the helpers the XR32 branch used.

| Variant | Cases | Save mismatches | Load mismatches |
| --- | --- | --- | --- |
| r12425 expression at 32 bit | 18,874,368 | **16,777,216** | **2,031,616** |
| S2-4 at 32 bit (FLAG_SHIFT 16) | 18,874,368 | 0 | 0 |
| S2-4 at 16 bit vs r12425 at 16 bit | 4,194,304 | 0 | 0 |
| MUTANT (control) at 32 bit | 18,874,368 | 16,252,928 | 2,031,616 |
| MUTANT (control) at 16 bit | 4,194,304 | 2,031,616 | 0 |

Trees: frozen `s2/tip-frozen` and `x3r/tip-frozen`. Test sha256 `0e48eacb…`, log `logs/unit-msgword.txt`.

**S2-4** writes the same thing through the gfx accessors and one constant, `FLAGGED_PIXVAL_FLAG_SHIFT`: 0 at 16 bit, 16 at 32 bit.

**At 16 bit it changes no machine instruction:**
- `simmesg.cc` was compiled at -O3 from the trees before and after S2-4, with the build's flags.
- The object code is identical.
- The control at -O0 differs, which shows the two sources really differ (`logs/objcmp-simmesg.txt`).
- The full headless builds are byte-identical too (35794bdc…).

## 4. "Should not affect the 32 build"

| Part of r12424/r12425 | Effect on a 32-bit build |
| --- | --- |
| simgraph0/16 changes (what #118 refers to) | **none**: neither file is compiled into it |
| `simsys.h` without `get_system_color` | **compile error** in `simgraph32.cc`. Loud; adapted in A1 |
| `gameinfo.cc` `if constexpr` | correct at 32 bit (it converts) |
| `simmesg.cc` (our S1, unchanged by prissi) | **wrong at 32 bit**, silently. Fixed in S2-4 + A2 |

## 5. Consequence for the XR32 tree

The XR32 branch was rebased onto r12425 plus stage 2 (`x3/tip-frozen`).

- **Merge conflicts:** resolved in favour of upstream for `simgraph_palette.h`, `gameinfo.cc` and `simmesg.cc`.
- **A1:** `simgraph32_rgb_to_pixval` takes the place of the backend function.
- **A2:** `FLAGGED_PIXVAL_FLAG_SHIFT` is 16 at 32 bit. Six private XR32 colour helpers in `simcolor.h` are deleted, because upstream now has the same conversions. The day light colours are shared with simgraph16.

The XR32 tree no longer keeps its own copy of anything upstream already has.
