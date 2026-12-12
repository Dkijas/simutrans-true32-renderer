# Validation of the review response

**Mission:** XR32-UPSTREAM-MAINTAINER-FEEDBACK-01 · **Date:** 2026-12-12 · **Trunk:** SVN r12425

**What it covers:** stage 2 and the rebased XR32 tree, measured against r12425 and against the XR32 candidate published on r12423.

**How to read it:** every comparison below that is meant to show "no difference" also has a control run, and each control produced the failure it was designed to produce. Raw logs are in `logs/` on the evidence branch.

## 1. The four trees

| Label | What | Ref |
| --- | --- | --- |
| **A** | SVN trunk r12425 (LF export) | `svn-r12425` = fe7b949, tree 56d4e16 |
| **B** | A + stage 2 (S2-1 … S2-5) | `s2/tip-frozen` = 8de5f13 |
| **C** | B + the XR32 tree, rebased, with the `stlab_` renames (R1–R3) | `x3rb/tip-frozen` = 5a6767c |
| **D** | the published XR32 candidate on r12423 | `xr32/trunk-integration-r12423` = 6d00fa1 |

**Two older commits, not used:**
- **`x3/tip-frozen` (8652054):** an earlier rebase of the XR32 tree, never published. Its first commit A1 did not compile at 32 bit, because `simgraph32_rgb_to_pixval` was used before its definition. C repeats the series with that fixed in A1 (`XR32-UPSTREAM-CONVERGENCE-MATRIX.md`).
- **`x3b/tip-frozen` (6afe774):** C before the renames, built only to compare against C.

**Builds:**
- 40 builds, all fresh and non-incremental: MinGW-w64 GCC 16.1.0, Release, multi-threaded, static.
- One line per build in `logs/provenance.txt` gives ref, tree, return code, warning count, size, SHA-256, colour depth, backend and revision.

**Pak identities** (SHA-256 over the sorted size and path of every file) are in `logs/pak-identity.txt`:
- pak64 for the suites and the server: f229ede2…
- pak192.comic: 82924a5e…
- pak128.german-25c: 9e0c7e4f…
- its -NK variant: cd010189…

## 2. Builds and warnings

| Lane | A | B | C | D |
| --- | --- | --- | --- | --- |
| SDL3, 16 bit | rc 0 | rc 0 | rc 0 (X16) | rc 0 (X16) |
| SDL2, 16 bit | rc 0 | rc 0 | — | — |
| GDI | rc 0 | rc 0 | rc 0 (see §9) | rc 0 |
| headless (depth 0) | rc 0 | rc 0 | rc 0 | rc 0 |
| SDL3, 32 bit | — | — | rc 0 | rc 0 |
| SDL2, 32 bit | — | — | rc 0 | rc 0 |
| makeobj | rc 0 | rc 0 | rc 0 | rc 0 |

**Warning sets** (line and column removed, set compared rather than count):
- **B against A:** S2-1 … S2-4 are identical on every lane; S2-5 removes exactly the `if constexpr` warning; makeobj is byte-identical (38e949ef…).
- **C against D:** identical sets on every lane, after mapping the renamed file names (`build-*.warnings.mapped`).
- **C against the same series before the renames (x3b):** identical sets.

**Bytes that must not change, and did not:**

| Binary | Equal to | SHA-256 |
| --- | --- | --- |
| C, X16 SDL3 | the rebase before the A1 fix (x3) | 0c0c5c26… |
| C, headless | x3 | c3523dbe… |
| C, GDI | x3 | 17cf6c7d… |
| makeobj before the renames | x3 and D | 91c51dc1… |

**MSVC 14.44, compile only** (no link: the third-party libraries are not installed for MSVC):
- **B at depth 16 and 0:** every touched unit compiles. The only difference from A is that C4984 disappears.
- **C at depth 32:** 10 of 10 units compile, against 10 of 10 for D, with the same warning set (40 unique) after mapping the file names.

