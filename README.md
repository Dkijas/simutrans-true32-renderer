# XR32 towards Simutrans Standard — review package

**For:** prissi, as maintainer, and any Simutrans developer. **Base:** SVN trunk **r12423** (HEAD on 2026-12-08).

**Status:** a proposal for review. Nothing here is committed to SVN, approved, or asked to be merged as a whole. Whether any of it goes into trunk is prissi's decision.

## What this package is

This package follows prissi's notes in the forum thread "Simutrans 32-bit graphics" (#107, #109, #114). It asks one question: what does Simutrans Standard need so that a 32-bit renderer (XR32) could one day live beside `simgraph16` without a separate fork? It holds:
- a measured audit;
- eight small patches;
- the decisions that are the maintainer's to take.

## Start here

**Ready for independent review** (each one alone, no decision needed):

| Patch | What | Commit |
| --- | --- | --- |
| **U5** | CMake: `old32` → `ole32` (CMake cannot link on MinGW or MSVC without it) | [f2c2f60](https://github.com/Dkijas/simutrans-true32-renderer/commit/f2c2f60a20621f7c922f580c66c06990785079a7) |
| **U6** | pak words typed `STORED_PIXVAL` (byte-identical executable) | [a6eaa4c](https://github.com/Dkijas/simutrans-true32-renderer/commit/a6eaa4cf891b7bd3e6c0740967b8c42271d8cca9) |
| **U1** | `get_rgba()` decodes translucent red and green | [1f7a657](https://github.com/Dkijas/simutrans-true32-renderer/commit/1f7a6577be76a83a3450dd4d1b5c4ffccc60b1f0) |
| **U2** | `create_alpha_tile()` uses special and translucent mask words | [549e9d0](https://github.com/Dkijas/simutrans-true32-renderer/commit/549e9d09002747c9930e99099414a7fb3e6f16b0) |

**Priority decisions** (`MAINTAINER-DECISIONS.md` §A):

| Decision | Patch | Question | Commit |
| --- | --- | --- | --- |
| **P1** | U3 | Were special colours in composed terrain intended by r12388, or is the old "never special" rule right? | [b43eece](https://github.com/Dkijas/simutrans-true32-renderer/commit/b43eece6e95e8e9b9196f7fabf24992d2ffef863) |
| **Q3** | S1 | Is a fixed RGB565 word, built through `gfx`, acceptable for the server-list minimap and for saved message colours? (S1 also fixes dedicated servers sending palette indices as minimap colours) | [645575d](https://github.com/Dkijas/simutrans-true32-renderer/commit/645575d2c5d0c5fbb5eb5a00d50aa98c35bdef75) |

## Branches

| Branch | Content | Compare against r12423 |
| --- | --- | --- |
| [`xr32/upstream-stage-1-r12423`](https://github.com/Dkijas/simutrans-true32-renderer/tree/xr32/upstream-stage-1-r12423) | **Standard only**: the six patches U5, U6, U1, U2, U3, S1 as six commits on r12423, with **no XR32 code** | [r12423 … stage 1](https://github.com/Dkijas/simutrans-true32-renderer/compare/7aee7fd82a45237ee88d42e670216abdf07cd3a9...645575d2c5d0c5fbb5eb5a00d50aa98c35bdef75) |
| [`xr32/trunk-integration-r12423`](https://github.com/Dkijas/simutrans-true32-renderer/tree/xr32/trunk-integration-r12423) | the full XR32 candidate on r12423: the XR32 testing-9 commits, then X1 and X2 | [r12423 … XR32 + X1 + X2](https://github.com/Dkijas/simutrans-true32-renderer/compare/7aee7fd82a45237ee88d42e670216abdf07cd3a9...6d00fa113c4a40df6357842f70c3e8c82cbbc62d); [X1 + X2 only](https://github.com/Dkijas/simutrans-true32-renderer/compare/1c69275e58f3b902cce90e0df2aa31c9b6f666fa...6d00fa113c4a40df6357842f70c3e8c82cbbc62d) |
| [`xr32/maintainer-review-r12423`](https://github.com/Dkijas/simutrans-true32-renderer/tree/xr32/maintainer-review-r12423) | this package (documents, the eight patch files, evidence) | [download as zip](https://github.com/Dkijas/simutrans-true32-renderer/archive/refs/heads/xr32/maintainer-review-r12423.zip) |

**r12423 itself:** commit [7aee7fd](https://github.com/Dkijas/simutrans-true32-renderer/commit/7aee7fd82a45237ee88d42e670216abdf07cd3a9). It is an `svn export` of trunk r12423, unmodified, and is the parent of both code branches.

**The commits carry exactly the tested trees.** For every commit, the git tree hash equals the tree that was built and tested:
- stage 1 ends on tree `7d17bfb2`;
- the XR32 candidate ends on tree `fe8f17d6`;
- r12423 is tree `16159928`.

## Reading order (about 15 minutes)

1. `EXECUTIVE-SUMMARY.md`: ten questions, ten short answers.
2. `PATCH-INDEX.md`: the eight patches, one line each, with their state.
3. `MAINTAINER-DECISIONS.md`: Q1–Q9 and P1, split into "needed for the first patches" and "can wait".
4. The patches themselves (`patches/`), or the commits above.

**For more detail:**
- `ACCEPTANCE-MATRIX.md`: every patch, field by field, and the sequential build;
- `ARCHITECTURE-OVERVIEW.md`: where `PIXVAL` matters and what already works;
- `INTEGRATION-ORDER.md`: a possible order of steps, each one reversible;
- `VALIDATION-SUMMARY.md` and `PERFORMANCE-AND-MEMORY.md`: what was tested and how;
- `KNOWN-LIMITATIONS.md`: what was **not** verified;
- `REPRODUCTION-GUIDE.md`: how to repeat the checks;
- `evidence/`: only the result files the summaries quote (`evidence/LABELS.md` explains the names).

## The patch files

| File | For | Applies to |
| --- | --- | --- |
| [`U5-cmake-ole32.diff`](patches/U5-cmake-ole32.diff) | Standard | r12423 |
| [`U6-stored-pixval.diff`](patches/U6-stored-pixval.diff) | Standard | r12423 |
| [`U1-get_rgba-translucent-decode.diff`](patches/U1-get_rgba-translucent-decode.diff) | Standard | r12423 |
| [`U2-alpha-tile-special-colours.diff`](patches/U2-alpha-tile-special-colours.diff) | Standard | r12423 |
| [`U3-textured-tile-no-new-specials.diff`](patches/U3-textured-tile-no-new-specials.diff) | Standard (decision P1) | r12423 |
| [`S1-colour-boundaries-r12423.diff`](patches/S1-colour-boundaries-r12423.diff) | Standard (decision Q3) | r12423 |
| [`XR32-X1-ground-hooks.diff`](patches/XR32-X1-ground-hooks.diff) | the XR32 tree only | `xr32/trunk-integration-r12423` without its last two commits |
| [`XR32-X2-simuconf-xr32-images.diff`](patches/XR32-X2-simuconf-xr32-images.diff) | the XR32 tree only | the same, after X1 |

**Format:**
- `svn diff` layout, `-p0`, LF line endings.
- Each patch applies alone on a fresh r12423 export with 0 fuzz and 0 offset.
- The six Standard patches also apply in sequence; every intermediate state builds (`VALIDATION-SUMMARY.md` §2).
- **Hashes:** `patches/SHA256SUMS`.

**X1 and X2 are not proposed for Standard now.** They show how the XR32 side would follow the direction of #107/#114, and they answer makie's request for a `simuconf.tab` key. They only make sense once a 32-bit renderer is in the tree.

## What is not asked

- **Nothing about XR32 itself goes into trunk** through this package.
- **No change** to the pak format, to the default renderer, or to the network protocol and savegame bytes of default builds.
- **No** OpenGL code.
- **No** switching of renderers during a running game.

## Licence

The patches modify Simutrans source code and are offered under the same terms as that code (the Artistic License in `LICENSE.txt` of the Simutrans tree). The documents and test programs in this package may be used under the same terms.
