# Labels used in the result files

| Label | Meaning |
| --- | --- |
| `base` | SVN r12423, unmodified |
| `a`, `proto/a-boundaries` | r12423 + S1 (the prototype was called "A"; same tree as the S1 patch) |
| `std1` … `std6` | r12423 + the Standard patches applied in sequence: U5, +U6, +U1, +U2, +U3, +S1 |
| `t9`, `xr32/t9-r12423` | the XR32 testing-9 tree rebased onto r12423 (not in SVN): `xr32/trunk-integration-r12423` without its last two commits |
| `x`, `proto/x-all` | `t9` + X1 + X2: the tip of `xr32/trunk-integration-r12423` |
| `x1` | `t9` + X1 only |
| `t8c`, `t7` | the published XR32 testing-8 and testing-7 builds |
| `-s3`, `-s2`, `-none` | SDL3, SDL2, and the depth-0 build (backend `none`, the dedicated server) |
| `X32`, `X16` | the XR32 tree built with the 32-bit renderer, or with the 16-bit one |
| `control-…` | a deliberately broken input that must fail |
| `B0`, `B0q`, `B3` (performance and memory files) | `B0` = `t9` with frame-time probes; `B0q` = the same executable under another name (A/A noise); `B3` = `x` with the same probes. The analyser prints the comparison as "B3-B0 t9-t8" because it was written for an earlier round: here it means **`x` − `t9`** |

## Files

| File | What it shows |
| --- | --- |
| `server_palette.txt` | r12423 depth-0 executable under gdb: `gfx` is `simgraph0`, and `palette_lookup(i) == i` for 256 of 256 |
| `unit-server-palette.txt` | S1's wire word for every palette index equals the client's own colour (0 of 224 wrong); the r12423 word gets 224 of 224 wrong |
| `unit-wire.txt` | the S1 wire and savegame word equals r12423's for all 65,536 words on SDL3 and GDI-565; the mutant fails |
| `suites.txt` | the automated suite per executable, with the failing control first |
| `ident16.txt` | 16-bit framebuffer identity, scene by scene |
| `idcap-compare.txt` | XR32 image rows: `x` vs `t9`, `t9` vs testing-8, and the testing-7 control |
| `cfgtest.txt` | the five `xr32_images` cases |
| `night-check-b1201.txt` | day and night planes of the 87 night images of the PAK128.German beta of 1 December |
| `patches.txt` | patch application on a fresh export (0 fuzz, 0 offset), the rejected mutant, and the hashes |
| `series.txt` | the Standard patches applied in sequence, each state built; warning sets; suites |
| `perf-loaded.txt` | frame-time benchmark, run 1 (under external load) |
| `perf-controlled.txt` | frame-time benchmark, run 2 (idle machine): the reference |
| `mem-analysis.txt` | the four long memory sessions, then the same with the synthetic leak (control) |
| `tools/` | the three small test programs quoted in `REPRODUCTION-GUIDE.md` |