Logs: `logs/batch1.txt` … `batch5.txt`, `logs/build-*.warnings`, `logs/msvc-*.log`.

## 3. Automated suites

pak64, 309 tests, test tree from r12425 (c911ea7d…).

| Build | Result |
| --- | --- |
| A SDL3 / SDL2 | 309/309 / 309/309 |
| B SDL3 / SDL2 | 309/309 / 309/309 |
| C 32 bit SDL3 / SDL2 | 309/309 / 309/309 |
| C 16 bit SDL3 | 309/309 |
| D 32 bit SDL3 / SDL2 | 309/309 / 309/309 |

**Controls:** one failing test was injected in three runs, on A SDL3, D SDL3 and C SDL3. All three report FAILED at [1/310].

Log: `logs/suites.txt`.

## 4. XR32 pixels: C against D

**Method:**
- The same capture plans as for the published candidate:
  - T-N and T-NK: terrain, 2,600 rows each;
  - W: water, 650 rows;
  - DN: day and night, 50,823 images drawn.
- Each row is the SHA-256 of one captured block.
- The captures run under gdb.
- The slot table is read by symbol. C has `xr32_slots`, D has `stlab_slots`, and the harness records which one it found.

| Comparison | Rows | Differing |
| --- | --- | --- |
| C against D | 56,673 | **0** |
| C against testing-8 (t8c) | 56,673 | 0 |
| D against testing-8 | 56,673 | 0 |
| CONTROL: testing-7 against testing-8 | 56,673 | 71 (DN) |
| CONTROL: C against testing-7 | 56,673 | 71 (DN) |

**Configuration and night planes:** the beta zip is bd8c8830…

| Run | Night images | XR32 slots |
| --- | --- | --- |
| C1, C with `xr32_images` on | 87 | 50,940 |
| C2–C4, the three ways to turn it off | 0 | 0 |
| C5, D | 87 | 50,940 |

**Night planes against the reference** (night watchman check E0/E4):
- C1 and C5 both compare 377,842 pixels, with E4 differing 0 and a maximum channel difference of 0. Verdict: E0 PASS, E4 PASS.
- For scale, the legacy night differs on 353,954 of those pixels.
- **CONTROL:** C1 with the night plane replaced by the day plane gives E4 FAIL.
- C1 and C5 night dumps: 0 of 349 files differ.

Logs: `logs/idcap-*.txt`, `logs/cfgtest.txt`.

## 5. Ground tiles on 13 paksets

**Method:**
- The ground tile words come from a dump hook that exists only in the lab (`-DSTLAB_GROUND_DUMP`) and is not in any proposed patch.
- They are recorded for:
  - A (alpha) tiles;
  - B tiles;
  - T (textured) tiles.

**Standard trees, 16 bit:**
- **B against A:** 0 differing words on all 13 paksets.
- **CONTROL r12423 against r12425:** differs on 6 paksets (table below). That is the upstream U2/U3 change, which the harness must see, and does.

**XR32 trees, 32 bit:**

| Pakset | C vs D | C vs B | D vs r12423 | r12423 vs r12425 |
| --- | --- | --- | --- | --- |
| pak128.german-25c | 0 | 0 | 0 | 0 |
| -NK | 0 | 0 | 0 | 0 |
| -NK1 | 0 | 0 | 0 | 0 |
| -LA | 4 | 0 | 0 | 4 |
| -LA1 | 0 | 0 | 0 | 0 |
| -LB | 0 | 0 | 0 | 0 |
| -AM | 309,084 | 0 | 0 | 309,084 |
| -TA | 27 | 0 | 0 | 27 |
| -TK | 213 | 0 | 0 | 213 |
| -TK1 | 0 | 0 | 0 | 0 |
| -TW | 0 | 0 | 0 | 0 |
| pak64.german | 12,402 | 0 | 0 | 12,402 |
| pak48.Excentrique | 6,554 | 0 | 0 | 6,554 |

