# Production naming: stlab_ removed from the XR32 candidate

**Mission:** XR32-UPSTREAM-MAINTAINER-FEEDBACK-01 · **Date:** 2026-12-12

**Review point (#117):** "filenames starting with "stlab_" are nondescriptive and are better renamed to something that has a meaning to a human."

**Commits:** on top of `x3/tip-frozen` (8652054), three separate commits. Names are kept apart from any behaviour change:

| Commit | Kind | Content |
| --- | --- | --- |
| R1 ec3cc0b | names only | 14 files, 223 identifiers, include guards, build lists, comment labels |
| R2 a3a1517 | interface, with compatibility | 4 makeobj environment variables renamed; the old names still work |
| R3 bf01f06 | dead code | one declaration that nothing defined or called |

## 1. Files

| Before | After | What it is |
| --- | --- | --- |
| `display/stlab_xr32.h/.cc` | `display/xr32_image.h/.cc` | the XR32 image node: layout, parsing, runs |
| `display/stlab_xr32_hook.cci` | `display/xr32_image_renderer.cci` | the renderer seam inside simgraph32 |
| `display/stlab_xr32_load.cci` | `display/xr32_image_loader.cci` | pairing nodes with images at pak load |
| `display/stlab_xr32_zoom.cci` | `display/xr32_image_zoom.cci` | native zoom of XR32 images |
| `display/stlab_xr32_linear.h` | `display/srgb_linear.h` | sRGB ↔ linear tables (not XR32-specific) |
| `descriptor/writer/stlab_xr32_writer.*` | `descriptor/writer/xr32_writer.*` | makeobj: XR32 node serializer |
| `descriptor/writer/stlab_semantic.*` | `descriptor/writer/xr32_semantic.*` | makeobj: semantic extractor |
| `descriptor/writer/stlab_semantic_masks.*` | `descriptor/writer/xr32_semantic_masks.*` | makeobj: explicit semantic masks |
| `descriptor/writer/stlab_mres_writer.*` | `descriptor/writer/mres_writer.*` | makeobj: multi-resolution writer |

**Build lists:** the top-level `CMakeLists.txt` and makeobj's `CMakeLists.txt`, `Makefile` and `Makeobj.vcxproj` (CRLF kept: 239 CR before and after) are updated. `tests/` is not touched: `tests/ai/stlab_probe` is upstream's.

## 2. Identifiers

**Rules:**
- `stlab_xr32_` → `xr32_`
- `stlab_` → `xr32_`
- `STLAB_` → `XR32_`

**Exceptions:**
- Generic code does not get an XR32 prefix:
  - `stlab_lin16` → `srgb_to_linear16`
  - `stlab_lin_encode` → `linear_to_srgb`
  - `stlab_lin_thr` → `linear_to_srgb_thresholds`
  - `stlab_mres_main` → `mres_main`
- The loader's log tag `stlab_xr32` → `xr32` (the prefix rule would have produced `xr32_xr32`).
- Include guards follow the new file names.

**Two collisions** were found by the tool, which refuses to write if a new name already names something in the code:

| Old | Would have become | Chosen |
| --- | --- | --- |
| `STLAB_CLASS_PLAYER_1/2`, `STLAB_CLASS_LIGHT` (makeobj macros) | `XR32_CLASS_*`, the loader's own constants | `XR32_SEMANTIC_CLASS_*` |
| `stlab_base_runs` (a cache) | `xr32_base_runs`, the function that reads it | `xr32_base_run_cache` |

In total: 223 mappings, 1,208 occurrences (`logs/rename-map.txt`).

## 3. Comments

| Before | After |
| --- | --- |
| mission tags, e.g. `STLAB-RGBA32-END-TO-END-MAKEOBJ-RUNTIME-01` | what the code is: "XR32 makeobj writer" (14 tags) |
| "NOT FOR COMMIT. Laboratory only." | "Under review; not part of the trunk." |
| "STLAB probe" | "XR32" |

No comment claims that XR32 is integrated.

## 4. Proof that R1 changes names only

`tools/verify_rename.py`:
- For each of the 25 changed files, take the old text, remove the comments, apply the recorded rename map and the file-name map, and tokenise.
- Do the same with the new text, without the mapping.
- The two token streams must be equal.

| Run | Result |
| --- | --- |
| candidate | **PASS**: 25 files, 85,835 code tokens, 0 differing |
| control 1: one token changed in the first file (CMake) | **FAIL** |
| control 2: one token changed in the middle of `xr32_image_renderer.cci` | **FAIL** |

Comments are outside the check; they were read in the diff.

The verifier also caught two defects of the rename tool's first version before anything was committed:
- `stlab_xr32` became `xr32_xr32`.
- The text "STLAB_XR32_WRITE" inside a makeobj message became "XR32_WRITE", the name of a variable that does not exist.

The tree was reset and the rename redone with the corrected tool.

**Builds and pixels:** see `XR32-MAINTAINER-FEEDBACK-VALIDATION.md`. That covers builds of R3 with warning sets, the identity of captures between the candidate before and after the renames, and makeobj output bytes before and after.

## 5. Public interfaces and compatibility (R2)

The makeobj switches are the only renamed things a user can see. The new name is read first; the old one still works and logs a deprecation warning.

| New | Old (still read) | Meaning |
| --- | --- | --- |
| `MAKEOBJ_XR32_WRITE=1` | `STLAB_XR32_WRITE` | write XR32 nodes |
| `MAKEOBJ_XR32_DEFLATE=0` | `STLAB_XR32_DEFLATE` | do not compress the base plane |
| `MAKEOBJ_XR32_SEMANTIC_REPORT=1` | `STLAB_SEM_REPORT` | print the semantic-mask counters |
| `MAKEOBJ_XR32_NIGHT_UNMIX=ratio` | `STLAB_NIGHT_UNMIX` | the first prototype's ratio unmix |

Measured on pak bytes in `XR32-MAINTAINER-FEEDBACK-VALIDATION.md` §6.

**Unchanged on purpose:**
- the game's switches (`SIMUTRANS_XR32`, `SIMUTRANS_XR32_NIGHTGEN`);
- the `xr32_images` key in `simuconf.tab`;
- the pak node tags (`XR32`, `XNEX`): they are a file format;
- every savegame and network format.

**Transition:** the old names can be removed in a later version, once pak build scripts have moved to the new ones. That decision is the maintainers'.

## 6. What is left

- **Paths in a few writer comments:** `tools/probe.py` and `tools/records.py` were the lab's Python oracles. They are cited as the origin of the algorithm; the files are not in this tree.
- **Simutrans-wide `STLAB` names outside the XR32 candidate** (e.g. `tests/ai/stlab_probe`) belong to upstream and are not touched.
