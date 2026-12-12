# get_system_color → gfx->rgb_to_pixval

**Mission:** XR32-UPSTREAM-MAINTAINER-FEEDBACK-01 · **Date:** 2026-12-12

**Review point (#117):** "All get_system_color should be converted to gfx->rgb_to_pixval(rgb888) I think after introducing this routine."

## 1. Inventory

| Tree | Declaration | Definitions | Calls |
| --- | --- | --- | --- |
| r12423 (before) | `simsys.h` | `simsys_{posix,s2,s3,w}.cc` | simgraph16 ×13, `tabfile.cc` ×1 |
| r12425 (trunk) | **none** | the same 4, now dead | **0** |
| stage 2 (`s2/tip-frozen`) | none | **none** (S2-3) | 0 |
| published XR32 candidate (`xr32/trunk-integration-r12423`) | `simsys.h` | 4 | simgraph16 ×13, simgraph32 ×12, `tabfile.cc` ×1 |
| new XR32 candidate (`x3r/tip-frozen`) | none | none | **0** |

`git grep -c get_system_color` on each ref. In r12425, `tabfile.cc` calls `gfx->rgb_to_pixval(col)` instead (from S1).

## 2. Standard (S2-3, de2d014)

- **The four dead definitions are removed:** `simsys_posix.cc`, `simsys_s2.cc`, `simsys_s3.cc` and `simsys_w.cc`. Nothing called them in r12425. The SDL2 one even allocated and freed an `SDL_PixelFormat` on every call.
- **The guard `#ifdef RBG555` in `simgraph16.cc` becomes `#ifdef RGB555`,** so the `#error` prissi added can actually fire.

**Builds:** MinGW SDL3, SDL2, GDI and headless at c3: rc=0, with the same warning set as r12425. MSVC 14.44 compiles at depth 16 and depth 0; this is compile level only.

## 3. XR32 (A1, b67176d)

- **New `simgraph32_rgb_to_pixval(rgb888_t)`:** returns `0xFF000000 | r<<16 | g<<8 | b`. It is installed as the `rgb_to_pixval` entry of simgraph32's gfx table.
- **Every call replaced:** the 12 calls (7 system colours, 5 palette tables) use it.
- **The 16-bit-policy line** of the native-colour path becomes `simgraph32_rgb_to_pixval(rgb565_to_rgb888(rgb888_to_rgb565(simgraph32_get_pixval_rgb(*src++))))`.

**Why the result cannot change:** at `COLOUR_DEPTH == 32`, the SDL3, SDL2 and GDI backends defined `get_system_color` with exactly this expression. It is quoted from `pub/trunk-integration-r12423`:

```cpp
return 0xFF000000u | ((uint32)col.r << 16) | ((uint32)col.g << 8) | (uint32)col.b;
```

The posix (headless) definition returned 1, but no 32-bit headless configuration exists.

**Measured:**
- The XR32 pixel identity of the new candidate against the published one is in `XR32-MAINTAINER-FEEDBACK-VALIDATION.md` §4.
- After the change, `git grep get_system_color` on `x3r/tip-frozen` finds nothing.

## 4. Not changed

The backends no longer convert colours at all; only the renderer does. No backend needed a different pixel format: all of them present ARGB8888 at 32 bit and RGB565 at 16 bit.
