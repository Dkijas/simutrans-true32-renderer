# Validation summary

**Setup:**
- **Builds:** Windows x64, MinGW-w64 gcc 16.1, fresh non-incremental Release builds, multi-threaded, revision 12423.
- **Labels:** as in `evidence/LABELS.md`.
- **Controls:** every check below has a control that was shown to fail.

## 1. Builds and warnings

| Build | Result |
| --- | --- |
| r12423 + S1: SDL3, SDL2, depth 0 | builds; **warning set identical** to r12423's in each |
| makeobj r12423 / + S1 | **byte-identical** executables |
| XR32 tree + X1 + X2: 32-bit SDL3, 32-bit SDL2, 16-bit SDL3 | builds; warning sets identical to the XR32 tree's |

## 2. The Standard patches in sequence (`evidence/series.txt`)

**Setup:**
- **Tree:** a fresh r12423, with the patches applied in the order of `INTEGRATION-ORDER.md`.
- **Build:** every state was built from scratch with the tree exactly as it is, with no build-time edit.

| State | Build | Result |
| --- | --- | --- |
| + U5 | SDL3 16-bit | builds; **byte-identical** to r12423 built with the same one-word edit made by hand |
| + U6 | SDL3 | builds; **byte-identical** to the previous state (U6 is a no-op in code) |
| + U1 | SDL3 | builds |
| + U2 | SDL3 | builds |
| + U3 | SDL3 | builds |
| + S1 (all six) | SDL3, SDL2, depth 0, makeobj | all build; **makeobj byte-identical to r12423's** |

**Further results:**
- **Depth 0 is byte-identical to r12423 + S1 alone.** U1–U3 do not reach the dedicated-server build, where these ground functions are compiled but unused (the warnings say so).
- **Warning sets:** identical to r12423's in all 9 builds, compared without line numbers, which the patches shift. Control: two builds with genuinely different warnings are told apart (34 lines).
- **The patch files are what was tested:**
  - S1 applied alone gives exactly the tree that was validated as "a";
  - X1 then X2 on the XR32 tree give exactly the validated `x` tree (same git tree hashes).
- **The XR32 intermediate state** (X1 without X2) builds as 32-bit and 16-bit, with the same warning sets, and passes the suite.

## 3. 16-bit framebuffer identity (`evidence/ident16.txt`)

**Method:**
- **Scenes:**
  - the pak64.german start-up world with an arctic pyramid (the scene where r12388's 40 bright pixels show);
  - two PAK128.German 2.5 scenes, one hilly and one flat.
- **States:** zoom 1/1, 2/1, 1/2 and 1/8, each at night level 0 and 4.
- **Capture:** the world paused on its first frame; two captures per state, 10 frames apart. That gives 16 frames per scene.

| Comparison | pak64.german pyramid | PAK128 hilly | PAK128 flat |
| --- | --- | --- | --- |
| A/A: r12423 against itself, SDL3 | 16/16 identical | 16/16 | 16/16 |
| **r12423 + S1 vs r12423, SDL3** | **16/16 identical** | **16/16** | **16/16** |
| r12423 + S1 vs r12423, SDL2 | 16/16 | every difference is 66 pixels of the status-bar clock; 0 elsewhere | 12/16: the 4 zoom-1/8 frames differ by 19–20 pixels of one object, **and r12423 against itself on SDL2 differs in the same 4 frames** |
| sensitivity: XR32's 16-bit build vs r12423 | 12/16: the zoomed-out frames differ (XR32 repaints outside the map) | 8/16 | 12/16 |

**Reading:**
- **On SDL3, S1 draws exactly what r12423 draws.**
- **The SDL2 differences are timing:** the world advances one step before the pause.
- **The method can fail:** it detects XR32's known outside-map change.

## 4. Automated tests (`evidence/suites.txt`)

pak64, the `tests/` scenario, 309 tests. **The control fails:** one added failing test gives FAIL at [1/310].

| Executable | Result |
| --- | --- |
| r12423 SDL3, SDL2 | 309/309, 309/309 |
| r12423 + S1 SDL3, SDL2 | 309/309, 309/309 |
| XR32 tree, 32-bit SDL3 | 309/309 |
| XR32 tree + X1 + X2: 32-bit SDL3, 32-bit SDL2, 16-bit SDL3 | 309/309 each |
| r12423 + all six Standard patches, SDL3, SDL2 | 309/309, 309/309 (control on this executable: FAIL [1/310]) |
| XR32 tree + X1 only, 32-bit SDL3 | 309/309 |

In total: 11 executables, 3,399 passing test runs, 2 failing controls.

## 5. S1 at unit and process level

| Check | Result | Control |
| --- | --- | --- |
| r12423 depth-0 server under gdb | `gfx == &g_simgraph0`; `palette_lookup(i) == i` for 256 of 256 | — |
| server preview colour, every palette index | S1: 0 of 224 wrong | r12423's word: 224 of 224 wrong |
| wire and save word = r12423's, all 65,536 words, SDL3 (SDL's own `SDL_MapRGB`) | 0 differences, sender and receiver | green-mask mutant: 32,768 |
| the same, GDI-565 | 0 / 0 | — |
| GDI-555 builds | r12423 sends 32,736 of 32,768 colours as a 555 word that 565 receivers misread; S1 sends 565, and a 555 receiver gets every colour back | — |

## 6. XR32 pictures (`evidence/idcap-compare.txt`)

Row hashes of the XR32 renderer's own output:

| Capture | `x` vs `t9` | `t9` vs published testing-8 | control: testing-7 vs testing-8 |
| --- | --- | --- | --- |
| climate and snow tiles, 5 zooms | 0 of 2,600 | 0 of 2,600 | 0 |
| the same, keyed | 0 of 2,600 | 0 of 2,600 | 0 |
| coast water | 0 of 650 | 0 of 650 | 0 |
| every XR32 image at night level 4 | 0 of 50,823 | 0 of 50,823 | **71** |

**Limitation:** the control fails on the night capture only. On tiles and water, testing-7 and testing-8 were already identical, so that part of the method has no demonstrated failing case.

## 7. `xr32_images` and the night pictures

| Check | Result | Control |
| --- | --- | --- |
| five configuration cases (`evidence/cfgtest.txt`) | 5 of 5 as expected | testing-9 without X2 ignores the key |
| 87 night images of the PAK128.German beta of 1 December, every drawn pixel (`evidence/night-check-b1201.txt`) | level 0 = day plane and level 4 = night plane on 377,842 of 377,842 pixels | night := day: FAIL |

**A first run of the night check reported 39 pixels.** They are lantern-glow pixels with alpha 1–7, which the engine never draws (rule: alpha > 7 and not the key colour). The checker had composed them on black. The checker was corrected to the engine's rule; the engine was not changed.
