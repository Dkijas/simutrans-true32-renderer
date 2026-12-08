# Known limitations

These are stated plainly so that nothing in the other files reads as more than was checked.

## Platforms

| Platform | State for these patches |
| --- | --- |
| Windows x64, MinGW-w64 gcc 16.1, SDL3 and SDL2 | verified: builds, warning sets, suite, framebuffer identity |
| Windows, MSVC | **not verified for S1, X1 or X2.** U1–U6 and XR32 testing-9 were built and passed the suite with MSVC on r12411 in the previous round |
| Linux | **not verified for S1, X1 or X2.** XR32 testing-9 passed on Linux (WSL2, not native) on r12411 |
| macOS, ARM64, Android, native Linux, multiple monitors | **not verified**: no environment |
| GDI backend | S1's GDI-565 and GDI-555 paths were checked by a unit test of the packing formula, **not** by a GDI build in a real window |

## S1 (colour boundaries)

- **The dedicated-server fix was checked at two levels.**
  - **Process level:** gdb on the real r12423 server executable, plus the depth-0 build of S1.
  - **Unit level:** all colour words.
  - **Not checked:** an end-to-end network game showing the server list between two machines.
- **`simgraph0` is larger:** it now carries the 224-entry `special_pal` table, a few hundred bytes.
- **Depth 0 now converts with a nearest-index search** (224 entries). This runs only at network, save and `tabfile` time, never per frame.

## U1–U3

- **The visible effects were measured on 13 paks**, with ground-tile dumps and night captures on pak64.german. Other paks may contain cases not covered: for example, translucent words in transition masks, which none of the 13 has.
- **U3 depends on your answer to P1.**

## X1, X2 (XR32 tree)

- **They apply to the XR32 testing-9 tree rebased on r12423.** That tree is not in SVN.
- **X2's key chooses image data, not a renderer.** The XR32 build always uses its 32-bit renderer: with `xr32_images = 0` that renderer draws the traditional images.

## Performance and memory

- **What was measured:** frame times of XR32 with X1 and X2 against XR32 without them, on SDL3, twice: once with the machine in use, and once idle. The bench resolves only differences larger than its A/A spread, which was 0.05–0.46 ms at the median when idle.
- **Not benchmarked:**
  - **S1 on 16-bit builds.** It has no per-frame code path: it runs at network, savegame and `simuconf.tab` time. This rests on reading the code, not on a measurement.
  - **SDL2 performance.**
- **Thread-stress runs** were not repeated in this round.

## Not done in this work

- the dual-renderer build, the renderer switch, a wide `PIXVAL`;
- the outside-map repaint as a patch (Q9);
- any OpenGL code;
- any change to the pak format.
