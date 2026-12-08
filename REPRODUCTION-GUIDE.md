# Reproduction guide

Everything here can be repeated from SVN r12423 and the files in this package. The commands were run with MSYS2 MinGW-w64 (gcc 16.1) and CMake on Windows. On other platforms, use the usual CMake build.

## 1. Apply the patches

```
svn checkout -r 12423 svn://servers.simutrans.org/simutrans/trunk simutrans-r12423
cd simutrans-r12423
sha256sum -c ../patches/SHA256SUMS            # optional, run inside patches/
svn patch ../patches/U5-cmake-ole32.diff
svn patch ../patches/U6-stored-pixval.diff
svn patch ../patches/U1-get_rgba-translucent-decode.diff
svn patch ../patches/U2-alpha-tile-special-colours.diff
svn patch ../patches/U3-textured-tile-no-new-specials.diff
svn patch ../patches/S1-colour-boundaries-r12423.diff
```

`patch -p0 < file` gives the same result. Each patch can also be applied alone.

**Expected:** no fuzz and no offset. S1 adds one file, `src/simutrans/display/simgraph_palette.h`.

## 2. Build

```
cmake -S . -B build -G "MSYS Makefiles" -DCMAKE_BUILD_TYPE=Release -DSIMUTRANS_BACKEND=sdl3 -DSIMUTRANS_MULTI_THREAD=ON
cmake --build build --target simutrans -j 8
```

Repeat with `-DSIMUTRANS_BACKEND=sdl2`, with `-DSIMUTRANS_BACKEND=none` (the dedicated-server build, depth 0), and with `--target makeobj`.

**Expected:**
- every build succeeds with the same set of warnings as r12423;
- **makeobj is byte-identical to r12423's**, when built with `SOURCE_DATE_EPOCH` set and the same revision number;
- **without U5, CMake + MinGW fails to link** with `cannot find -lold32`.

## 3. Automated tests

Run the scenario in `tests/` with pak64:

```
simutrans -use_workdir -objects pak -scenario automated-tests -debug 2 -lang en -fps 100 -nosound -nomidi -singleuser
```

**Expected:** "Tests completed successfully." with the counter at 309/309. **As a control**, add one test with `ASSERT_EQUAL(1, 2)` to `all_tests`: the run must fail.

## 4. The dedicated-server minimap colour (S1)

**r12423, depth 0 (process level):**
1. Run `evidence/tools/gdb_server_palette.py` under gdb on the depth-0 executable. Set `GATE_OUT=<folder>` and start a world.
2. It reports whether `gfx == &g_simgraph0`, and how many of 256 indices `palette_lookup(i)` returns unchanged.

**Expected:** `same=True` and 256 of 256 (see `evidence/server_palette.txt`).

**Unit level:**
1. Build `evidence/tools/srvpal_test.cpp` against the patched tree's headers and SDL3, for example:
   ```
   c++ -O2 -Isrc/simutrans srvpal_test.cpp -lSDL3 -o srvpal
   ```
2. Run `srvpal`, then `srvpal control`.

**Expected:** with S1, 0 of 224 indices arrive in a wrong colour. The control, which sends the index itself as r12423 does, gives 224 of 224 wrong (`evidence/unit-server-palette.txt`).

## 5. The wire and savegame word on default builds (S1)

`evidence/tools/mk_wire_test.py` generates a C++ test. The test copies, word for word from both trees:
- S1's `rgb888_to_rgb565()` / `rgb565_to_rgb888()`;
- r12423's `simgraph16` `pixval_to_rgb888()`;
- r12423's GDI `get_system_color()`.

It then compares, for all 65,536 words, the word S1 sends with the word r12423 sends: on SDL3, with SDL's own `SDL_MapRGB`, and on GDI-565 and GDI-555.

The script reads the two trees from a git repository that holds r12423 as `svn-r12423` and S1 as `proto/a-boundaries`. In the published repository, use commit `7aee7fd` (r12423) and the branch `xr32/upstream-stage-1-r12423` (its `simcolor.h` is S1's). Adjust these two names for your checkout.

**Expected:** 0 differences on SDL3 and GDI-565. The green-mask mutant (`mutant=1`) gives 32,768 differences (`evidence/unit-wire.txt`).

## 6. 16-bit framebuffer identity

**Method:**
- **Scenes:** fixed scenes; three were used here, pak64.german and PAK128.German 2.5.
- **Capture:**
  1. the world paused on its first frame;
  2. the zoom set to 1/1, 2/1, 1/2 and 1/8;
  3. the night level set to 0 and to 4;
  4. after 30 frames, two dumps of the full framebuffer, 10 frames apart.
- **Comparison:** byte for byte against r12423, with r12423 compared against itself as the A/A control.

The captures are taken by a lab script under gdb, which reads the framebuffer of the unmodified release executable. No capture code is in the patches. The results are in `VALIDATION-SUMMARY.md` §3.