**Reading:** C equals B and D equals r12423 on every pakset. So C differs from D exactly where the trunk changed between r12423 and r12425, word for word.

Logs: `logs/dumps.txt`, `logs/dumpdiff-standard.txt`, `logs/dumpdiff-xr32.txt`.

## 6. makeobj: names before and after

The same image was built with two makeobj binaries:
- **new:** C's makeobj (e09f683b…);
- **old:** the one from before the renames (91c51dc1…, the same bytes as D's).

| Case | makeobj | Variables | Output |
| --- | --- | --- | --- |
| A | new | `MAKEOBJ_XR32_WRITE=1` | 93022fc3… |
| A2 | new | the same again (A/A) | = A |
| B | new | `STLAB_XR32_WRITE=1` | = A, 1 deprecation warning |
| E | old | `STLAB_XR32_WRITE=1` | = A |
| C | new | none | 69008e5d… (no XR32 node) |
| D | new | `MAKEOBJ_XR32_WRITE=0 STLAB_XR32_WRITE=1` | = C: the new name wins, no warning |
| F | new | `MAKEOBJ_XR32_WRITE=1 MAKEOBJ_XR32_DEFLATE=0` | 3e812682… |
| G | new | `MAKEOBJ_XR32_WRITE=1 STLAB_XR32_DEFLATE=0` | = F, 1 deprecation warning |
| H | old | `STLAB_XR32_WRITE=1 STLAB_XR32_DEFLATE=0` | = F |
| CONTROL | | A against C, A against F | different, as they must be |

**Deprecation warning:** printed only when an old name is used and the new one is unset (B and G). The old makeobj has no such warning. The text is:

    STLAB_XR32_WRITE is deprecated, use MAKEOBJ_XR32_WRITE

Log: `logs/envtest.txt`.

## 7. The server minimap (`simgraph0`)

**Method:**
- A dedicated server loads `srv.sve` (SHA-256 2fdc1715…), and a client asks it for game information over the real protocol (NWC_GAMEINFO).
- The 4,096 minimap words are compared with those of a graphical r12425 server.
- Each build is run twice.

| Server | r1 = r2 | Words wrong |
| --- | --- | --- |
| A headless (r12425) | yes | **4,096 of 4,096** (the defect) |
| S2-1 headless | yes | 0 |
| S2-4 headless | yes | 0 |
| B headless | yes | 0 |
| B SDL3 | yes | 0 |
| C headless | yes | 0 |
| C 32 bit SDL3 | yes | 0 |
| D 32 bit SDL3 | yes | 0 |

Log: `logs/srv-e2e.txt`. Analysis: `XR32-SIMGRAPH0-COLOR-PRECISION.md`.

## 8. Unit tests

Every test below has a mutant control, and every mutant fails.

| Test | Cases | Candidate | Mutant |
| --- | --- | --- | --- |
| message colour word, S2-4 at 16 bit, against r12425 | 4,194,304 | 0 mismatches | 2,031,616 |
| the same at 32 bit, against the earlier XR32 helpers | 18,874,368 | 0 | 16,252,928 save / 2,031,616 load |
| r12425's own code at 32 bit (shows the S1 defect) | 18,874,368 | — | 16,777,216 save / 2,031,616 load |
| `nospecial = true` against r12424's word | 16,777,216 | 0 | 31 |
| `nospecial = false` (must differ on the special colours) | 16,777,216 | 31, all of them in `rgbtab` | — |
| RGB565 round trip, simgraph0 and simgraph16 | 65,536 | 0 / 0 | 32,768 / 0 |

**Object code, `simmesg.cc` at depth 0:**
- **At -O3:** S2-3 and S2-4 disassemble identically (aaf7b821…).
- **CONTROL at -O0:** they differ.

Logs: `logs/unit-*.txt`, `logs/objcmp-simmesg.txt`.

## 9. 16-bit framebuffer identity

**Method:**
- The same plans and saves as for the published candidate:
  - px40scene on pak64.german;
  - tpyr and tflat on pak128.german-25c.
- Zoom 1/1, 2/1, 1/2 and 1/8, at darkness 0 and 4. The world is paused on the first frame.
- Two framebuffer dumps 10 frames apart, so 16 frames per run (1280×800, RGB565).
- Every run of every build was stable: frame *a* equals frame *b*.

**Run-to-run variation (measured):**
- One digit of the clock in the status bar of tflat (31 pixels) depends on the exact tick at which the world pauses.
- It takes either of two values across three runs of the *same* binary, for C, for D and for B alike.
- The table therefore also compares with the status-bar rows (784–799) masked. Masking hides nothing else: on px40scene and tpyr masked and unmasked results are equal.

Frames identical out of 16, with the status bar masked:

| Pair | px40scene | tpyr | tflat |
| --- | --- | --- | --- |
| CONTROL A/A: A against a second copy of its own bytes | 16 | 16 | 16 |
| B against A, SDL3 (also unmasked) | 16 | 16 | 16 |
| B against A, SDL2 (unmasked) | 16 | 16 | 16 |
| **C16 against D16** | 0 | **16** | **16** |
| C16 against B | 12 | 8 | 12 |
| D16 against r12423 | 12 | 8 | 12 |
| r12423 against A (upstream change alone) | 0 | 16 | 16 |

**Reading:**
- **C16 and D16 each differ from their own base on the same frames, by the same pixel counts:**
  - px40scene: zoom 1/2, 445,494 pixels;
  - tpyr: 1/2 and 1/8, 100,657 and 697,297;
  - tflat: 1/8, 132,702 and 132,695.

  That is XR32's repaint of the area outside the map when zoomed out. It also shows that the comparison can see a difference.
- **On px40scene**, C16 and D16 differ at zoom 1/1, 2/1 and 1/8 by exactly the pixel counts by which r12423 and r12425 differ there (32 to 188 pixels; pak64.german ground tiles, the upstream U2/U3 change of §5).
- Every frame where C16 and D16 differ also differs between r12423 and r12425.

**r12423 build:** a copy of the r12423 SDL3 build used for the published candidate (SHA-256 ec360704…).

Log: `logs/ident16.txt`. Tools: `ident16.sh`, `ident16b.sh`, `ident16c.sh`, `ident16_mask.py`.

## 10. Performance and memory

**No new measurement.** Between D and C, no code that runs per frame changed in the compiled candidate:
- The renames do not change generated code. The 16-bit, headless and GDI binaries are byte-identical, as shown in §2.
- The only loop touched in A1 is inside `#ifdef NC_POLICY16`, a dormant control that compiles to nothing.

The earlier measurements of D therefore still describe C, but they were not repeated here.

**Memory:** the growth seen in earlier long sessions (9–13 MB/h) is **still open**. This mission did not measure it, and it says nothing about it either way.

## 11. Limitations

- **GDI:** the CMake files honour `SIMUTRANS_TRUE32` only for SDL2 and SDL3. A "32-bit GDI" build is really 16 bit. Question F2 in `XR32-INTEGRATION-STATUS.md`.
- **Platforms:** no Linux, macOS, ARM64 or Android build. MSVC was checked at compile level only.
- **Display:** one display (3440×1440). Multi-monitor behaviour was not tested.
- **Bisection:** the XR32 series builds at 32 bit from commit A2 onwards. A1 alone redefines `display_day_lights`, which S2-1 moved into `simgraph_palette.h`, and A2 removes that copy.
- **Version stamp:** the lab-only dump build of r12423 (`d-r12423`, §5) was built from the r12423 source tree (161599287c69) but carries "r12425" in its version string, because the build script passed that revision number to CMake. Only the version string is affected.
- **Run note:** one early SDL3 run was started without `-singleuser` and touched the modification time of the user's Simutrans folder in Documents. No file there changed.
