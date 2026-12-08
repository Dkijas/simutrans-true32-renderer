# Performance and memory

## 1. What was compared, and why only this

- **Builds compared:** XR32 testing-9 on r12423 (`t9`) against the same tree with X1 and X2 (`x`). Both are SDL3, with identical frame-time probes compiled in; the two probe patches are identical, which was checked.
- **The A/A control:** `t9`'s own executable, run again under a second name. Its differences are the noise of the bench.
- **Not benchmarked: the Standard patches.** None of them touches a per-frame path, which follows from reading the code, not from a measurement:
  - U1, U2, U3 and U6 run once per generated ground tile at pak load;
  - S1 runs at network, savegame and `simuconf.tab` time;
  - U5 is a build fix.

  The 16-bit framebuffer identity (`VALIDATION-SUMMARY.md` §3) shows they draw the same picture. It does not time them.
- **Also not benchmarked:** SDL2, and the 16-bit renderer against XR32.

## 2. Frame time

**Method:**
- **Window and frame limit:** real window 1920×1080, `-fps 100`.
- **What is measured:** "work" = frame time minus the limiter's sleep. FPS is capped, so FPS is not used as a claim.
- **Runs:** 600 frames per run after warm-up; n = 5 interleaved repetitions, with the order rotated.
- **Scenes and scenarios:** three PAK128.German 2.5 scenes:
  - pyramid: zoom through every level, day/night change every 8 frames, static;
  - flat: zoom, scroll, static;
  - coast: zoom, night.
- **Rule fixed before reading any result:** a delta no larger than either side's min–max spread is **no measurable difference**.

**Run 1, under external load.** The machine was in use during the whole run: user input in 52 of 64 activity samples. **It is valid only as a check for large effects.**

| Scenario | work P50 ms, t9 | work P50 ms, x | Δ x − t9 | A/A Δ | Verdict |
| --- | ---: | ---: | ---: | ---: | --- |
| pyramid zoom | 2.935 | 3.024 | +0.089 | +0.131 | no measurable difference |
| pyramid day/night | 3.360 | 3.301 | −0.059 | +0.119 | no measurable difference |
| pyramid static | 3.190 | 3.200 | +0.010 | +0.001 | no measurable difference |
| flat zoom | 3.371 | 3.240 | −0.131 | +0.186 | no measurable difference |
| flat scroll | 2.888 | 2.867 | −0.021 | −0.154 | no measurable difference |
| flat static | 2.902 | 3.056 | +0.154 | +0.061 | no measurable difference |
| coast zoom | 3.497 | 3.725 | +0.228 | +0.063 | no measurable difference (spread 0.68) |
| coast night | 3.613 | 3.622 | +0.009 | +0.086 | no measurable difference |

- **P95 and P99, zoom-event frames, ground composition time:** every delta is no measurable difference.
- **Peak working set:** equal within 4 MB in every scenario.

**Run 2, controlled** (`evidence/perf-controlled.txt`):
- **When:** started after 50 minutes without user input, 20:51–21:22.
- **User input during the run:** 0 of 64 activity samples.
- **Executables:** the same bytes as run 1.
- **This is the run to rely on.**

| Scenario | work P50 ms, t9 | work P50 ms, x | Δ x − t9 | A/A Δ | work P95 Δ (A/A) | Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| pyramid zoom | 2.861 | 2.934 | +0.073 | +0.018 | +0.729 (+0.122) | no measurable difference (spread 0.19) |
| pyramid day/night | 2.975 | 2.972 | −0.003 | −0.020 | +0.108 (+0.058) | no measurable difference |
| pyramid static | 2.921 | 2.912 | −0.009 | −0.004 | −0.013 (+0.013) | no measurable difference |
| flat zoom | 2.642 | 2.627 | −0.016 | −0.048 | −0.358 (+0.194) | no measurable difference |
| flat scroll | 2.758 | 2.712 | −0.047 | −0.009 | −0.005 (+0.134) | no measurable difference |
| flat static | 2.825 | 2.846 | +0.021 | +0.025 | +0.030 (+0.047) | no measurable difference |
| coast zoom | 4.041 | 3.959 | −0.082 | +0.005 | −0.058 (−0.813) | no measurable difference |
| coast night | 3.775 | 3.829 | +0.054 | +0.044 | +0.467 (+0.169) | no measurable difference |

- **P99, zoom-event frames, composition time:** every delta is no measurable difference.
- **Peak working set:** x − t9 is within ±5 MB, while the A/A difference reaches 11.6 MB.
- **Noise:** with the machine idle, the A/A spread of work P50 is 0.05–0.46 ms, against up to 10 ms under load. The deltas are of the same size as the A/A deltas.
- **Statement:** X1 and X2 cost nothing measurable per frame. The bench can only resolve differences larger than the spreads above.

## 3. Memory over long sessions

**Method:**
- **Sessions:** two pairs (`t9` and `x`), side by side, about 44 minutes and 200,000 frames each:
  - the coast with zoom;
  - the pyramid with zoom, with the ground-composition cache capped at 256 KB so that it evicts all the time.
- **Sampling:** private memory every 5 s by an external sampler.
- **Rules:** "growth" = slope > 15 MB/h after the first 10 minutes; "new growth" = `x`'s slope above its `t9` pair's by more than 10 MB/h.

| Session | start MB | end MB | slope MB/h | second-half slope MB/h | largest 5-min step MB | cache max / cap KB | verdict |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| t9, coast zoom | 1975.2 | 1983.4 | +13.5 | +17.6 | +3.5 | — | ok |
| x, coast zoom | 1982.1 | 1987.9 | +8.8 | +6.0 | +1.5 | 13,690 / 16,384 | ok |
| t9, pyramid zoom, cap 256 KB | 1951.3 | 1960.2 | +11.6 | +6.5 | +2.5 | — | ok |
| x, pyramid zoom, cap 256 KB | 1954.9 | 1957.9 | +8.6 | +8.2 | +3.7 | 255 / 256 | ok |

**Control:** a synthetic leak of +20 MB/h added to each `x` series is flagged as growth and as new growth in both sessions.

**Reading:**
- **No leak attributable to X1 or X2:** `x` grows no faster than `t9` in either pair.
- **Both builds rise by about 9–13 MB per hour.** This is present in `t9` too, and is below the growth threshold. One `t9` half-session reached 17.6 MB/h. These sessions cannot tell slow heap fragmentation from a small leak. A longer run would be needed to call it either way.
- **The cache never exceeds its cap.**
- **Handles and threads** grow alike in both builds: 1,219 → 1,368 handles, 25 → 44 threads.
- **Shutdown:** every session ended with exit code 0. Freeing at exit was not checked with a leak detector in this round.
