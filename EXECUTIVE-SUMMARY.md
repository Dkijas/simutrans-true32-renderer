# Executive summary

Base: SVN r12423. Everything below was measured on Windows x64 (MinGW-w64, SDL3 and SDL2) unless it says otherwise.

**1. What problem does XR32 solve?**
- **The problem:** pak images are stored as 16-bit words (RGB555 plus special colours), and night lighting is a fixed darkening with a handful of special colours. Artists cannot use full colour or alpha, and cannot draw a separate night picture.
- **What XR32 adds:** a 32-bit software renderer (`simgraph32`) and optional 32-bit image data in extra pak nodes. Old paks load unchanged, and an old executable ignores the new nodes.
- **The first user:** the PAK128.German 2.5 beta of 1 December carries night pictures in four town halls and the night watchman.

**2. What does Simutrans Standard need?**
- **Nothing XR32-specific, to start with.** The first six patches are useful on their own: five follow-ups to r12388 (U1, U2, U3, U5, U6), and one patch (S1) that routes the last three colour conversions outside the renderers through `gfx`.
- **For two renderers in one executable** (#109), three things are still needed:
  - one `PIXVAL` wide enough for both renderers;
  - backends that take their surface format from the renderer;
  - a single renderer switch after the pak's `simuconf.tab`.
  These are not written yet; they wait for your decision on Q1 and Q4.

**3. What existing architecture is reused?**
- **The `simgraph_t` table and the single `gfx` pointer.** A second renderer is another table.
- **The colour model:** `palette_lookup()`, `COL_*` and `STORED_PIXVAL`.
- **The r12388 ground mix.** It already works in RGB on pak words (#114).
- **The `simuconf.tab` order.** user > addon > pak > global.
- **The existing order of start-up and pak selection.**

**4. Which `PIXVAL` dependencies are removed or encapsulated?**
- **The audit:**
  - outside the renderers, 341 `PIXVAL` declarations only pass colours from `gfx` back to `gfx`;
  - only 3 places let the screen format escape: the server-list minimap on the wire, saved message colours, and `tabfile` calling the backend's `get_system_color()`.
- **S1 closes all three, and adds `gfx->rgb_to_pixval()`** (#114: "rgb into pixval ... routine which need to go into the renderer").
- **makeobj now writes `sizeof(STORED_PIXVAL)`.**

**5. How is the traditional 16-bit behaviour preserved?**
- **Framebuffer identity:** with S1, the 16-bit framebuffer is byte-identical to r12423 in 48 of 48 SDL3 captures (3 scenes, 4 zooms, day and night, each captured twice). SDL2 differs only where a same-executable control differs too (the clock, one moving object).
- **Network and savegame bytes** are identical for all 65,536 RGB565 words.
- **makeobj** builds byte-identical.
- **Suite:** 309/309 tests pass, on SDL3 and SDL2.

**6. How are paksets with XR32 graphics handled?**
- In the XR32 tree, a pak declares `xr32_images = 1` in its `simuconf.tab`, which makie asked for (#106, #108). The usual precedence applies, so a user can switch the pak's choice off.
- **The key chooses which image data is used. It does not choose a renderer.** A renderer per pak is the later switch described in Q4.

**7. What objective results are there?**
- **Bug fixed:** a real upstream bug was found and fixed. Dedicated servers (depth 0) send palette indices as RGB565 for the server-list minimap. Under gdb, 256 of 256 values come back unchanged, so clients see dark blue. With S1, 224 of 224 colours arrive right.
- **XR32 pictures unchanged:** 0 of 56,673 image rows changed after rebasing onto r12423 and adding X1 and X2.
- **Night pictures exact:** the night pictures of the 1-dec beta are exact on 377,842 of 377,842 drawn pixels.
- **Configuration:** 5 of 5 configuration cases behave as expected.
- **Controls:** every check above was also shown to fail on a deliberately wrong input.
- **Sequential application:** the six Standard patches were applied in order, and every intermediate state builds with an unchanged warning set. The suite passes 309/309 on 11 executables.
- **Performance:** X1 and X2 make no measurable difference to frame times in 8 scenarios. This was measured on an idle machine against an A/A control, on SDL3 (`PERFORMANCE-AND-MEMORY.md`).
- **Memory:** in four 44-minute sessions there is no new memory growth, and a synthetic leak is detected.
- **Standard patches:** not timed, as none of them is on a per-frame path.

**8. Which patches could go in first?**
U5, U6, U1, U2, U3 and S1, in that order (`INTEGRATION-ORDER.md`). Each one can be reverted alone.

**9. Which decisions are yours?**
- **For the first patches:**
  - Q3, the colour word on the wire and in saves (S1);
  - the intent of r12388 for special colours in composed terrain (U3).
- **Everything else can wait:** Q1, Q2 and Q4–Q9 (`MAINTAINER-DECISIONS.md`).

**10. What work remains?**
- **The dual-renderer build:** a wide `PIXVAL`, backend formats and the switch point.
- **The XR32 node format:** a final version decided with you.
- **Renaming the lab identifiers** (`stlab_*`).
- **The makeobj writer.**
- **Verification on MSVC, Linux and macOS** for these prototypes.

None of this is started without your direction.
