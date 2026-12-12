# simgraph0: a full colour, end to end

**Mission:** XR32-UPSTREAM-MAINTAINER-FEEDBACK-01 · **Date:** 2026-12-12 · **Patch:** S2-1 (`s2/c1` = f3b8fc0)

**Review point (#117):** "Also, I do not understand the code for zero depth, why not just convert to a full pixval?"

**Remainder (paraphrased):** a zero-depth server could lose precision for the server map; minimap colours, for example factories, can be any colour.

## 1. What r12425 does

In r12424, prissi made simgraph0's `rgb_to_pixval` and `get_pixval_rgb` RGB565. That is the "full pixval" of the question.

One function was left behind: `simgraph0_palette_lookup(idx)` still returns `idx`. A dedicated server therefore holds two kinds of PIXVAL at once:

- colours that went through `rgb_to_pixval` (RGB565);
- colours that came from `palette_lookup`, the minimap's ground, water and way colours (palette indices 0–255).

`gameinfo.cc` sends the raw PIXVAL at 16 bit. Clients therefore receive palette indices as if they were RGB565, which is almost black.

## 2. The patch

- **`simgraph0_palette_lookup(idx)` returns the full colour:** `simgraph0_rgb_to_pixval(simgraph0_get_color_rgb(idx))`.
- **`palette_indexof` matches against it.**
- **`simgraph0_get_color_rgb` also knows the 15 light colours.** The 224–238 range contains the menu greys, so they are part of the palette.
- **One table for both renderers:** the light-colour table (`display_day_lights`, unchanged) moves from `simgraph16.cc` into `simgraph_palette.h`, next to `special_pal`, so simgraph0 and simgraph16 share it.

**Measured with an intermediate version that lacked the light colours:**
- 7 of 4,096 minimap words were still wrong. Index 224 was sent as 0 instead of 0x532D.
- That is why the light colours are part of the patch.

## 3. End to end, real protocol

`tools/srv_gameinfo.py`:
- **Server:** the real executable is started as a dedicated server (`-server 13401 -load srv.sve -singleuser`). The harness requires "loaded savegame" in its log.
- **Client:** it connects over TCP and sends the real `NWC_GAMEINFO` request (packet header, client id, length, little endian).
- **Decoding:** it decompresses the gameinfo the server sends to every client and decodes the 64×64 minimap words.
- **Process safety:** it stops only the PID it started.

**Savegame:** `tutorial64.sve` (sha256 2fdc1715…), pak64. Every executable was run twice.

**Reference:** a graphical r12425 server (simgraph16, SDL3) on the same savegame.

| Server | Loaded | r1 == r2 | Words that differ from the graphical server |
| --- | --- | --- | --- |
| r12425 headless (control) | yes/yes | yes | **4,096 of 4,096** (sent/expected e.g. 0x00a2→0x2280, 0x0061→0x08ae) |
| stage 2, intermediate (without light colours) | yes/yes | yes | 7 of 4,096 (0x0000→0x532d) |
| S2-1 headless (`s2c1-none`) | yes/yes | yes | **0** |
| S2-4 headless (`s2c4-none`) | yes/yes | yes | **0** |
| stage-2 tip headless (`s2t-none`) | yes/yes | yes | **0** |
| stage-2 tip graphical (`s2t-sdl3`) | yes/yes | yes | **0** (graphical behaviour unchanged) |

Log: `logs/srv-e2e.txt`; words in `out/srv/*.json`.

## 4. Round trip and protocol

- **`rgb565 → rgb888 → rgb565`:** identity for all 65,536 values on simgraph0 and on simgraph16. A mutant gives 32,768 wrong values (`logs/unit-roundtrip.txt`).
- **The wire format is unchanged:** 4,096 `i16` words of RGB565, `NETWORK_VERSION` untouched. A graphical r12425 server and an S2-1 headless server put the same bytes on the wire.
- **Savegames:** the formats are unchanged. The message colour word is checked in `XR32-UPSTREAM-MERGED-PATCH-ANALYSIS.md` §3.

## 5. Limits

- **One savegame.** The colours tested are those of tutorial64's minimap: 46 distinct words.
- **Factory colours** (pak-defined RGB, through `rgb_to_pixval`) were already exact in r12425. Whether tutorial64's 64×64 preview contains one was not checked, so they are not claimed as measured here.
- **Older clients:** a headless server now sends real colours where r12425 sent indices. A client of any version decodes RGB565, so it now shows what a graphical server would show. No client-side change is involved.
